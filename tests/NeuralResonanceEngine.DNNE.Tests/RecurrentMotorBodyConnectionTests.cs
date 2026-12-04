using System.IO.Compression;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

// Original recurrent/motor cells and original two slow units, with an exact
// held-torque mechanical boundary. Upstream vestibular input remains prescribed.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class RecurrentMotorBodyConnectionTests
{
    static readonly JsonSerializerOptions Options=new(){NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals};
    static string Json(object value)=>JsonSerializer.Serialize(value,Options);
    static DynamicMuscleGeometry Geometry=>DynamicMuscleGeometry.NagamoriTibialisAnterior;
    static PhysicalSampleClock Clock()=>new(ReticulospinalMotorBranchTests.Branch().Session,"recurrent-body","analytic-paths",0,.125,0,1000);
    internal static CausalMuscleDefinition[] Definitions()=>ReticulospinalMotorBranchTests.Branch().Cells.Select((c,i)=>
        new CausalMuscleDefinition("muscle-"+i,Geometry,[SlowMotorUnitDefinition.NagamoriSlowUnit1(
            MotorAxonContact.Create(c.Identity.Instance,c.Identity.Neuron,c.Identity.Projection,"unit-"+i,2.0625))],Geometry.OptimalFiberLengthMeters)).ToArray();
    static double RestLength()
    {
        var g=Geometry;double passive=23*.046*Math.Log(1+Math.Exp((1/g.PassiveLengthScale-1.17)/.046));
        double tendon=.964+.0047*Math.Log(Math.Exp(passive*Math.Cos(g.PennationRadians)/(27.8*.0047))-1);
        return g.OptimalFiberLengthMeters*Math.Cos(g.PennationRadians)+g.ReferenceTendonLengthMeters*tendon;
    }
    internal sealed class Body(PhysicalSampleClock clock):IAvatarMotorMechanicalBody
    {
        public string Fingerprint=>"two-independent-held-torque-paths-v1";
        public long CompletedPhysicsStep{get;private set;}
        public double PhysicsStepMs=>clock.PhysicsStepMs;
        internal readonly double[] Angles=new double[2],Speeds=new double[2];
        internal bool LoseReceipt;Guid lastEffort;
        public MotorMechanicalFrame CaptureGeometry()=>new(clock.SessionId,Fingerprint,CompletedPhysicsStep,
            clock.AtStep(CompletedPhysicsStep).PhysicalMs,lastEffort,Enumerable.Range(0,2).Select(i=>
                new MusculotendonPathMeasurement("muscle-"+i,RestLength()-.02*Angles[i],-.02*Speeds[i])).ToArray());
        public void AdvanceOneStep(MotorMechanicalEffort effort)
        {
            Assert.Equal(CompletedPhysicsStep,effort.StartStep);Assert.Equal(clock.AtStep(CompletedPhysicsStep).PhysicalMs,effort.StartTimeMs);
            Assert.Equal(clock.AtStep(CompletedPhysicsStep+1).PhysicalMs,effort.EndTimeMs);Assert.Equal(2,effort.Tensions.Count);
            for(int i=0;i<2;i++)
            {
                double acceleration=.02*effort.Tensions.Single(t=>t.MuscleId=="muscle-"+i).AxialNewtons,seconds=PhysicsStepMs/1000;
                Angles[i]+=Speeds[i]*seconds+.5*acceleration*seconds*seconds;Speeds[i]+=acceleration*seconds;
            }
            CompletedPhysicsStep++;lastEffort=effort.EffortId;
            if(LoseReceipt)throw new IOException("Actual physical interval completed; reply lost.");
        }
    }
    internal sealed class Rig:IDisposable
    {
        internal readonly ReticulospinalMotorBranchTests.Fixture Source=new();
        internal readonly PhysicalSampleClock Clock=RecurrentMotorBodyConnectionTests.Clock();
        internal readonly Body Body;
        internal readonly RecurrentMotorBodyConnection Connection;
        internal Rig(){Body=new(Clock);Connection=new(Source.Circuit,Clock,Body,Definitions(),1);}
        internal void Start(){Connection.CaptureInitial();Connection.Resume();}
        internal VestibularProjectionFrame Admit(int end,bool driven=false,bool retry=false)
        {
            var input=Source.Stage(end,driven);var receipts=Connection.AdmitSource(input);
            if(retry)Assert.Equal(Json(receipts),Json(Connection.AdmitSource(input)));
            foreach(var receipt in receipts)Source.Input.Accept(receipt);Source.Input.Release(input.Sha256);return input;
        }
        public void Dispose()=>Source.Dispose();
    }
    static StreamWriter? OpenEvidence(string name)
    {
        string? root=Environment.GetEnvironmentVariable("NRE_RECURRENT_BODY_EVIDENCE_DIR");if(string.IsNullOrWhiteSpace(root))return null;
        if(!Path.IsPathFullyQualified(root))throw new InvalidOperationException("Absolute evidence directory required.");
        Directory.CreateDirectory(root);return new(new GZipStream(new FileStream(Path.Combine(root,name+".jsonl.gz"),FileMode.CreateNew),CompressionLevel.Fastest));
    }
    static void Summary(object value)
    {
        string? root=Environment.GetEnvironmentVariable("NRE_RECURRENT_BODY_EVIDENCE_DIR");if(string.IsNullOrWhiteSpace(root))return;
        Directory.CreateDirectory(root);using var file=new FileStream(Path.Combine(root,"comparison.json"),FileMode.CreateNew);
        JsonSerializer.Serialize(file,value,Options);
    }

    [Fact]
    public void FreshConnectionStartsPausedAndKeepsOriginalCells()
    {
        using var source=new ReticulospinalMotorBranchTests.Fixture();var before=source.Circuit.Motor!.Capture();var clock=Clock();var body=new Body(clock);
        var connection=new RecurrentMotorBodyConnection(source.Circuit,clock,body,Definitions(),1);
        Assert.Equal(Json(before.Cells),Json(source.Circuit.Motor.Capture().Cells));Assert.False(connection.Capture().Body.Running);
        connection.CaptureInitial();Assert.Equal(CausalBodyAdvance.Paused,connection.AdvanceBody().Outcome);Assert.Equal(0,body.CompletedPhysicsStep);
        Assert.Throws<InvalidOperationException>(()=>connection.AdmitSource(source.Stage(0)));
        connection.Resume();Assert.Equal(CausalBodyAdvance.Advanced,connection.AdvanceBody().Outcome);
    }
    [Fact]
    public void DetailedMotorBranchMustExistBeforeBodyAttachment()
    {
        using var source=new ReticulospinalMotorBranchTests.Fixture(branch:false);var clock=Clock();
        Assert.Throws<ArgumentException>(()=>new RecurrentMotorBodyConnection(source.Circuit,clock,new Body(clock),Definitions(),1));
    }
    [Theory]
    [InlineData("missing-source")]
    [InlineData("renamed-neuron")]
    [InlineData("renamed-projection")]
    public void BodyAnatomyMustMatchEveryOriginalMotorIdentity(string change)
    {
        using var source=new ReticulospinalMotorBranchTests.Fixture();var clock=Clock();var definitions=Definitions();
        if(change=="missing-source")definitions=definitions.Take(1).ToArray();
        else
        {
            var unit=definitions[0].Units[0];var contact=unit.Contact;
            contact=change=="renamed-neuron"?contact with{SourceNeuronId="other"}:contact with{ProjectionId=Guid.NewGuid()};
            definitions[0]=definitions[0] with{Units=[unit with{Contact=contact}]};
        }
        string before=Json(source.Circuit.Motor!.Capture());
        Assert.Throws<ArgumentException>(()=>new RecurrentMotorBodyConnection(source.Circuit,clock,new Body(clock),definitions,1));
        Assert.Equal(before,Json(source.Circuit.Motor.Capture()));
    }
    [Fact]
    public void SourceCannotRunAheadOfItsActualBodyObservation()
    {
        using var rig=new Rig();rig.Start();rig.Connection.AdvanceBody();var input=rig.Source.Stage(2);string before=Json(rig.Source.Circuit.Capture());
        Assert.Throws<ArgumentException>(()=>rig.Connection.AdmitSource(input));Assert.Equal(before,Json(rig.Source.Circuit.Capture()));
        Assert.Equal(1,rig.Body.CompletedPhysicsStep);Assert.Null(rig.Connection.Capture().Failure);
    }
    [Fact]
    public void OriginalCompletedFrameMustBeAcknowledgedBeforeAnotherPhysicalStep()
    {
        using var rig=new Rig();rig.Start();rig.Connection.AdvanceBody();rig.Admit(1,retry:true);
        var frame=rig.Connection.PublishCompleted();Assert.Same(frame,rig.Connection.PublishCompleted());
        Assert.Throws<InvalidOperationException>(()=>rig.Connection.AdvanceBody());
        Assert.Throws<ArgumentException>(()=>rig.Connection.Acknowledge(new string('0',64)));
        Assert.Equal(1,rig.Body.CompletedPhysicsStep);Assert.Equal(CausalMotorAdvance.Advanced,frame.Outcome);
        rig.Connection.Acknowledge(frame.Sha256);rig.Connection.Acknowledge(frame.Sha256);
        Assert.Null(rig.Connection.Capture().Pending);Assert.Equal(CausalBodyAdvance.Advanced,rig.Connection.AdvanceBody().Outcome);
    }
    [Fact]
    public void LostPhysicalReceiptPausesAndRetainsFailureWithoutRepeatingTheStep()
    {
        using var rig=new Rig();rig.Start();rig.Body.LoseReceipt=true;
        Assert.Throws<IOException>(()=>rig.Connection.AdvanceBody());Assert.Equal(1,rig.Body.CompletedPhysicsStep);
        var failed=rig.Connection.Capture();Assert.NotNull(failed.Failure);Assert.False(failed.Body.Running);
        Assert.Throws<InvalidOperationException>(()=>rig.Connection.AdvanceBody());Assert.Equal(1,rig.Body.CompletedPhysicsStep);
        Assert.Equal(failed.RetainedEvidenceJson,rig.Connection.Capture().RetainedEvidenceJson);
    }

    sealed record Outcome(string Name,CausalMotorPlantState Body,IReadOnlyList<ReceptorMotorSourceState> Cells,
        IReadOnlyDictionary<string,DynamicMuscleSnapshot> Muscles,double[] Angles,double[] Speeds,
        IReadOnlyList<AvatarMotorAxonArrival> Arrivals,double MaximumActivation,double MaximumActiveForce,int PublishedFrames);
    static Outcome Run(string name,bool driven,bool retry)
    {
        using var rig=new Rig();using var evidence=OpenEvidence(name);rig.Start();var arrivals=new List<AvatarMotorAxonArrival>();
        double activation=0,force=0;int frames=0;
        for(int step=1;step<=320;step++)
        {
            var before=rig.Connection.CaptureMuscles();var advanced=rig.Connection.AdvanceBody();
            Assert.Equal(CausalBodyAdvance.Advanced,advanced.Outcome);
            foreach(var tension in advanced.Step!.Effort.Tensions)Assert.Equal(before[tension.MuscleId].Forces.TendonAxialForceNewtons,tension.AxialNewtons);
            rig.Admit(step,driven,retry);RecurrentMotorBodyFrame frame;
            do
            {
                frame=rig.Connection.PublishCompleted();frames++;evidence?.WriteLine(Json(frame));evidence?.Flush();
                if(retry){Assert.Same(frame,rig.Connection.PublishCompleted());Assert.Equal(step,rig.Body.CompletedPhysicsStep);}
                rig.Connection.Acknowledge(frame.Sha256);if(retry)rig.Connection.Acknowledge(frame.Sha256);
            }while(frame.MoreKnownWork);
            Assert.Equal(CausalMotorAdvance.Advanced,frame.Outcome);var closed=Assert.IsType<CausalMotorStep>(frame.ClosedStep);
            Assert.Equal(step,closed.After.PhysicsStep);arrivals.AddRange(closed.Arrivals);
            foreach(var muscle in closed.Muscles.Values)
            {
                Assert.False(muscle.Faulted);Assert.True(double.IsFinite(muscle.Forces.TendonAxialForceNewtons));
                activation=Math.Max(activation,muscle.Units.Max(u=>u.Activation));force=Math.Max(force,muscle.Forces.ActiveFiberForceNewtons);
            }
        }
        var motor=rig.Source.Circuit.Motor!.Capture();var cells=motor.Cells;
        var emissions=cells.SelectMany(c=>c.Emissions).ToDictionary(e=>e.MessageId);
        var contacts=Definitions().SelectMany(d=>d.Units).Select(u=>u.Contact).ToArray();
        foreach(var arrival in arrivals)
        {
            var original=emissions[arrival.MessageId];var contact=contacts.Single(c=>c.ContactId==arrival.ContactId);
            Assert.Equal(original.FiredAtNeuralMs,arrival.FiredAtNeuralMs);Assert.Equal(original.Ordinal,arrival.Ordinal);
            Assert.Equal(original.SourceInstanceKey,arrival.SourceInstanceKey);Assert.Equal(original.SourceNeuronId,arrival.SourceNeuronId);
            Assert.Equal(original.ProjectionId,arrival.ProjectionId);Assert.Equal(original.SourceSynapseId,arrival.SourceSynapseId);
            Assert.Equal(contact.MotorUnitId,arrival.MotorUnitId);
            Assert.Equal(new MotorAxonClock(rig.Clock.SessionId,1000,0).ToBodyMs(original.FiredAtNeuralMs)+contact.ConductionDelayMs,arrival.ArrivalAtBodyMs);
        }
        Assert.Equal(emissions.Values.Count(e=>e.FiredAtNeuralMs-1000+2.0625<=40),arrivals.Count);
        Assert.Equal(arrivals.Count,arrivals.Select(a=>a.MessageId).Distinct().Count());
        var muscles=rig.Connection.CaptureMuscles();Assert.Equal(arrivals.Count,muscles.Values.Sum(m=>m.Units.Sum(u=>u.Arrivals)));
        var result=new Outcome(name,rig.Connection.Capture().Body,cells,muscles,rig.Body.Angles.ToArray(),rig.Body.Speeds.ToArray(),arrivals,activation,force,frames);
        evidence?.WriteLine(Json(new{Final=result}));return result;
    }
    [Fact]
    public void OriginalRecurrentMotorEmissionsDriveMusclesAndRetriesPreserveTheTrajectory()
    {
        var quiet=Run("quiet",false,false);var driven=Run("driven",true,false);var retry=Run("driven-retry",true,true);
        static string Physiology(Outcome value)=>Json(new{value.Angles,value.Speeds,
            Muscles=value.Muscles.Select(m=>new{m.Key,m.Value.TimeMs,m.Value.FiberLengthMeters,m.Value.FiberVelocityMetersPerSecond,m.Value.Forces,
                Units=m.Value.Units.Select(u=>new{u.MotorUnitId,u.FreeCalcium,u.BoundCalcium,u.Activation,u.ReleaseDrive,u.Arrivals})}),
            Cells=value.Cells.Select(c=>new{c.Cell.TimeMs,c.Cell.MembraneState,c.Cell.AdmittedEvents,c.Cell.DeliveredEvents,
                Times=c.Emissions.Select(e=>e.FiredAtNeuralMs)})});
        bool same=Physiology(driven)==Physiology(retry);bool response=driven.Arrivals.Count>0&&driven.MaximumActivation>0&&driven.MaximumActiveForce>0;
        Summary(new{Quiet=quiet,Driven=driven,Retry=retry,RetryPhysiologyExact=same,ObservedNeuronalMuscleResponse=response,
            UpstreamInputPrescribed=true,ReferenceMotorUnitsPerMuscle=1,NativeUnityExecuted=false,
            IndependentCoupledAccuracyQualified=false,PhysiologicalRecruitmentQualified=false,StandingQualified=false});
        Assert.True(same,"Retry changed the original neuronal/muscle/physical trajectory; evidence retained.");
        Assert.True(response,"No actual neuronal-to-muscle response; evidence retained, no invented recruitment.");
    }
}

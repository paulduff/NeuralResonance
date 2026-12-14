using System.Reflection;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

// Explicit upstream fixture; RF, recurrent spinal and motor cells evolve.
// Two named motor cells are an ownership reduction, not calibrated recruitment.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class ReticulospinalMotorBranchTests
{
    internal const string Source="isolated-recurrent-motor-source",Pool="isolated-recurrent-motor-pool";
    internal static readonly Guid Session=Guid.Parse("82df81c7-bb87-4358-8eaa-c20c6804ea67");
    private static readonly JsonSerializerOptions Options=new(){NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals};
    private static string Json(object value)=>JsonSerializer.Serialize(value,Options);
    private static string Hash(string text)=>VestibularProjectionOutbox.Hash(text);
    private static T Field<T>(object value,string name)=>(T)value.GetType().GetField(name,BindingFlags.Instance|BindingFlags.NonPublic)!.GetValue(value)!;
    private static IsolatedDescendingProjection Map()=>new(StructureId.ReticularFormation,
        Enumerable.Range(0,256).Select(i=>new DescendingPrimaryTarget(i,"motor-"+(i%2))));
    private static ReticulospinalMotorCell[] Cells()=>Enumerable.Range(0,2).Select(i=>new ReticulospinalMotorCell(
        new("isolated-recurrent-motor-"+i,"motor-"+i,StableNeuralIdentity.Create("recurrent-motor-axon",i),StableNeuralIdentity.Create("recurrent-motor-nmj",i)),
        MotoneuronReferenceParameters.CatLowThreshold,Enumerable.Range(0,256).Where(n=>n%2==i).Select(n=>
            new ReticulospinalMotorContact(n,"dendrite-"+n,1,MotorReceptorKind.AmpaReference,50,.125)).ToArray())).ToArray();
    internal static ReticulospinalMotorBranch Branch()=>new(Session,Pool,Cells());
    internal static SynapticConnection[] Catalog(StructureId structure)
    {
        var directory=new DirectoryInfo(AppContext.BaseDirectory);
        while(directory is not null&&!File.Exists(Path.Combine(directory.FullName,"connectivity","dnne-connectivity.json")))directory=directory.Parent;
        using var doc=JsonDocument.Parse(File.ReadAllText(Path.Combine(directory!.FullName,"connectivity","dnne-connectivity.json")));
        var source=Assert.Single(doc.RootElement.EnumerateArray(),r=>r.GetProperty("source").GetString()==structure.ToString());
        return source.GetProperty("connections").EnumerateArray().Select(r=>new SynapticConnection(Enum.Parse<StructureId>(r.GetProperty("target").GetString()!),
            r.GetProperty("synapseId").GetGuid(),Enum.Parse<NTEnum>(r.GetProperty("neurotransmitter").GetString()!),r.GetProperty("projectionType").GetString()!)).ToArray();
    }
    private static void Evidence(string name,object value)
    {
        string? root=Environment.GetEnvironmentVariable("NRE_RECURRENT_MOTOR_EVIDENCE_DIR");if(string.IsNullOrWhiteSpace(root))return;
        if(!Path.IsPathFullyQualified(root))throw new InvalidOperationException("Absolute evidence directory required.");
        Directory.CreateDirectory(root);using var file=new FileStream(Path.Combine(root,name+".json"),FileMode.CreateNew);
        JsonSerializer.Serialize(file,value,Options);
    }
    internal sealed class Fixture : IDisposable
    {
        internal readonly ReticulospinalCircuit Circuit;
        internal readonly VestibularProjectionOutbox Input;
        internal Fixture(bool branch=true,bool declared=true,ReticulospinalMotorBranch? plan=null,
            IReadOnlyList<ConvergentAfferentInput>? plantar=null)
        {
            Circuit=new(Source,"L",1000,.125,.125,.125,Path.Combine(Path.GetTempPath(),"nre-recurrent-motor",Guid.NewGuid().ToString("N")),
                Catalog(StructureId.VestibularNuclei),Catalog(StructureId.ReticularFormation),Catalog(StructureId.SpinalCordMotor),
                NeuralSubstrateSupply.ReferenceBath,declaredReticularOutput:declared?Map():null,motorBranch:branch?plan??Branch():null,
                plantarInputs:plantar);
            Input=new(Source,"L",1000,.125,Circuit.InputRoutes,Circuit.InputRecipients);
        }
        internal VestibularProjectionFrame Stage(int end,bool driven=false)
        {
            var state=Input.Capture();var events=driven?Enumerable.Range(0,32).Select(i=>new SpikeMessage
            {
                MessageId=StableNeuralIdentity.Create("recurrent-motor-input",i),TimestampMs=1000+(i+1)*.125,
                SourceStructure=StructureId.VestibularNuclei,SourceInstanceKey=Source,SourceNeuronId=$"n-{i:000}",
                TargetStructure=StructureId.IntralaminarThalamus,TargetNeuronId=$"auto-IntralaminarThalamus-{i:000}",
                SynapseId=StableNeuralIdentity.Create("recurrent-motor-input-contact",i),ProjectionId=StableNeuralIdentity.Create("recurrent-motor-input-contact",i),
                Neurotransmitter=NTEnum.GLUTAMATE,VesicleQuanta=1,ReuptakeRate=8,SpikeType=SpikeTypeEnum.ACTION_POTENTIAL
            }).Where(e=>e.TimestampMs>1000+state.ReleasedTick*.125&&e.TimestampMs<=1000+end*.125).ToArray():[];
            var steps=Enumerable.Range(0,checked(end-(int)state.ReleasedTick)).Select(offset=>
            {
                long tick=state.ReleasedTick+offset+1;var selected=events.Where(e=>e.TimestampMs>1000+(tick-1)*.125&&e.TimestampMs<=1000+tick*.125).ToArray();
                return Json(new StructureStepResult(new(StructureId.VestibularNuclei,tick,selected.Length,0,0,0,selected.Length,256,default,new()),selected,[]));
            }).ToArray();
            string original=Json(new{PrescribedUpstreamFixture=true,steps});
            return Input.Stage(state.ReleasedSequence+1,original,Hash(original),end,1000+end*.125,steps);
        }
        internal VestibularProjectionFrame Send(int end,bool driven=false)
        {
            var input=Stage(end,driven);foreach(var receipt in Circuit.AdmitSource(input))Input.Accept(receipt);Input.Release(input.Sha256);return input;
        }
        internal DescendingMotorFrame[] DrainMotor()
        {
            var frames=new List<DescendingMotorFrame>();bool more;
            do{var frame=Circuit.Motor!.PublishCompleted();frames.Add(frame);more=frame.MoreKnownWork;Circuit.Motor.Acknowledge(frame.Sha256);}while(more);
            return frames.ToArray();
        }
        public void Dispose()=>Circuit.Dispose();
    }

    [Fact]
    public void BranchCopiesAndCanonicalizesItsCompletePhysicalContactDeclaration()
    {
        var cells=Cells();var branch=new ReticulospinalMotorBranch(Session,Pool,cells);
        var reordered=new ReticulospinalMotorBranch(Session,Pool,cells.Reverse().Select(c=>c with{Contacts=c.Contacts.Reverse().ToArray()}).ToArray());
        Assert.Equal(branch.Fingerprint,reordered.Fingerprint);
        cells[0]=cells[0] with{InitialVoltageMv=-60};Assert.Equal(-65,branch.Cells[0].InitialVoltageMv);
        Assert.NotEqual(branch.Fingerprint,new ReticulospinalMotorBranch(Session,Pool,cells).Fingerprint);
        Assert.Throws<NotSupportedException>(()=>((IList<ReticulospinalMotorCell>)branch.Cells)[0]=cells[0]);
    }

    [Theory]
    [InlineData("missing-map")]
    [InlineData("missing-source")]
    [InlineData("wrong-target")]
    [InlineData("foreign-source")]
    public void NoSourceCanBeSilentlyOmittedOrRenamed(string change)
    {
        var cells=Cells();IsolatedDescendingProjection? map=Map();
        if(change=="missing-map")map=null;
        if(change=="missing-source")cells[0]=cells[0] with{Contacts=cells[0].Contacts.Skip(1).ToArray()};
        if(change=="wrong-target")cells[0]=cells[0] with{Identity=cells[0].Identity with{Neuron="wrong"}};
        if(change=="foreign-source")map=new(StructureId.VestibularNuclei,Map().Targets);
        Assert.Throws<ArgumentException>(()=>new ReticulospinalMotorBranch(Session,Pool,cells).ValidateDeclaration(map,Source));
    }

    [Theory]
    [InlineData("duplicate-contact")]
    [InlineData("negative-delay")]
    [InlineData("nan-conductance")]
    [InlineData("duplicate-cell")]
    public void InvalidPhysicalContactsFailBeforeCreatingSourceOwners(string change)
    {
        var cells=Cells();var contact=cells[0].Contacts[0];
        if(change=="duplicate-contact")cells[0]=cells[0] with{Contacts=cells[0].Contacts.Append(contact).ToArray()};
        if(change=="negative-delay")cells[0]=cells[0] with{Contacts=[contact with{DelayMs=-1}]};
        if(change=="nan-conductance")cells[0]=cells[0] with{Contacts=[contact with{ConductanceNs=double.NaN}]};
        if(change=="duplicate-cell")cells[1]=cells[0];
        Assert.Throws<ArgumentException>(()=>new ReticulospinalMotorBranch(Session,Pool,cells));
    }

    [Fact]
    public void ReceptorChemistryCannotBeCoercedToFitAnOriginalSource()
    {
        var cells=Cells();cells[0]=cells[0] with{Contacts=cells[0].Contacts.Select(c=>c with{Kind=MotorReceptorKind.GabaAReference}).ToArray()};
        Assert.Throws<ArgumentException>(()=>new Fixture(plan:new(Session,Pool,cells)));
    }

    [Fact]
    public void BothActualRecipientsMustOwnTheSameOriginalSourceBeforeRelease()
    {
        using var f=new Fixture();var outgoing=Field<RecipientNucleusProjection>(f.Circuit,"_reticularOut");
        var spinal=Field<VestibularProjectionReceiver>(f.Circuit,"_spinal");var frame=outgoing.PublishCompleted();
        var original=outgoing.Capture().Original!;Assert.Equal(2,frame.Packets.Count);
        outgoing.Accept(spinal.Admit(frame.Packets.Single(p=>p.TargetInstance==spinal.Instance)));
        Assert.Throws<InvalidOperationException>(()=>outgoing.ReleaseSource(frame.Sha256));Assert.Same(original,outgoing.Capture().Original);
        var packet=frame.Packets.Single(p=>p.TargetInstance==Pool);var receipt=f.Circuit.Motor!.Admit(packet);
        Assert.Equal(receipt,f.Circuit.Motor.Admit(packet));outgoing.Accept(receipt);outgoing.ReleaseSource(frame.Sha256);
        Assert.Null(outgoing.Capture().Original);Assert.Equal(original.CompletedThroughMs,f.Circuit.Motor.Capture().KnownSourceThroughMs);
        Evidence("two-recipient-release",new{Original=original,Frame=frame,MotorReceipt=receipt,Motor=f.Circuit.Motor.Capture()});
    }

    [Fact]
    public void RealMotorOutputHoldsTheCircuitUntilEveryBodyReceiptArrives()
    {
        using var f=new Fixture();var motor=f.Circuit.Motor!;
        var anatomy=new MotorAxonAnatomy(Branch().Cells.Select((c,i)=>MotorAxonContact.Create(c.Identity.Instance,c.Identity.Neuron,c.Identity.Projection,"unit-"+i,2.0625)));
        var clock=new MotorAxonClock(Session,1000,0);motor.AttachMotorOutput(anatomy,clock);var body=new AvatarMotorAxonReceiver(anatomy,clock);
        f.Send(0);var circuit=f.Circuit.PublishCompleted();f.Circuit.Acknowledge(circuit.Sha256);
        var output=motor.PublishCompleted();Assert.Equal(2,output.MotorBatches.Count);Assert.All(output.MotorBatches,b=>Assert.Empty(b.Spikes));
        var next=f.Stage(1);string before=f.Circuit.Capture().RetainedEvidenceJson;
        Assert.Throws<InvalidOperationException>(()=>f.Circuit.AdmitSource(next));Assert.Equal(before,f.Circuit.Capture().RetainedEvidenceJson);
        motor.AcceptBodyReceipt(body.AcceptWithAcknowledgement(output.MotorBatches[0]));
        Assert.Throws<InvalidOperationException>(()=>motor.Acknowledge(output.Sha256));Assert.Equal(0,body.CompleteThroughBodyMs);
        var receipt=body.AcceptWithAcknowledgement(output.MotorBatches[1]);motor.AcceptBodyReceipt(receipt);motor.AcceptBodyReceipt(receipt);
        Assert.Equal(2,body.CompleteThroughBodyMs);Assert.Empty(body.AdvanceTo(2));motor.Acknowledge(output.Sha256);
        foreach(var ack in f.Circuit.AdmitSource(next))f.Input.Accept(ack);f.Input.Release(next.Sha256);
        Assert.Null(f.Circuit.Capture().Failure);
        Evidence("body-receipt-barrier",new{Circuit=circuit,Motor=output,Receipts=body.AcceptedEvents,CompleteThrough=body.CompleteThroughBodyMs});
    }

    [Fact]
    public void RecurrentSourceEventsReachDetailedCellsWithoutChangingTheRecurrentTrajectory()
    {
        using var baseline=new Fixture(branch:false);using var connected=new Fixture();
        baseline.Send(320,true);var input=connected.Send(320,true);
        var before=baseline.Circuit.PublishCompleted();var after=connected.Circuit.PublishCompleted();
        var a=baseline.Circuit.Capture();var b=connected.Circuit.Capture();
        Evidence("raw-recurrent-source",new{Input=input,WithoutBranch=before,WithBranch=after,Motor=connected.Circuit.Motor!.Capture()});
        Assert.Equal(a.Reticular.Actual.CellStateJson,b.Reticular.Actual.CellStateJson);
        Assert.Equal(a.Spinal.Actual.CellStateJson,b.Spinal.Actual.CellStateJson);
        using var doc=JsonDocument.Parse(after.CanonicalJson);var transfers=doc.RootElement.GetProperty("Transfers").EnumerateArray().ToArray();
        int events=0;
        foreach(var transfer in transfers.Where(t=>t.GetProperty("Source").GetInt32()==(int)StructureId.ReticularFormation))
        {
            var projection=JsonSerializer.Deserialize<VestibularProjectionFrame>(transfer.GetProperty("Projection").GetRawText())!;
            Assert.Equal(2,projection.Packets.Count);Assert.Equal(2,transfer.GetProperty("Receipts").GetArrayLength());
            var packet=Assert.Single(projection.Packets,p=>p.TargetInstance==Pool);events+=packet.EventCount;
            using var original=JsonDocument.Parse(transfer.GetProperty("Original").GetProperty("CanonicalJson").GetString()!);
            var emitted=original.RootElement.GetProperty("ReceiverStepJson").EnumerateArray().SelectMany(s=>
                JsonSerializer.Deserialize<StructureStepResult>(s.GetString()!)!.OutboundSpikes).ToDictionary(e=>e.MessageId);
            using var delivered=JsonDocument.Parse(packet.CanonicalJson);
            foreach(var row in delivered.RootElement.GetProperty("Events").EnumerateArray())
            {
                var source=JsonSerializer.Deserialize<SpikeMessage>(row.GetProperty("OriginalEventJson").GetString()!)!;
                Assert.Equal(Json(emitted[source.MessageId]),row.GetProperty("OriginalEventJson").GetString());
            }
        }
        Assert.True(events>0);var frames=connected.DrainMotor();var state=connected.Circuit.Motor!.Capture();
        Assert.Equal(events,state.Cells.Sum(c=>c.Cell.AdmittedEvents));Assert.True(state.Cells.Sum(c=>c.Cell.DeliveredEvents)>0);
        Assert.All(state.Cells,c=>{Assert.Equal(b.Reticular.CompletedThroughMs,c.Cell.TimeMs);Assert.False(c.Faulted);});
        Evidence("actual-recurrent-motor",new{Input=input,WithoutBranch=before,WithBranch=after,MotorFrames=frames,MotorState=state,
            OriginalReticularEvents=events,MotorEmissions=state.Cells.Sum(c=>c.Emissions.Count),
            PhysiologicalFiringQualified=false,LiveBrainAuthorityQualified=false,StandingAssessed=false});
    }
}

using System.IO.Compression;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using static NeuralResonanceEngine.DNNE.Tests.ArticulatedTendonBridgeTests;

namespace NeuralResonanceEngine.DNNE.Tests;

// Real managed owners against the existing explicit protocol peer. Its motion
// is prescribed, not Unity physics. Passive sensory controls are not physiology.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class NativeCanalMotorLoopTests
{
    static readonly JsonSerializerOptions Options=new(){NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals};
    static string Json(object value)=>JsonSerializer.Serialize(value,Options);
    internal const string Instance="isolated-native-loop-vestibular";
    internal sealed class Rig:IDisposable
    {
        internal readonly Peer Peer;
        internal readonly NativeArticulatedBody Body;
        internal readonly NativeArticulatedHeadInput Head;
        internal readonly ArticulatedHeadFrame Baseline;
        internal readonly Func<int,AvatarCanalAfferentInput> MakeCanal;
        internal readonly PhysicalSampleClock Clock;
        internal readonly CausalMotorAttachment Attachment;
        internal readonly CanalConvergenceConnection Sensory;
        internal readonly ReticulospinalCircuit Circuit;
        internal readonly CausalMuscleDefinition[] Muscles;
        internal readonly NativePlantarFeedback? Feet;
        internal Rig(CanalReceiverTimePolicy policy=CanalReceiverTimePolicy.ObservedHeadEndpoint,
            Func<NativeArticulatedBody,PhysicalSampleClock,NativePlantarFeedback>? makeFeet=null)
        {
            Peer=NativeArticulatedHeadInputTests.Prepared();Body=Peer.Host();
            Clock=new(Session,"full-body-peer","avatar_unity_body",0,Body.PhysicsStepMs,0,1000);
            Feet=makeFeet?.Invoke(Body,Clock);
            Head=new(Body,Clock);var first=Baseline=Head.ReadAcknowledgedEndpoint();Attachment=Body.InitializePassiveInterval(Clock);var second=Head.ReadAcknowledgedEndpoint();
            Feet?.AcceptPassive(Attachment);
            AvatarCanalAfferentInput Source(int index)
            {
                var clock=new AvatarCanalAfferentClock(Clock,32,16);Guid id=StableNeuralIdentity.Create("native-loop-passive-cell",index);
                var template=AfferentEventObserverTests.Model(clock.SourceStepMs,session:Session);
                var cell=new AvatarVestibularAfferentDynamics(Session,id,template.Kernel,template.Settings,0,0,
                    [new("p",0,0,5,140)],[new("p",new(.2,.3,.4),new(.2,.3,.4,.5))],
                    [new("b",-45,new(.2,.3,.4,.5,.6,.7)),new("a",-65,new(.2,.3,.4,.5,.6,.7))],clock.SourceEpochMs);
                var parameters=AvatarCoupledCanalParameters.PublishedRightLabyrinth1();
                var field=AvatarCupulaMechanicalBinding.EquivalentCircularField(parameters,"fixture-organ-"+index,AvatarCupulaCanal.Horizontal,
                    "protocol peer geometry, not calibrated anatomy",parameters.SourceSha256,.37,.5);
                var attachment=new AvatarCupulaBundleAttachment(id,field.OrganId,field.Canal,"protocol peer attachment",0,40e-6,1);
                var a=first.Samples.Single(s=>s.SensorId=="right");var b=second.Samples.Single(s=>s.SensorId=="right");
                var mechanics=new AvatarCanalBundleInput(Clock,"head","right",a.Observation.LocalPointMeters,
                    AvatarCanalPrimeBasis.PublishedPrintedRightLabyrinth1(),parameters,new(default,default),
                    new AvatarCanalStepSchedule("control",32,new[]{4,4,8,16}),field,attachment);
                mechanics.Consume(a.Observation);mechanics.Consume(b.Observation);
                return new(mechanics,cell,new("isolated-native-loop-afferent-"+index,"fibre-"+index,"a",100),clock,16);
            }
            MakeCanal=Source;
            var sources=new[]{Source(0),Source(1)};
            Sensory=new(sources.Select(s=>new CanalConvergenceFibre(s,[new(StableNeuralIdentity.Create("native-loop-input"),Instance,17,.25,1,8)])),
                Instance,Path.Combine(Path.GetTempPath(),"native-loop-sensory",Guid.NewGuid().ToString("N")),.0625,NeuralSubstrateSupply.ReferenceBath,timePolicy:policy);
            var cells=Names.Select((name,i)=>new ReticulospinalMotorCell(
                new("isolated-native-loop-motor-"+i,"motor-"+i,StableNeuralIdentity.Create("native-loop-axon",i),StableNeuralIdentity.Create("native-loop-nmj",i)),
                MotoneuronReferenceParameters.CatLowThreshold,Enumerable.Range(0,256).Where(n=>n%Names.Length==i).Select(n=>
                    new ReticulospinalMotorContact(n,"dendrite-"+n,1,MotorReceptorKind.AmpaReference,50,.125)).ToArray())).ToArray();
            var mapping=new IsolatedDescendingProjection(StructureId.ReticularFormation,Enumerable.Range(0,256).Select(i=>new DescendingPrimaryTarget(i,"motor-"+(i%Names.Length))));
            Circuit=new(Instance,"L",Attachment.NeuralEpochMs,.0625,.125,.125,Path.Combine(Path.GetTempPath(),"native-loop-circuit",Guid.NewGuid().ToString("N")),
                ReticulospinalMotorBranchTests.Catalog(StructureId.VestibularNuclei),ReticulospinalMotorBranchTests.Catalog(StructureId.ReticularFormation),
                ReticulospinalMotorBranchTests.Catalog(StructureId.SpinalCordMotor),NeuralSubstrateSupply.ReferenceBath,
                declaredReticularOutput:mapping,motorBranch:new(Session,"isolated-native-loop-pool",cells),plantarInputs:Feet?.Inputs);
            Muscles=Names.Select((name,i)=>new CausalMuscleDefinition(name,DynamicMuscleGeometry.NagamoriTibialisAnterior,
                [SlowMotorUnitDefinition.NagamoriSlowUnit1(MotorAxonContact.Create(cells[i].Identity.Instance,cells[i].Identity.Neuron,cells[i].Identity.Projection,"unit-"+i,2.0625))],
                DynamicMuscleGeometry.NagamoriTibialisAnterior.OptimalFiberLengthMeters)).ToArray();
        }
        internal NativeCanalMotorLoop Connect(NativeArticulatedHeadInput? head=null,NativeFeedbackKeepalive? keepalive=null,
            NativePlantarFeedback? feet=null,int sensoryStepsPerFibre=4)=>
            new(Body,head??Head,Attachment,Sensory,Circuit,"L",Muscles,2,sensoryStepsPerFibre,keepalive,feet);
        public void Dispose(){Circuit.Dispose();Sensory.Dispose();}
    }
    static StreamWriter? Evidence()
    {
        string? root=Environment.GetEnvironmentVariable("NRE_NATIVE_FEEDBACK_EVIDENCE_DIR");if(string.IsNullOrWhiteSpace(root))return null;
        if(!Path.IsPathFullyQualified(root))throw new ArgumentException("Absolute evidence directory required.");
        Directory.CreateDirectory(root);return new(new GZipStream(new FileStream(Path.Combine(root,"peer-loop.jsonl.gz"),FileMode.CreateNew),CompressionLevel.Fastest));
    }

    [Fact]
    public void NativeConnectionRetainsTheActualPassiveEndpointAndStartsPaused()
    {
        using var rig=new Rig();var loop=rig.Connect();Assert.False(loop.Capture().Initialized);Assert.Equal(1,rig.Peer.PhysicalSteps);
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());loop.InitializePaused();
        Assert.True(loop.Capture().Initialized);Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());
        Assert.Equal(1,rig.Peer.PhysicalSteps);Assert.Same(rig.Head.Last,rig.Head.ReadAcknowledgedEndpoint());
        Assert.All(rig.Sensory.Capture().Sources,s=>Assert.Equal(0,s.CompletedSteps));
    }

    [Fact]
    public void OneNativeStepWaitsForEveryOriginalSensoryPacketBeforeTheNextStep()
    {
        using var rig=new Rig();using var evidence=Evidence();var loop=rig.Connect();loop.InitializePaused();loop.Resume();
        for(int interval=0;interval<2;interval++)for(int chunk=0;chunk<4;chunk++)
        {
            var frame=loop.PublishNext();evidence?.WriteLine(Json(frame));evidence?.Flush();
            int commands=rig.Peer.Commands.Count;Assert.Same(frame,loop.PublishNext());Assert.Equal(commands,rig.Peer.Commands.Count);
            Assert.Equal(interval+2,rig.Peer.PhysicalSteps);Assert.Equal(chunk==3,frame.IntervalComplete);
            using var doc=JsonDocument.Parse(frame.CanonicalJson);var r=doc.RootElement;
            Assert.Equal(8,r.GetProperty("SensorySteps").GetArrayLength());Assert.Equal(2,r.GetProperty("ActualSourceReceipts").GetArrayLength());
            Assert.Equal(interval+2,r.GetProperty("ObservedHead").GetProperty("PhysicsStep").GetInt64());
            Assert.Equal(chunk==3,r.GetProperty("MotorFrame").GetProperty("CloseBodyIntervalRequested").GetBoolean());
            Assert.Equal(chunk==3?JsonValueKind.Object:JsonValueKind.Null,r.GetProperty("MotorFrame").GetProperty("ClosedStep").ValueKind);
            foreach(var source in rig.Sensory.Capture().Sources)
            {Assert.Equal(interval*16+(chunk+1)*4,source.CompletedSteps);Assert.Equal(source.CompletedSteps,source.AcknowledgedSteps);}
            loop.Acknowledge(frame.Sha256);loop.Acknowledge(frame.Sha256);
        }
        Assert.Equal(2,loop.Capture().CompletedIntervals);Assert.Equal(3,rig.Peer.PhysicalSteps);
        evidence?.WriteLine(Json(new{Final=loop.Capture(),PrescribedProtocolPeer=true,PassiveSensoryControl=true,
            NativeUnityExecuted=false,PhysiologicalFeedbackQualified=false,StandingQualified=false}));
    }

    [Fact]
    public void AForeignHeadOwnerCannotReplaceThisBodysOriginalObservation()
    {
        using var rig=new Rig();using var other=new Rig();string before=Json(rig.Circuit.Motor!.Capture());
        int commands=rig.Peer.Commands.Count;
        Assert.Throws<ArgumentException>(()=>rig.Connect(other.Head));Assert.Equal(commands,rig.Peer.Commands.Count);
        Assert.Equal(before,Json(rig.Circuit.Motor.Capture()));
    }

    [Fact]
    public void TheConductionLookaheadPolicyCannotBeSilentlyUsedForTheBodyBoundary()
    {
        using var rig=new Rig(CanalReceiverTimePolicy.KnownAfferentHorizon);string before=Json(rig.Circuit.Motor!.Capture());
        Assert.Throws<ArgumentException>(()=>rig.Connect());Assert.Equal(1,rig.Peer.PhysicalSteps);
        Assert.Equal(before,Json(rig.Circuit.Motor.Capture()));
    }

    [Fact]
    public void PauseAndResumeBetweenPacketsDoNotTakeAnotherPhysicalStep()
    {
        using var rig=new Rig();var loop=rig.Connect();loop.InitializePaused();loop.Resume();
        var first=loop.PublishNext();loop.Acknowledge(first.Sha256);loop.Pause();
        string sensory=Json(rig.Sensory.Capture());int commands=rig.Peer.Commands.Count;
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());Assert.Equal(commands,rig.Peer.Commands.Count);Assert.Equal(sensory,Json(rig.Sensory.Capture()));
        loop.Resume();for(int i=0;i<3;i++){var frame=loop.PublishNext();Assert.Equal(i==2,frame.IntervalComplete);loop.Acknowledge(frame.Sha256);}
        Assert.Equal(2,rig.Peer.PhysicalSteps);Assert.Equal(1,loop.Capture().CompletedIntervals);
    }

    [Fact]
    public void ACompletedNativeStepWithLostReplyFaultsWithoutResendingItsCommand()
    {
        using var rig=new Rig();var loop=rig.Connect();loop.InitializePaused();loop.Resume();
        var originalHead=rig.Peer.Corrupt;
        rig.Peer.Corrupt=reply=>
        {
            originalHead?.Invoke(reply);
            if(reply.operation=="step")throw new TimeoutException("Prescribed lost reply to the completed physical step.");
        };
        Assert.Throws<TimeoutException>(()=>loop.PublishNext());Assert.Equal(2,rig.Peer.PhysicalSteps);
        Assert.Equal("step",rig.Peer.Commands[^1].operation);Assert.Equal(1,rig.Body.CompletedPhysicsStep);
        var failed=loop.Capture();Assert.NotNull(failed.Failure);int commands=rig.Peer.Commands.Count;
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());Assert.Equal(commands,rig.Peer.Commands.Count);
        Assert.Equal(failed.RetainedEvidenceJson,loop.Capture().RetainedEvidenceJson);
        Assert.All(rig.Sensory.Capture().Sources,s=>Assert.Equal(0,s.CompletedSteps));
        FaultEvidence("lost-step",rig,failed);
    }

    [Fact]
    public void LostPreStepInspectionFaultsBeforeAnyAdditionalBodyOrSensoryAdvance()
    {
        using var rig=new Rig();var loop=rig.Connect();loop.InitializePaused();loop.Resume();rig.Peer.LoseReply=true;
        Assert.Throws<TimeoutException>(()=>loop.PublishNext());Assert.Equal(1,rig.Peer.PhysicalSteps);
        Assert.Equal("inspect",rig.Peer.Commands[^1].operation);Assert.Equal(1,rig.Body.CompletedPhysicsStep);
        var failed=loop.Capture();Assert.NotNull(failed.Failure);int commands=rig.Peer.Commands.Count;
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());Assert.Equal(commands,rig.Peer.Commands.Count);
        Assert.Equal(failed.RetainedEvidenceJson,loop.Capture().RetainedEvidenceJson);
        Assert.All(rig.Sensory.Capture().Sources,s=>Assert.Equal(0,s.CompletedSteps));
        FaultEvidence("lost-inspection",rig,failed);
    }

    static void FaultEvidence(string name,Rig rig,NativeCanalMotorStatus state)
    {
        string? root=Environment.GetEnvironmentVariable("NRE_NATIVE_FEEDBACK_EVIDENCE_DIR");if(string.IsNullOrWhiteSpace(root))return;
        if(!Path.IsPathFullyQualified(root))throw new ArgumentException("Absolute evidence directory required.");
        Directory.CreateDirectory(root);using var stream=new FileStream(Path.Combine(root,name+".json"),FileMode.CreateNew);
        JsonSerializer.Serialize(stream,new{Name=name,State=state,PeerPhysicalSteps=rig.Peer.PhysicalSteps,
            NativeAcknowledgedStep=rig.Body.CompletedPhysicsStep,NativeFaulted=rig.Body.Faulted,
            CommandsJson=JsonSerializer.Serialize(rig.Peer.Commands,NativeArticulatedBody.Json),PrescribedFault=true,
            NativeUnityExecuted=false,StandingQualified=false},Options);
    }
}

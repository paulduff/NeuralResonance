using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using Rig=NeuralResonanceEngine.DNNE.Tests.NativeCanalMotorLoopTests.Rig;

namespace NeuralResonanceEngine.DNNE.Tests;

// Real sensory, receiving, recurrent and motor owners against the prescribed
// protocol peer. The passive crossing control does not test sensory tuning.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class VestibularFeedbackTests
{
    private static AvatarSkullObservation Left(ArticulatedHeadFrame frame)=>
        frame.Samples.Single(s=>s.SensorId=="left").Observation;

    private static VestibularConvergenceConnection Mixed(Rig r,int count=16,bool crossing=false,
        CanalReceiverTimePolicy policy=CanalReceiverTimePolicy.ObservedHeadEndpoint)
    {
        var clock=new AvatarCanalAfferentClock(r.Clock,32,count);
        var template=AfferentEventObserverTests.Model(clock.SourceStepMs,session:r.Clock.SessionId);
        var id=StableNeuralIdentity.Create("native-loop-otolith-control",0);
        var cell=new AvatarVestibularAfferentDynamics(r.Clock.SessionId,id,template.Kernel,template.Settings,0,0,
            [new("p",0,0,5,140)],[new("p",new(.2,.3,.4),new(.2,.3,.4,.5))],
            [new("b",-45,new(.2,.3,.4,.5,.6,.7)),new("a",-65,new(.2,.3,.4,.5,.6,.7))],clock.SourceEpochMs);
        var projection=new AvatarVestibularBundleProjection(id,"diagnostic dimensional control",
            AvatarVestibularBundleReceptor.Otolith,0,new(2,3,5),7);
        var ear=new AvatarOtolithAfferentInput(clock,projection,cell,
            new("isolated-loop-gravity","otolith-control","a",crossing?-60:100),Left(r.Baseline),Left(r.Head.Last!),32);
        string instance=r.Sensory.Instance;
        ObservedAfferentRoute[] Routes()=>[new(StableNeuralIdentity.Create("mixed-loop-input"),instance,17,.25,1,8)];
        return new([new(new(r.MakeCanal(2)),Routes()),new(new(ear),Routes())],instance,
            Path.Combine(Path.GetTempPath(),"nre-feedback",Guid.NewGuid().ToString("N")),
            .0625,NeuralSubstrateSupply.ReferenceBath,timePolicy:policy);
    }

    private static NativeCanalMotorLoop Connect(Rig r,VestibularConvergenceConnection s,int chunk=4)=>
        new(r.Body,r.Head,r.Attachment,s,r.Circuit,"L",r.Muscles,2,chunk);

    private static VestibularNucleusProjection Outgoing(Rig r,VestibularConvergenceConnection s,string? instance=null)=>
        new(s,instance??s.Instance,"L",s.ReceiverStepMs,r.Circuit.InputRoutes,r.Circuit.InputRecipients);

    private static AvatarSkullObservation Next(OwnedVestibularAfferentSource source)
    {
        var old=JsonSerializer.Deserialize<AvatarSkullObservation>(source.Capture().Skull.RawObservationJson,
            new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
        long step=old.PhysicsStep+1;
        return old with{PhysicsStep=step,SampleId=PhysicalSampleProtocol.Identity(source.Clock.PhysicalClock,step)};
    }

    private static void Advance(VestibularConvergenceConnection s)
    {
        s.ConsumeHeads(s.OwnedSources.ToDictionary(f=>f.Source.CellId,Next));
        foreach(var f in s.OwnedSources)
            for(int i=0;i<f.Clock.SourceStepsPerInterval;i++)s.AdvanceNext(f.Source.CellId,i);
    }

    [Theory]
    [InlineData(false,16)]
    [InlineData(false,32)]
    [InlineData(true,16)]
    [InlineData(true,32)]
    public void AcknowledgedHeadDrivesBothSourcesThroughBothActualRecipients(bool crossing,int count)
    {
        using var r=new Rig();using var s=Mixed(r,count,crossing);
        var gravity=s.OwnedSources.Single(f=>!f.IsCanal);
        var loop=Connect(r,s);loop.InitializePaused();
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());Assert.Equal(1,r.Peer.PhysicalSteps);
        loop.Resume();
        var events=new List<double>();var arrivals=new List<double>();
        var evidence=Environment.GetEnvironmentVariable("NRE_MIXED_FEEDBACK_EVIDENCE");
        using var log=evidence is null?null:new StreamWriter(new FileStream(
            Path.Combine(evidence,$"feedback-{count}-{(crossing?"crossing":"quiet")}.jsonl"),FileMode.CreateNew)){AutoFlush=true};
        for(int interval=0;interval<3;interval++)
        {
            var start=Assert.IsType<AvatarOtolithHeadReceipt>(gravity.Capture().Head);
            Assert.Equal(r.Head.Last!.Samples.Single(x=>x.SensorId=="left").Kinematics,start.Skull);
            Assert.InRange(start.Bundle.Sample.DisplacementNanometers,32.42,32.44);
            for(int step=4;step<=count;step+=4)
            {
                var frame=loop.PublishNext();int commands=r.Peer.Commands.Count;
                Assert.Same(frame,loop.PublishNext());Assert.Equal(commands,r.Peer.Commands.Count);
                Assert.Equal(interval+2,r.Peer.PhysicalSteps);Assert.Equal(step==count,frame.IntervalComplete);
                Assert.Equal(VestibularProjectionOutbox.Hash(frame.CanonicalJson),frame.Sha256);
                using var doc=JsonDocument.Parse(frame.CanonicalJson);var root=doc.RootElement;
                Assert.Equal(NativeCanalMotorLoop.MixedVersion,root.GetProperty("Version").GetString());
                Assert.Equal(2,root.GetProperty("MechanicalInputs").GetArrayLength());
                Assert.Equal(step<=16?8:4,root.GetProperty("SensorySteps").GetArrayLength());
                var g=Assert.IsType<AvatarOtolithAfferentState>(gravity.Capture().Original);
                Assert.Equal(start.Bundle.Sample.DisplacementNanometers,g.LastReceipt!.HeldDisplacementNanometers);
                Assert.Equal(r.Head.Last!.Samples.Single(x=>x.SensorId=="left").Kinematics,g.ActualSkull);
                foreach(var f in s.OwnedSources)
                {
                    var state=f.Capture();int n=f.Clock.SourceStepsPerInterval;
                    Assert.Equal(interval*n+Math.Min(step,n),state.CompletedSteps);
                    Assert.Equal(state.CompletedSteps,state.AcknowledgedSteps);
                    Assert.Equal(step<n,state.HasPendingInterval);Assert.Null(state.PendingPacket);
                }
                var original=root.GetProperty("OriginalNucleus").Deserialize<CanalConvergenceFrame>()!;
                var projected=root.GetProperty("Projected").Deserialize<VestibularProjectionFrame>()!;
                Assert.Equal(VestibularProjectionOutbox.Hash(original.CanonicalJson),original.Sha256);
                Assert.Equal(original.Sha256,projected.SourceFrameSha256);Assert.Equal(original.Sequence,projected.Sequence);
                using var nucleus=JsonDocument.Parse(original.CanonicalJson);var v=nucleus.RootElement;
                Assert.Equal(VestibularConvergenceConnection.MixedVersion,v.GetProperty("Version").GetString());
                Assert.True(projected.CompletedThroughMs<=r.Head.Last.NeuralMs);
                Assert.Equal(v.GetProperty("ReceiverThroughMs").GetDouble(),projected.CompletedThroughMs);
                foreach(var packet in v.GetProperty("Packets").EnumerateArray())
                foreach(var e in packet.GetProperty("Events").EnumerateArray())
                {
                    Assert.Equal(gravity.Source.InstanceKey,packet.GetProperty("Source").GetProperty("InstanceKey").GetString());
                    events.Add(e.GetProperty("CrossingTimeMs").GetDouble());
                }
                foreach(var d in v.GetProperty("ActualDeliveries").EnumerateArray())
                {
                    var spike=JsonSerializer.Deserialize<SpikeMessage>(d.GetProperty("OriginalJson").GetString()!)!;
                    Assert.Equal(gravity.Source.InstanceKey,spike.SourceInstanceKey);
                    Assert.Equal(17,d.GetProperty("ActualTargetIndex").GetInt32());
                    arrivals.Add(d.GetProperty("AppliedAtMs").GetDouble());
                }
                var receipts=root.GetProperty("ActualSourceReceipts").Deserialize<VestibularProjectionReceipt[]>()!;
                var circuit=r.Circuit.Capture();Assert.Equal(2,receipts.Length);Assert.Equal(2,projected.Packets.Count);
                foreach(var receiver in new[]{circuit.Reticular,circuit.Spinal})
                {
                    var progress=Assert.Single(receiver.Sources,x=>x.SourceInstance==s.Instance);
                    var receipt=Assert.Single(receipts,x=>x==progress.LastReceipt);
                    var packet=Assert.Single(projected.Packets,x=>x.TargetInstance==receipt.TargetInstance);
                    Assert.Equal(original.Sequence,progress.Sequence);Assert.Equal(original.Sequence,receipt.SourceSequence);
                    Assert.Equal(original.Sha256,receipt.SourceFrameSha256);Assert.Equal(packet.Sha256,receipt.PacketSha256);
                    Assert.Equal(packet.EventCount,receipt.AcceptedEvents);
                }
                Assert.Equal(step==count,root.GetProperty("MotorFrame").GetProperty("CloseBodyIntervalRequested").GetBoolean());
                log?.WriteLine(JsonSerializer.Serialize(new{
                    frame.Sequence,frame.Sha256,frame.IntervalComplete,r.Head.Last.PhysicsStep,
                    g.LastReceipt.HeldDisplacementNanometers,Original=original.Sha256,
                    projected.CompletedThroughMs,HeadThroughMs=r.Head.Last.NeuralMs,
                    Packets=projected.Packets.Select(p=>new{p.TargetInstance,p.Sha256,p.EventCount}),Receipts=receipts,
                    Observed=events.ToArray(),Arrived=arrivals.ToArray()}));
                Assert.Throws<ArgumentException>(()=>loop.Acknowledge("foreign"));
                loop.Acknowledge(frame.Sha256);loop.Acknowledge(frame.Sha256);
            }
        }
        Assert.Equal(3,loop.Capture().CompletedIntervals);
        Assert.Equal(crossing?1:0,events.Count);Assert.Equal(events.Select(t=>t+.25),arrivals);
    }

    [Fact]
    public void BothActualReceiptsAreRequiredEvenWhenQuiet()
    {
        using var r=new Rig();using var s=Mixed(r);var owner=Outgoing(r,s);Advance(s);
        var frame=owner.PublishCompleted();var original=s.Capture().Pending!;
        var receipts=r.Circuit.AdmitSource(frame);Assert.Equal(2,receipts.Count);
        Assert.Same(frame,owner.PublishCompleted());Assert.Same(receipts,r.Circuit.AdmitSource(frame));
        Assert.Throws<ArgumentException>(()=>owner.Accept(receipts[0] with{PacketSha256=new string('0',64)}));
        owner.Accept(receipts[1]);owner.Accept(receipts[1]);
        Assert.Throws<InvalidOperationException>(()=>owner.ReleaseSource(frame.Sha256));
        Assert.Same(original,s.Capture().Pending);Assert.All(s.OwnedSources,f=>Assert.Equal(0,f.Capture().AcknowledgedSteps));
        owner.Accept(receipts[0]);owner.ReleaseSource(frame.Sha256);owner.ReleaseSource(frame.Sha256);
        Assert.Null(s.Capture().Pending);Assert.All(s.OwnedSources,f=>Assert.Equal(16,f.Capture().AcknowledgedSteps));
    }

    [Fact]
    public void AQuietNucleusCannotBeRelabelled()
    {
        using var r=new Rig();using var s=Mixed(r);
        Assert.Throws<ArgumentException>(()=>Outgoing(r,s,"isolated-foreign"));
        Assert.Null(s.Capture().Pending);Assert.Equal(0,s.Capture().ReceiverTicks);
    }

    [Fact]
    public void ExternalSealIsDetectedBeforeTheReceivingNeuronAdvances()
    {
        using var r=new Rig();using var s=Mixed(r);var owner=Outgoing(r,s);Advance(s);
        var f=s.OwnedSources.Single(x=>!x.IsCanal);var sealedPacket=f.Seal();
        Assert.Throws<InvalidOperationException>(()=>owner.PublishCompleted());
        Assert.Same(sealedPacket,f.Capture().PendingPacket);Assert.Equal(0,s.Capture().ReceiverTicks);
        Assert.Null(owner.Capture().Outgoing.Pending);
    }

    [Fact]
    public void ABypassedPeripheralAcknowledgementPreventsFurtherAcceptance()
    {
        using var r=new Rig();using var s=Mixed(r);var owner=Outgoing(r,s);Advance(s);
        var frame=owner.PublishCompleted();var receipts=r.Circuit.AdmitSource(frame);
        var f=s.OwnedSources.Single(x=>!x.IsCanal);f.AcknowledgePacket(f.Capture().PendingPacket!.Fingerprint);
        Assert.Throws<InvalidOperationException>(()=>owner.Accept(receipts[0]));
        Assert.Empty(owner.Capture().Outgoing.Receipts);Assert.Same(frame,owner.Capture().Outgoing.Pending);
        Assert.Equal(0,s.OwnedSources.Single(x=>x.IsCanal).Capture().AcknowledgedSteps);
    }

    [Fact]
    public void SourceMovementOutsideTheOwnerStopsBeforeAnotherPhysicalCommand()
    {
        using var r=new Rig();using var s=Mixed(r);var loop=Connect(r,s);loop.InitializePaused();loop.Resume();
        var f=s.OwnedSources.Single(x=>!x.IsCanal);f.ConsumeHead(Next(f));int before=r.Peer.Commands.Count;
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());
        Assert.Equal(before,r.Peer.Commands.Count);Assert.Equal(1,r.Peer.PhysicalSteps);
        Assert.NotNull(loop.Capture().Failure);Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());
    }

    [Fact]
    public void ABodyCannotUseConductionLookaheadOrOversizePackets()
    {
        using var r=new Rig();using var s=Mixed(r,policy:CanalReceiverTimePolicy.KnownAfferentHorizon);
        Assert.Throws<ArgumentException>(()=>Connect(r,s));
        using var fresh=Mixed(r);Assert.Throws<ArgumentException>(()=>Connect(r,fresh,17));
        Assert.Equal(1,r.Peer.PhysicalSteps);
    }

    [Theory]
    [InlineData(false,100)]
    [InlineData(true,100)]
    [InlineData(false,-60)]
    [InlineData(true,-60)]
    public void CanalOnlyHandoffMatchesDirectOriginalStepProjection(bool bound,double threshold)
    {
        using var f=new CanalNucleusProjectionTests.Fixture(bound?CanalReceiverTimePolicy.ObservedHeadEndpoint:CanalReceiverTimePolicy.KnownAfferentHorizon,threshold);
        var owner=f.Connect();var routes=VestibularProjectionOutboxTests.Routes();
        var direct=new VestibularProjectionOutbox(f.Source.Instance,"L",f.Source.Capture().ReceiverThroughMs,.0625,
            routes,VestibularProjectionOutboxTests.Recipients(routes));
        Assert.Equal(direct.Fingerprint,owner.Fingerprint);f.Advance();
        var frame=owner.PublishCompleted();var original=f.Source.Capture().Pending!;
        using var doc=JsonDocument.Parse(original.CanonicalJson);var root=doc.RootElement;
        Assert.Equal(CanalConvergenceConnection.Version,root.GetProperty("Version").GetString());
        var expected=direct.Stage(original.Sequence,original.CanonicalJson,original.Sha256,root.GetProperty("ReceiverTicks").GetInt64(),
            root.GetProperty("ReceiverThroughMs").GetDouble(),root.GetProperty("ReceiverStepJson").EnumerateArray().Select(x=>x.GetString()!).ToArray());
        Assert.Equal(JsonSerializer.Serialize(expected),JsonSerializer.Serialize(frame));
        foreach(var p in expected.Packets)
        {
            var receipt=VestibularProjectionOutboxTests.Receipt(p);direct.Accept(receipt);owner.Accept(receipt);
        }
        direct.Release(expected.Sha256);owner.ReleaseSource(frame.Sha256);
        Assert.Equal(JsonSerializer.Serialize(direct.Capture()),JsonSerializer.Serialize(owner.Capture().Outgoing));
    }
}

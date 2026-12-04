using System.Text.Json;
using NeuralResonanceEngine.Shared.Contracts;
using static NeuralResonanceEngine.DNNE.Tests.ArticulatedTendonBridgeTests;

namespace NeuralResonanceEngine.DNNE.Tests;

[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class NativeFeedbackKeepaliveTests
{
    sealed class Wall : TimeProvider
    {
        long ticks;
        public override long TimestampFrequency=>TimeSpan.TicksPerSecond;
        public override long GetTimestamp()=>ticks;
        internal void Advance(TimeSpan value)=>ticks=checked(ticks+value.Ticks);
    }
    sealed class Rig
    {
        internal readonly Peer Peer=NativeArticulatedHeadInputTests.Prepared();
        internal readonly NativeArticulatedBody Body;
        internal readonly PhysicalSampleClock Clock;
        internal readonly NativeArticulatedHeadInput Head;
        internal Rig()
        {
            Body=Peer.Host();Clock=new(Session,"keepalive-peer","avatar_unity_body",0,Body.PhysicsStepMs,0,1000);
            Head=new(Body,Clock);Head.ReadAcknowledgedEndpoint();Body.InitializePassiveInterval(Clock);Head.ReadAcknowledgedEndpoint();
        }
        internal string File(string name)
        {
            var directory=Environment.GetEnvironmentVariable("NRE_NATIVE_KEEPALIVE_EVIDENCE_DIR")??
                Path.Combine(Path.GetTempPath(),"native-keepalive",Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(directory);return Path.Combine(directory,name+".jsonl");
        }
    }
    [Fact]
    public void WallTimeInspectionPreservesTheOriginalPhysicalAndHeadEndpoint()
    {
        var rig=new Rig();var wall=new Wall();var original=rig.Body.Last;var head=rig.Head.Last;int commands=rig.Peer.Commands.Count;
        using var keeper=new NativeFeedbackKeepalive(rig.Body,rig.Head,rig.Clock,TimeSpan.FromSeconds(30),rig.File("unchanged"),wall);
        Assert.False(keeper.InspectIfDue());wall.Advance(TimeSpan.FromSeconds(29));Assert.False(keeper.InspectIfDue());
        Assert.Equal(commands,rig.Peer.Commands.Count);wall.Advance(TimeSpan.FromSeconds(1));Assert.True(keeper.InspectIfDue());
        Assert.Equal(commands+1,rig.Peer.Commands.Count);Assert.Equal("inspect",rig.Peer.Commands[^1].operation);
        Assert.Equal(original.physicsStep,rig.Body.Last.physicsStep);Assert.Equal(original.stateJson,rig.Body.Last.stateJson);
        Assert.Equal(original.observationsJson,rig.Body.Last.observationsJson);Assert.Same(head,rig.Head.Last);
        Assert.Equal(1,keeper.InspectionCount);Assert.False(keeper.InspectIfDue());Assert.Equal(commands+1,rig.Peer.Commands.Count);
    }
    [Fact]
    public void RepeatedHeartbeatsConsumeNoPhysicalOrNeuralInterval()
    {
        var rig=new Rig();var wall=new Wall();var original=rig.Head.Last;int physical=rig.Peer.PhysicalSteps;
        using var keeper=new NativeFeedbackKeepalive(rig.Body,rig.Head,rig.Clock,TimeSpan.FromSeconds(30),rig.File("repeated"),wall);
        for(int i=0;i<3;i++){wall.Advance(TimeSpan.FromMinutes(1));Assert.True(keeper.InspectIfDue());Assert.Same(original,rig.Head.Last);}
        Assert.Equal(physical,rig.Peer.PhysicalSteps);Assert.Equal(original!.NeuralMs,rig.Head.Last!.NeuralMs);Assert.Equal(3,keeper.InspectionCount);
    }
    [Fact]
    public void LostInspectionReplyFaultsWithoutResendingIt()
    {
        var rig=new Rig();var wall=new Wall();int commands=rig.Peer.Commands.Count;int physical=rig.Peer.PhysicalSteps;
        using var keeper=new NativeFeedbackKeepalive(rig.Body,rig.Head,rig.Clock,TimeSpan.FromSeconds(30),rig.File("lost"),wall);
        rig.Peer.LoseReply=true;wall.Advance(TimeSpan.FromSeconds(30));Assert.Throws<TimeoutException>(()=>keeper.InspectIfDue());
        Assert.NotNull(keeper.Failure);Assert.True(rig.Body.Faulted);Assert.Equal(commands+1,rig.Peer.Commands.Count);
        Assert.Equal(physical,rig.Peer.PhysicalSteps);Assert.Equal(0,keeper.InspectionCount);
        Assert.Throws<InvalidOperationException>(()=>keeper.InspectIfDue());Assert.Equal(commands+1,rig.Peer.Commands.Count);
    }
    [Fact]
    public void ForeignHeadAndUnsafeHeartbeatIntervalsAreRejectedBeforeAnyRequest()
    {
        var rig=new Rig();var other=new Rig();int commands=rig.Peer.Commands.Count;
        foreach(var interval in new[]{TimeSpan.Zero,TimeSpan.FromSeconds(-1),TimeSpan.FromSeconds(61)})
            Assert.Throws<ArgumentException>(()=>new NativeFeedbackKeepalive(rig.Body,rig.Head,rig.Clock,interval,rig.File("invalid")));
        Assert.Throws<ArgumentException>(()=>new NativeFeedbackKeepalive(rig.Body,other.Head,rig.Clock,TimeSpan.FromSeconds(30),rig.File("foreign")));
        Assert.Equal(commands,rig.Peer.Commands.Count);
    }

    static string Journal(string name)
    {
        var folder=Environment.GetEnvironmentVariable("NRE_NATIVE_KEEPALIVE_EVIDENCE_DIR")??
            Path.Combine(Path.GetTempPath(),"native-keepalive-loop",Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(folder);return Path.Combine(folder,name+".jsonl");
    }
    [Fact]
    public void TheJoinedLoopKeepsEveryOriginalSourceStepAndDoesNotInspectARetriedFrame()
    {
        using var rig=new NativeCanalMotorLoopTests.Rig();var wall=new Wall();
        using var keeper=new NativeFeedbackKeepalive(rig.Body,rig.Head,rig.Clock,TimeSpan.FromSeconds(30),Journal("loop"),wall);
        var loop=rig.Connect(keepalive:keeper);loop.InitializePaused();loop.Resume();
        for(int i=0;i<4;i++)
        {
            wall.Advance(TimeSpan.FromSeconds(30));var frame=loop.PublishNext();int commands=rig.Peer.Commands.Count;
            Assert.Equal(i==3,frame.IntervalComplete);wall.Advance(TimeSpan.FromSeconds(30));
            Assert.Same(frame,loop.PublishNext());Assert.Equal(commands,rig.Peer.Commands.Count);loop.Acknowledge(frame.Sha256);
        }
        Assert.Equal(1,loop.Capture().CompletedIntervals);Assert.Equal(2,rig.Peer.PhysicalSteps);Assert.Equal(4,keeper.InspectionCount);
        Assert.All(rig.Sensory.Capture().Sources,s=>{Assert.Equal(16,s.CompletedSteps);Assert.Equal(s.CompletedSteps,s.AcknowledgedSteps);});
    }
    [Fact]
    public void KeepaliveFailurePausesTheJoinedLoopBeforeAnyFurtherBodyOrSourceStep()
    {
        using var rig=new NativeCanalMotorLoopTests.Rig();var wall=new Wall();
        using var keeper=new NativeFeedbackKeepalive(rig.Body,rig.Head,rig.Clock,TimeSpan.FromSeconds(30),Journal("loop-lost"),wall);
        var loop=rig.Connect(keepalive:keeper);loop.InitializePaused();loop.Resume();int commands=rig.Peer.Commands.Count;
        rig.Peer.LoseReply=true;wall.Advance(TimeSpan.FromSeconds(30));Assert.Throws<TimeoutException>(()=>loop.PublishNext());
        Assert.NotNull(loop.Capture().Failure);Assert.Equal(1,rig.Peer.PhysicalSteps);Assert.Equal(commands+1,rig.Peer.Commands.Count);
        Assert.All(rig.Sensory.Capture().Sources,s=>Assert.Equal(0,s.CompletedSteps));
        using var state=JsonDocument.Parse(loop.Capture().RetainedEvidenceJson);
        Assert.False(state.RootElement.GetProperty("MotorState").GetProperty("Body").GetProperty("Running").GetBoolean());
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());Assert.Equal(commands+1,rig.Peer.Commands.Count);
    }
}

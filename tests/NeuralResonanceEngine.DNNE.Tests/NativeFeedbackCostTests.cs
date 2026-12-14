using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using Rig=NeuralResonanceEngine.DNNE.Tests.NativeCanalMotorLoopTests.Rig;

namespace NeuralResonanceEngine.DNNE.Tests;

[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class NativeFeedbackCostTests
{
    [Fact]
    public void NestedAndRepeatedSlicesPartitionTheSameWallAndAllocationCounters()
    {
        long t=10,b=30;
        using var interval=new NativeFeedbackCost(()=>new(t,b));
        t+=3;b+=2;
        using(NativeFeedbackCost.Enter(FeedbackPhase.MotorPool))
        {
            t+=1;b+=17;
            using(NativeFeedbackCost.Enter(FeedbackPhase.DetailedMotorSample)){t+=7;b+=120;}
            t+=5;b+=3;
            using(NativeFeedbackCost.Enter(FeedbackPhase.MotorPool)){t+=4;b+=10;}
        }
        t+=8;b+=5;
        var report=interval.Finish();
        Assert.Equal(28,report.WallTicks);Assert.Equal(157,report.ThreadManagedBytes);
        Assert.Contains(new FeedbackCostRow("MotorPool",2,10,30),report.Phases);
        Assert.Contains(new FeedbackCostRow("DetailedMotorSample",1,7,120),report.Phases);
        Assert.Contains(new FeedbackCostRow("Other",1,11,7),report.Phases);
        Assert.Equal(report.WallTicks,report.Phases.Sum(p=>p.Ticks));
        Assert.Equal(report.ThreadManagedBytes,report.Phases.Sum(p=>p.ManagedBytes));
        Assert.False(NativeFeedbackCost.Enabled);
    }

    [Fact]
    public void AnUnclosedOrOutOfOrderBoundaryCannotReportSuccess()
    {
        using var interval=new NativeFeedbackCost();
        Assert.Throws<InvalidOperationException>(()=>new NativeFeedbackCost());
        var outer=NativeFeedbackCost.Enter(FeedbackPhase.BodyAdvance);
        var inner=NativeFeedbackCost.Enter(FeedbackPhase.CommandPublish);
        Assert.Throws<InvalidOperationException>(()=>interval.Finish());
        Assert.Throws<InvalidOperationException>(outer.Dispose);
        inner.Dispose();
        Assert.Throws<InvalidOperationException>(inner.Dispose);
        outer.Dispose();
        interval.Finish();
        Assert.Throws<InvalidOperationException>(()=>interval.Finish());
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void RegressingCountersCannotProduceAPartialReport(bool wall)
    {
        var sample=new NativeFeedbackCost.Reading(2,2);
        using(var interval=new NativeFeedbackCost(()=>sample))
        {
            sample=wall?new(1,3):new(3,1);
            Assert.Throws<InvalidOperationException>(()=>interval.Finish());
        }
        Assert.False(NativeFeedbackCost.Enabled);
    }

    [Fact]
    public void AbortingAnIntervalDoesNotLeakIntoTheNextOne()
    {
        void Abort()
        {
            using var interval=new NativeFeedbackCost();
            using var phase=NativeFeedbackCost.Enter(FeedbackPhase.Archive);
            throw new IOException();
        }
        Assert.Throws<IOException>(Abort);
        Assert.False(NativeFeedbackCost.Enabled);
        using var fresh=new NativeFeedbackCost();
        Assert.All(fresh.Finish().Phases.Where(p=>p.Phase!="Other"),r=>Assert.Equal(0,r.Entries));
    }

    [Fact]
    public void AForeignThreadCannotRecordAgainstOrCloseTheBodyClock()
    {
        using var interval=new NativeFeedbackCost();
        Exception? failure=null;
        bool foreignActive=true;
        var worker=new Thread(()=>
        {
            foreignActive=NativeFeedbackCost.Enabled;
            using var phase=NativeFeedbackCost.Enter(FeedbackPhase.Archive);
            failure=Record.Exception(interval.Dispose);
        });
        worker.Start();worker.Join();
        Assert.False(foreignActive);Assert.IsType<InvalidOperationException>(failure);
        Assert.Equal(0,interval.Finish().Phases.Single(p=>p.Phase=="Archive").Entries);
    }

    [Fact]
    public void InstrumentationLeavesOriginalBodyAndBiologicalEvidenceUnchanged()
    {
        var plain=Capture(false);
        var observed=Capture(true);
        Assert.Equal(plain,observed);
        Assert.False(NativeFeedbackCost.Enabled);
    }

    private static string Capture(bool measure)
    {
        NativePlantarFeedback Feet(NativeArticulatedBody body,PhysicalSampleClock clock)=>
            new(body,clock,NativeCanalMotorLoopTests.Instance,new(.002,.015),4,false,k=>
            {
                var reply=body.ReadAcknowledgedForSensory();
                var sample=new PlantarPointEndpoint(reply.sessionId,reply.stateHash,reply.observationsHash,
                    body.ObservationSequence,k,[new("left_foot",[]),new("right_foot",[])]);
                return JsonSerializer.Serialize(sample,NativeArticulatedBody.Json);
            });
        using var rig=new Rig(makeFeet:Feet);
        var loop=rig.Connect(feet:rig.Feet);
        loop.InitializePaused();loop.Resume();
        int before=rig.Peer.Commands.Count;
        using var costs=measure?new NativeFeedbackCost():null;
        for(int i=0;i<4;i++)
        {
            var frame=loop.PublishNext();
            Assert.Same(frame,loop.PublishNext());Assert.Equal(i==3,frame.IntervalComplete);
            loop.Acknowledge(frame.Sha256);
        }
        if(costs is not null)
        {
            var r=costs.Finish();
            long Count(FeedbackPhase phase)=>r.Phases.Single(p=>p.Phase==phase.ToString()).Entries;
            Assert.Equal(rig.Peer.Commands.Count-before,Count(FeedbackPhase.CommandPublish));
            Assert.Equal(Count(FeedbackPhase.CommandPublish),Count(FeedbackPhase.ReplyWaitAndDecode));
            Assert.Equal(Count(FeedbackPhase.CommandPublish),Count(FeedbackPhase.ReplyValidation));
            Assert.Equal(1,Count(FeedbackPhase.FootInput));
            Assert.Equal(1,Count(FeedbackPhase.MuscleClosure));
            Assert.Equal(32,Count(FeedbackPhase.VestibularAdvance));
            Assert.Equal(32,Count(FeedbackPhase.SensorySnapshot));
            Assert.True(Count(FeedbackPhase.StatusRead)>0&&Count(FeedbackPhase.Evidence)>0);
        }
        loop.Pause();
        var circuit=rig.Circuit.Capture();
        var final=rig.Circuit.Motor!.Capture();
        // Use the peer's stable session and quiet original sources. Keep all
        // physical commands, intracellular states, emissions and muscle fields.
        return JsonSerializer.Serialize(new{
            Body=JsonSerializer.Serialize(rig.Body.Last,NativeArticulatedBody.Json),
            Commands=JsonSerializer.Serialize(rig.Peer.Commands,NativeArticulatedBody.Json),
            Sensory=rig.Sensory.Capture().Sources,Feet=rig.Feet!.Capture(),
            Spinal=circuit.Spinal.Actual,Reticular=circuit.Reticular.Actual,
            final.Cells,Muscles=loop.CaptureMuscles(),Intervals=loop.Capture().CompletedIntervals
        },new JsonSerializerOptions{NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals});
    }
}

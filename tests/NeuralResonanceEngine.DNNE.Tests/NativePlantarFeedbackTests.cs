using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using Rig=NeuralResonanceEngine.DNNE.Tests.NativeCanalMotorLoopTests.Rig;

namespace NeuralResonanceEngine.DNNE.Tests;

// The protocol peer prescribes motion and impulses. All Merkel integration,
// packet handling, receiving cells and motor scheduling are the real owners.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class NativePlantarFeedbackTests
{
    private static readonly PlantarStressGeometry Geometry=new(.002,.015);
    private const string Nucleus=NativeCanalMotorLoopTests.Instance;

    private sealed class Points(bool cut=false,long loaded=2,string? fault=null,bool right=false)
    {
        internal readonly List<long> Reads=[];
        internal NativePlantarFeedback Attach(NativeArticulatedBody body,PhysicalSampleClock clock)=>
            new(body,clock,Nucleus,Geometry,4,cut,k=>
            {
                Reads.Add(k);
                var reply=body.ReadAcknowledgedForSensory();
                var site=Geometry.Site(new(right?PlantarSide.Right:PlantarSide.Left,PlantarRegion.HeelMedial),0);
                PlantarVector impulse=new(0,clock.PhysicsStepMs/1000,0);
                PlantarPair hit=new(true,impulse,[new(default,new(0,1,0),impulse,new(site.X,-.04,site.Z),0,true,"Physical floor")]);
                PlantarPointEndpoint sample=new(reply.sessionId,reply.stateHash,reply.observationsHash,body.ObservationSequence,k,
                    [new("left_foot",k==loaded&&!right?[hit]:[]),new("right_foot",k==loaded&&right?[hit]:[])]);
                if(k==2)
                {
                    sample=fault switch
                    {
                        "inspection"=>sample with{Sequence=reply.sequence},
                        "old-counter"=>sample with{Sequence=2*k-1},
                        "state"=>sample with{StateHash=new string('0',64)},
                        "observation"=>sample with{ObservationsHash=new string('0',64)},
                        "session"=>sample with{SessionId=Guid.NewGuid().ToString("N")},
                        "step"=>sample with{PhysicsStep=k+1},
                        "omitted-foot"=>sample with{Feet=[sample.Feet[0]]},
                        _=>sample
                    };
                    if(fault=="missing")throw new FileNotFoundException();
                }
                string text=JsonSerializer.Serialize(sample,NativeArticulatedBody.Json);
                return k==2&&fault=="duplicate"?"{\"physicsStep\":2,"+text[1..]:text;
            });
    }

    private static NativeFootInterval RunInterval(NativeCanalMotorLoop loop,Rig rig)
    {
        NativeFootInterval? result=null;
        for(int chunk=0;chunk<4;chunk++)
        {
            var original=loop.PublishNext();
            Assert.Same(original,loop.PublishNext());
            Assert.Equal(chunk==3,original.IntervalComplete);
            using var doc=JsonDocument.Parse(original.CanonicalJson);
            var root=doc.RootElement;
            Assert.Equal(NativePlantarFeedback.Version,root.GetProperty("Version").GetString());
            var feet=root.GetProperty("PlantarInterval");
            if(chunk==0)
            {
                result=feet.Deserialize<NativeFootInterval>()!;
                var head=root.GetProperty("Feedback").GetProperty("ObservedHead");
                Assert.Equal(head.GetProperty("PhysicsStep").GetInt64(),result.Next.Load.Step);
                Assert.Equal(head.GetProperty("BodyStateSha256").GetString(),result.Next.StateHash);
                Assert.Equal(head.GetProperty("ObservationsSha256").GetString(),result.Next.ObservationsHash);
                Assert.Equal(result.Next.Load.AvailableAtMs,result.Held.Load.UntilMs);
                Assert.Equal(rig.Peer.Commands.Last(c=>c.operation=="step").sequence,result.Next.CommandSequence);
                Assert.Equal(32,result.Steps.Count);
                Assert.Equal(8,result.Admissions.Count);
                Assert.Equal(8,result.Admissions.Select(a=>a.Packet.Source.CellId).Distinct().Count());
                Assert.All(result.Admissions,a=>
                {
                    Assert.Equal(result.Held.Load.AvailableAtMs,a.Packet.StartMs);
                    Assert.Equal(result.Held.Load.UntilMs,a.Packet.EndMs);
                    Assert.Equal(a.Packet.Fingerprint,a.Receipt.PacketFingerprint);
                    Assert.Equal(a.Packet.Events.Count,a.Receipt.Deliveries.Count);
                });
            }
            else Assert.Equal(JsonValueKind.Null,feet.ValueKind);
            loop.Acknowledge(original.Sha256);loop.Acknowledge(original.Sha256);
            if(chunk==0)
            {
                loop.Pause();Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());loop.Resume();
            }
        }
        return result!;
    }

    [Theory]
    [InlineData(false,false)]
    [InlineData(false,true)]
    [InlineData(true,false)]
    public void LoadsAreHeldOnlyAfterCaptureAndArriveOnTheOriginalSide(bool cut,bool right)
    {
        var points=new Points(cut,right:right);
        using var rig=new Rig(makeFeet:points.Attach);
        var loop=rig.Connect(feet:rig.Feet);
        loop.InitializePaused();
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());
        Assert.Equal(new long[]{0,1},points.Reads);
        Assert.Equal(0,rig.Feet!.CompletedIntervals);
        rig.Body.CaptureGeometry(); // An extra inspection must not create another point sample.
        loop.Resume();
        var first=RunInterval(loop,rig);
        int index=right?4:0;
        Assert.All(first.Steps,s=>Assert.Equal(default,s.Input));
        Assert.Empty(first.Admissions.SelectMany(a=>a.Packet.Events));
        Assert.True(first.Next.Load.Fields[index].Pascals.Eight>0);
        var second=RunInterval(loop,rig);
        Assert.Equal(first.Next.Load.SourceDigest,second.Held.Load.SourceDigest);
        Assert.Equal(new long[]{0,1,2,3},points.Reads);
        Assert.Equal(2,rig.Feet.CompletedIntervals);
        Assert.Equal(2,loop.Capture().CompletedIntervals);
        Assert.All(second.Next.Load.Fields,f=>Assert.Equal(default,f.Pascals));
        for(int i=0;i<second.Steps.Count;i++)
            Assert.Equal(cut?default:second.Held.Load.Fields[i%8].Pascals,second.Steps[i].Input);
        var events=second.Admissions.SelectMany(p=>p.Receipt.Deliveries).ToArray();
        if(cut){Assert.Empty(events);return;}
        var delivered=Assert.Single(events);
        var spike=Assert.Single(second.Steps,s=>s.Spike is not null).Spike!;
        Assert.Equal(spike.EventId,delivered.OriginalEventId);
        Assert.Equal(right?10:8,delivered.TargetCell);
        Assert.Equal(spike.TimeMs+2.5,delivered.ScheduledArrivalMs);
        Assert.True(spike.TimeMs>second.Held.Load.AvailableAtMs);
        Assert.Equal(1,rig.Circuit.Capture().Spinal.Actual.QueuedEvents);
    }

    [Fact]
    public void OriginalHeelImpulseReachesItsActualSpinalContactOnceAfterConduction()
    {
        var points=new Points(loaded:1);
        using var rig=new Rig(makeFeet:points.Attach);
        var loop=rig.Connect(feet:rig.Feet,sensoryStepsPerFibre:16);
        loop.InitializePaused();loop.Resume();
        var admitted=new List<AfferentDeliveryEvidence>();
        var applied=new List<RubralInputDelivery>();
        var learning=new List<ContactLearningObservation>();
        using var evidence=OpenEvidence();
        // The peer has a 0.125 ms body grid. Follow the event past its full
        // 2.5 ms conduction delay and retain a further interval for duplicates.
        for(int k=0;k<22;k++)
        {
            var frame=loop.PublishNext();
            evidence?.WriteLine(JsonSerializer.Serialize(frame));
            Assert.True(frame.IntervalComplete);
            using var outer=JsonDocument.Parse(frame.CanonicalJson);
            var interval=outer.RootElement.GetProperty("PlantarInterval").Deserialize<NativeFootInterval>()!;
            admitted.AddRange(interval.Admissions.SelectMany(a=>a.Receipt.Deliveries));
            using var motor=JsonDocument.Parse(outer.RootElement.GetProperty("Feedback").GetProperty("MotorFrame")
                .GetProperty("CanonicalJson").GetString()!);
            foreach(var recurrent in motor.RootElement.GetProperty("NeuronalFrames").EnumerateArray())
            {
                using var original=JsonDocument.Parse(recurrent.GetProperty("CanonicalJson").GetString()!);
                foreach(var transfer in original.RootElement.GetProperty("Transfers").EnumerateArray())
                {
                    if(transfer.GetProperty("Source").GetInt32()!=(int)StructureId.SpinalCordMotor)continue;
                    using var receiving=JsonDocument.Parse(transfer.GetProperty("Original").GetProperty("CanonicalJson").GetString()!);
                    var row=receiving.RootElement;
                    applied.AddRange(row.GetProperty("ActualDeliveries").Deserialize<RubralInputDelivery[]>()!.Where(d=>
                        JsonSerializer.Deserialize<SpikeMessage>(d.OriginalJson)!.ProjectionId==ObservedPlantarOrigin.CutaneousProjection));
                    learning.AddRange(row.GetProperty("Plantar").GetProperty("Learning").Deserialize<ContactLearningObservation[]>()!);
                }
            }
            loop.Acknowledge(frame.Sha256);
        }
        var route=Assert.Single(admitted);
        var delivery=Assert.Single(applied);
        var local=Assert.Single(learning);
        Assert.Equal(route.DeliveryId,delivery.OriginalMessageId);
        Assert.Equal(route.ContactId,delivery.ReceivingContactId);
        Assert.Equal(8,delivery.ActualTargetIndex);
        Assert.Equal(route.SourceTimeMs+2.5,delivery.AppliedAtMs);
        Assert.Equal(delivery.ArrivalAtMs,delivery.AppliedAtMs);
        Assert.Equal(route.DeliveryId,local.MessageId);
        Assert.Equal(route.ContactId,local.ContactId);
        Assert.Equal(delivery.AppliedAtMs,local.ProcessedMs);
        Assert.Equal(0,rig.Circuit.Capture().Spinal.Actual.QueuedEvents);
        Assert.Equal(22,loop.Capture().CompletedIntervals);
    }

    private static StreamWriter? OpenEvidence()
    {
        string? folder=Environment.GetEnvironmentVariable("NRE_PLANTAR_PEER_EVIDENCE");
        if(string.IsNullOrEmpty(folder))return null;
        if(!Path.IsPathFullyQualified(folder))throw new ArgumentException("Absolute evidence folder required.");
        Directory.CreateDirectory(folder);
        return new(new System.IO.Compression.GZipStream(new FileStream(Path.Combine(folder,"peer.jsonl.gz"),
            FileMode.CreateNew),System.IO.Compression.CompressionLevel.Fastest));
    }

    [Fact]
    public void PassiveContactIsTheFirstInputAndTheFinalContactIsNeverExtrapolated()
    {
        var points=new Points(loaded:1);
        using var rig=new Rig(makeFeet:points.Attach);
        var loop=rig.Connect(feet:rig.Feet);loop.InitializePaused();loop.Resume();
        var interval=RunInterval(loop,rig);
        Assert.Equal(rig.Attachment.NeuralEpochMs,interval.Steps[0].StartMs);
        Assert.Equal(rig.Feet!.Passive!.Load.SourceDigest,interval.Held.Load.SourceDigest);
        Assert.True(interval.Steps[0].Input.Eight>0);
        Assert.Single(interval.Admissions.SelectMany(a=>a.Packet.Events));
        Assert.Equal(1,rig.Feet.CompletedIntervals);
        Assert.Equal(2,rig.Body.CompletedPhysicsStep);
    }

    [Theory]
    [InlineData("missing")]
    [InlineData("duplicate")]
    [InlineData("session")]
    [InlineData("step")]
    [InlineData("omitted-foot")]
    [InlineData("state")]
    [InlineData("observation")]
    [InlineData("old-counter")]
    [InlineData("inspection")]
    public void UnmatchedPointCaptureFaultsBeforeSensoryAdvanceAndCannotRepeatTheCommand(string fault)
    {
        var points=new Points(loaded:1,fault:fault);
        using var rig=new Rig(makeFeet:points.Attach);
        var loop=rig.Connect(feet:rig.Feet);loop.InitializePaused();
        rig.Body.CaptureGeometry();loop.Resume();
        var error=Record.Exception(()=>loop.PublishNext());
        Assert.True(error is InvalidDataException or FileNotFoundException or JsonException,error?.ToString());
        Assert.Equal(2,rig.Peer.PhysicalSteps);
        var failed=loop.Capture();Assert.NotNull(failed.Failure);
        Assert.Equal(0,rig.Feet!.CompletedIntervals);
        Assert.All(rig.Sensory.Capture().Sources,s=>Assert.Equal(0,s.CompletedSteps));
        Assert.Equal(0,rig.Circuit.Capture().Spinal.CompletedTicks);
        Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());
        Assert.Equal(failed.RetainedEvidenceJson,loop.Capture().RetainedEvidenceJson);
        Assert.Single(rig.Peer.Commands,c=>c.operation=="step");
        Assert.Equal(new long[]{0,1,2},points.Reads);
    }

    [Fact]
    public void ForeignOrMissingFeetCannotOwnAPairedBodyEvenWithMatchingSessionAndGeometry()
    {
        using var rig=new Rig(makeFeet:new Points().Attach);
        using var other=new Rig(makeFeet:new Points().Attach);
        Assert.Throws<ArgumentException>(()=>rig.Connect());
        Assert.Throws<ArgumentException>(()=>rig.Connect(feet:other.Feet));
        var loop=rig.Connect(feet:rig.Feet);
        Assert.Throws<InvalidOperationException>(()=>rig.Circuit.AdmitPlantar(
            new ObservedAfferentPacket(rig.Feet!.Inputs[0].Source,0,1,[])));
        Assert.Throws<ArgumentException>(()=>rig.Connect(feet:rig.Feet));
        Assert.Equal(1,rig.Peer.PhysicalSteps);
        Assert.False(loop.Capture().Initialized);
    }

    [Fact]
    public void LegacyReplayStillRequiresItsOwnStrictMessageNumber()
    {
        const long step=2;
        string id=Guid.NewGuid().ToString("N"),a=new('A',64),b=new('B',64);
        var p=new PlantarPointEndpoint(id,a,b,7,step,[new("left_foot",[]),new("right_foot",[])]);
        Assert.Throws<InvalidDataException>(()=>AvatarPlantarImpulse.Resolve(p,id,step,a,b,5));
        Assert.Equal(step,AvatarPlantarImpulse.ResolveAcknowledged(p,id,step,a,b,5,7).PhysicsStep);
        Assert.Throws<InvalidDataException>(()=>AvatarPlantarImpulse.ResolveAcknowledged(p,id,step,a,b,5,8));
    }
}

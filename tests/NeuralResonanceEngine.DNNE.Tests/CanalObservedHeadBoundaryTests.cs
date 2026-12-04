using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class CanalObservedHeadBoundaryTests
{
    static string Json(object value)=>JsonSerializer.Serialize(value);
    static void Evidence(string name,object value)
    {
        string? root=Environment.GetEnvironmentVariable("NRE_CANAL_BOUNDARY_EVIDENCE_DIR");if(string.IsNullOrWhiteSpace(root))return;
        if(!Path.IsPathFullyQualified(root))throw new ArgumentException("Absolute evidence directory required.");
        Directory.CreateDirectory(root);using var file=new FileStream(Path.Combine(root,name+".json"),FileMode.CreateNew);
        JsonSerializer.Serialize(file,value);
    }
    static string CanonicalStep(string json)
    {
        var step=JsonSerializer.Deserialize<StructureStepResult>(json)!;
        // Only identifiers allocated independently in separate executions may
        // differ. The original frames remain saved without this normalization.
        foreach(var e in step.OutboundSpikes)e.MessageId=Guid.Empty;
        return Json(step);
    }
    static void Following(CanalNucleusProjectionTests.Fixture f,long physicalStep)
    {
        f.Source.ConsumeHeads(f.Sources.Select((s,i)=>(s,i)).ToDictionary(p=>p.s.Source.CellId,p=>f.Head(p.i,physicalStep)));
        foreach(var source in f.Sources)
        {
            long start=source.Capture().CompletedSteps;
            for(int i=0;i<source.Clock.SourceStepsPerInterval;i++)f.Source.AdvanceNext(source.Source.CellId,start+i);
        }
    }

    [Fact]
    public void ObservedBoundaryKeepsTheOriginalReceiverPrefixAndDefaultHorizon()
    {
        using var original=new CanalNucleusProjectionTests.Fixture();
        using var bounded=new CanalNucleusProjectionTests.Fixture(CanalReceiverTimePolicy.ObservedHeadEndpoint);
        original.Advance();bounded.Advance();var a=original.Source.PublishCompleted();var b=bounded.Source.PublishCompleted();
        using var old=JsonDocument.Parse(a.CanonicalJson);using var current=JsonDocument.Parse(b.CanonicalJson);
        var left=old.RootElement;var right=current.RootElement;
        var oldSteps=left.GetProperty("ReceiverStepJson").EnumerateArray().Select(x=>x.GetString()!).ToArray();
        var newSteps=right.GetProperty("ReceiverStepJson").EnumerateArray().Select(x=>x.GetString()!).ToArray();
        bool equal=oldSteps.Take(newSteps.Length).Select(CanonicalStep).SequenceEqual(newSteps.Select(CanonicalStep));
        Evidence("prefix",new{Original=a,Bounded=b,OriginalPrefixEqual=equal,ExcludedAcrossExecutions=new[]{"OutboundSpikes.MessageId"},
            NumericalTolerance=0,PhysiologicalFiringQualified=false,StandingQualified=false});
        Assert.False(left.TryGetProperty("ReceiverTimePolicy",out _));Assert.Equal(5,left.GetProperty("ReceiverTicks").GetInt64());
        Assert.Equal(1000.4375,left.GetProperty("ReceiverThroughMs").GetDouble());
        Assert.Equal("ObservedHeadEndpoint",right.GetProperty("ReceiverTimePolicy").GetString());
        Assert.Equal(1000.25,right.GetProperty("ObservedHeadThroughMs").GetDouble());
        Assert.Equal(2,right.GetProperty("ReceiverTicks").GetInt64());Assert.Equal(1000.25,right.GetProperty("ReceiverThroughMs").GetDouble());
        Assert.True(equal,"Original neuronal prefix changed; both executions retained.");
    }

    [Fact]
    public void PublicationDoesNotReintegrateOrReinitializeItsPeripheralCells()
    {
        using var f=new CanalNucleusProjectionTests.Fixture(CanalReceiverTimePolicy.ObservedHeadEndpoint);f.Advance();
        string before=Json(f.Sources.Select(s=>s.Capture().Neuronal).ToArray());var frame=f.Source.PublishCompleted();
        Assert.Equal(before,Json(f.Sources.Select(s=>s.Capture().Neuronal).ToArray()));
        Assert.All(f.Source.Capture().Sources,s=>{Assert.Equal(16,s.CompletedSteps);Assert.Equal(0,s.AcknowledgedSteps);});
        f.Source.Acknowledge(frame.Sha256);
        Assert.All(f.Source.Capture().Sources,s=>Assert.Equal(16,s.AcknowledgedSteps));
    }

    [Fact]
    public void LaterHeadIntervalsDeliverOriginalEventsAtTheirOriginalConductionTimes()
    {
        using var f=new CanalNucleusProjectionTests.Fixture(CanalReceiverTimePolicy.ObservedHeadEndpoint,-60);
        var frames=new List<CanalConvergenceFrame>();var events=new Dictionary<Guid,SpikeMessage>();var deliveries=new List<RubralInputDelivery>();
        var route=new ObservedAfferentRoute(StableNeuralIdentity.Create("projection-control-contact"),VestibularProjectionOutboxTests.Instance,17,.25,1,8);
        for(int interval=0;interval<3;interval++)
        {
            if(interval==0)f.Advance();else Following(f,52+interval);
            var frame=f.Source.PublishCompleted();frames.Add(frame);using var doc=JsonDocument.Parse(frame.CanonicalJson);var r=doc.RootElement;
            Assert.Equal(2*(interval+1),r.GetProperty("ReceiverTicks").GetInt64());
            Assert.Equal(1000.25+interval*.125,r.GetProperty("ReceiverThroughMs").GetDouble());
            foreach(var packet in r.GetProperty("Packets").EnumerateArray())
            {
                var source=JsonSerializer.Deserialize<ObservedAfferentSource>(packet.GetProperty("Source").GetRawText())!;
                foreach(var e in packet.GetProperty("Events").EnumerateArray())
                {
                    var observed=JsonSerializer.Deserialize<ObservedAfferentEvent>(e.GetRawText())!;
                    var routed=route.Message(source,observed);events.Add(routed.MessageId,routed);
                }
            }
            foreach(var d in r.GetProperty("ActualDeliveries").EnumerateArray())deliveries.Add(JsonSerializer.Deserialize<RubralInputDelivery>(d.GetRawText())!);
            if(interval==0)Assert.Empty(deliveries);
            f.Source.Acknowledge(frame.Sha256);
        }
        Evidence("delayed-events",new{Frames=frames,Events=events,Deliveries=deliveries,OriginalDelayMs=.25,
            PassiveAnalyticSource=true,PhysiologicalFiringQualified=false,StandingQualified=false});
        Assert.Equal(2,events.Count);Assert.Equal(2,deliveries.Count);
        foreach(var d in deliveries)
        {
            Assert.Equal(events[d.OriginalMessageId].TimestampMs+.25,d.ArrivalAtMs);Assert.Equal(d.ArrivalAtMs,d.AppliedAtMs);
            var original=JsonSerializer.Deserialize<SpikeMessage>(d.OriginalJson)!;
            Assert.Equal(d.OriginalMessageId,original.MessageId);Assert.Equal(Json(events[d.OriginalMessageId]),Json(original));
        }
    }

    [Fact]
    public void PendingOutputHoldsTheObservedHeadAndCannotAdvanceTwice()
    {
        using var f=new CanalNucleusProjectionTests.Fixture(CanalReceiverTimePolicy.ObservedHeadEndpoint);f.Advance();
        var frame=f.Source.PublishCompleted();string before=Json(f.Source.Capture());
        Assert.Same(frame,f.Source.PublishCompleted());
        Assert.Throws<InvalidOperationException>(()=>Following(f,53));Assert.Equal(before,Json(f.Source.Capture()));
        f.Source.Acknowledge(frame.Sha256);f.Source.Acknowledge(frame.Sha256);Following(f,53);
        var next=f.Source.PublishCompleted();Assert.Equal(2,next.Sequence);Assert.Equal(4,f.Source.Capture().ReceiverTicks);
    }

    [Fact]
    public void BoundedOriginalOutputStillNeedsEveryDeclaredRecipient()
    {
        using var f=new CanalNucleusProjectionTests.Fixture(CanalReceiverTimePolicy.ObservedHeadEndpoint);var projection=f.Connect();f.Advance();
        var frame=projection.PublishCompleted();Assert.Equal(1000.25,frame.CompletedThroughMs);Assert.Same(frame,projection.PublishCompleted());
        foreach(var packet in frame.Packets.SkipLast(1))projection.Accept(VestibularProjectionOutboxTests.Receipt(packet));
        Assert.Throws<InvalidOperationException>(()=>projection.ReleaseSource(frame.Sha256));
        Assert.All(f.Source.Capture().Sources,s=>Assert.Equal(0,s.AcknowledgedSteps));
        projection.Accept(VestibularProjectionOutboxTests.Receipt(frame.Packets.Last()));projection.ReleaseSource(frame.Sha256);
        Assert.Equal(2,projection.Capture().Outgoing.ReleasedTick);Assert.All(f.Source.Capture().Sources,s=>Assert.Equal(16,s.AcknowledgedSteps));
    }

    [Fact]
    public void UnknownTimePolicyIsRejectedBeforeCreatingAnotherReceiver()
    {
        using var f=new CanalNucleusProjectionTests.Fixture();string before=Json(f.Source.Capture());
        var fibres=f.Sources.Select(s=>new CanalConvergenceFibre(s,[new(StableNeuralIdentity.Create("invalid-policy-contact"),
            VestibularProjectionOutboxTests.Instance,17,.25,1,8)]));
        Assert.Throws<ArgumentException>(()=>new CanalConvergenceConnection(fibres,"isolated-invalid-policy",Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N")),
            .0625,NeuralSubstrateSupply.ReferenceBath,timePolicy:(CanalReceiverTimePolicy)999));
        Assert.Equal(before,Json(f.Source.Capture()));
    }
}

using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class PlantarIngressTests
{
    private const string Instance = "isolated-plantar-spinal-control";
    private static readonly Guid Session = Guid.Parse("37dce705-3834-42c2-8117-388c59532560");
    private static AvatarMerkelPacketSource Fibre(PlantarSide side, int max = 8) =>
        new(Session,StableNeuralIdentity.Create("test-sole",side),new(side,PlantarRegion.HeelLateral),0,.25,max);
    private static ObservedAfferentRoute Route(int target) =>
        new(ObservedPlantarOrigin.CutaneousProjection,Instance,target,2.5,1,8);
    private static ObservedAfferentPacket Excite(AvatarMerkelPacketSource source)
    {
        var row=source.Advance(0,MerkelStressPa.Uniform(1200));
        Assert.NotNull(row.Spike);
        Assert.Same(row,source.Advance(0,row.Input));
        var packet=source.Seal();
        var observed=Assert.Single(packet.Events);
        Assert.Equal(row.Spike.EventId,observed.MessageId);
        Assert.Equal(row.Spike.TimeMs,observed.CrossingTimeMs);
        Assert.Equal(row.Spike.InitiatingClusterSize,observed.InitiatingClusterSize);
        return packet;
    }

    [Fact]
    public void RealSpikeAndTriggerSurviveWireAndRetry()
    {
        var owner=Fibre(PlantarSide.Left);
        var p=Excite(owner);
        Assert.Same(p,owner.Seal());
        var wire=JsonSerializer.Deserialize<ObservedAfferentPacket>(JsonSerializer.Serialize(p))!;
        Assert.Equal(p.Fingerprint,wire.Fingerprint);
        Assert.Equal(p.Source,wire.Source);
        Assert.Equal(p.Events[0],wire.Events[0]);
        Assert.Equal(1,owner.EventCount);
        Assert.Throws<InvalidOperationException>(()=>owner.Advance(1,default));
        Assert.Throws<ArgumentException>(()=>owner.Acknowledge("different"));
        owner.Acknowledge(wire.Fingerprint);owner.Acknowledge(wire.Fingerprint);
        Assert.Throws<ArgumentException>(()=>owner.Advance(0,MerkelStressPa.Uniform(1200)));
        owner.Advance(1,default);
        Assert.Empty(owner.Seal().Events);
    }

    [Fact]
    public void LimitedOutboxAppliesBackpressureBeforeChangingTheNerve()
    {
        var owner=Fibre(PlantarSide.Right,1);
        Assert.Throws<InvalidOperationException>(()=>owner.Seal());
        var first=owner.Advance(0,default);
        Assert.Same(first,owner.Advance(0,default));
        Assert.Throws<InvalidOperationException>(()=>owner.Advance(1,MerkelStressPa.Uniform(1200)));
        Assert.Equal(1,owner.CompletedSteps);
        Assert.Equal(0,owner.EventCount);
        var p=owner.Seal();Assert.Empty(p.Events);
        owner.Acknowledge(p.Fingerprint);Assert.NotNull(owner.Advance(1,MerkelStressPa.Uniform(1200)).Spike);
    }

    [Theory]
    [InlineData("origin")]
    [InlineData("clock")]
    [InlineData("field")]
    [InlineData("site")]
    [InlineData("fingerprint")]
    [InlineData("cell")]
    public void PlantarSourceCannotChangeAddress(string fault)
    {
        var source=Fibre(PlantarSide.Left).Source;
        var invalid=fault switch
        {
            "origin"=>source with{Plantar=null},
            "field"=>source with{Plantar=new("Right","HeelLateral")},
            "site"=>source with{CableNodeId="vestibular"},
            "cell"=>source with{CellId=Guid.NewGuid()},
            "fingerprint"=>source with{ObservationFingerprint=new string('B',64)},
            _=>source with{StepMs=1.25}
        };
        Assert.Throws<ArgumentException>(invalid.Validate);
    }

    [Fact]
    public void PlantarOutputCannotBecomeAPainOrVestibularMessage()
    {
        var p=Excite(Fibre(PlantarSide.Left));var e=p.Events[0];var route=Route(10);
        var m=route.Message(p.Source,e);
        Assert.Equal(StructureId.SomaticAfferents,m.SourceStructure);
        Assert.Equal(StructureId.SpinalCordMotor,m.TargetStructure);
        Assert.False(WithdrawalReflexTopology.IsEvokedWithdrawalInput(m));
        Assert.False(RightingReflexTopology.IsEvokedRightingInput(m));
        Assert.False(m.IsSyntheticBackground);
        Assert.Equal(e.CrossingTimeMs,m.TimestampMs);
        Assert.Throws<ArgumentException>(()=>new ObservedAfferentPacket(p.Source,0,1,[e with{InitiatingClusterSize=null}]));
        Assert.Throws<ArgumentException>(()=>new ObservedAfferentPacket(p.Source,0,1,[e with{InitiatingClusterSize=7}]));
        Assert.Throws<ArgumentException>(()=>new ObservedAfferentPacket(p.Source,0,1,[e with{CrossingTimeMs=0}]));
        Assert.Throws<ArgumentException>(()=>route.Message(Fibre(PlantarSide.Right).Source,e));
    }

    [Theory]
    [InlineData("projection")]
    [InlineData("delay")]
    [InlineData("recipient")]
    public void RoutesRequireDeclaredAnatomyAndConduction(string fault)
    {
        var route=Route(10);
        var bad=fault switch
        {
            "projection"=>route with{ProjectionId=Guid.NewGuid()},
            "delay"=>route with{RemainingDelayMs=0},
            _=>route with{TargetInstanceKey="isolated-vestibular"}
        };
        Assert.Throws<ArgumentException>(()=>new IsolatedAfferentIngress(Fibre(PlantarSide.Left).Source,[bad]));
    }

    [Fact]
    public void VestibularAddressAndMessageBytesKeepOriginalShape()
    {
        var s=new ObservedAfferentSource(Session,Guid.NewGuid(),"ear","canal","node",new string('A',64),0,.25);
        var e=new ObservedAfferentEvent(s.EventId(1),1,1,.125);
        var route=Route(11) with{ProjectionId=Guid.NewGuid(),TargetInstanceKey="isolated-nucleus"};
        var m=route.Message(s,e);
        Assert.Equal(StructureId.VestibularAfferents,m.SourceStructure);
        Assert.Equal(StructureId.VestibularNuclei,m.TargetStructure);
        Assert.Equal(JsonSerializer.Serialize(new{s.SessionId,s.CellId,s.InstanceKey,s.NeuronId,s.CableNodeId,s.ObservationFingerprint,s.EpochMs,s.StepMs}),JsonSerializer.Serialize(s));
        Assert.Equal(JsonSerializer.Serialize(new{e.MessageId,e.Ordinal,e.CompletedStep,e.CrossingTimeMs}),JsonSerializer.Serialize(e));
        Assert.Throws<ArgumentException>(()=>new ConvergentAfferentIngress([new(s,[route]),new(Fibre(PlantarSide.Right).Source,[Route(11)])]));
        Assert.Throws<ArgumentException>(()=>Route(11).Message(s,e));
    }

    [Fact]
    public void SpinalFieldMapKeepsOppositeFeetSeparate()
    {
        var a=Fibre(PlantarSide.Left).Source;var b=Fibre(PlantarSide.Right).Source;
        Assert.Throws<ArgumentException>(()=>new ConvergentAfferentIngress([new(a,[Route(11)]),new(b,[Route(11)])]));
        var owner=new ConvergentAfferentIngress([new(a,[Route(10)]),new(b,[Route(11)])]);
        Assert.Throws<InvalidOperationException>(()=>owner.Bind(new(StructureId.VestibularNuclei,"LIF","STDP","wrong",new(1,5)),Instance,128));
    }

    [Fact]
    public async Task DelayedArrivalReachesOnlyItsNamedSpinalReceptor()
    {
        string? previous=Environment.GetEnvironmentVariable("SERVICE_INSTANCE");
        string? directory=Environment.GetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR");
        try
        {
            Environment.SetEnvironmentVariable("SERVICE_INSTANCE",Instance);
            Environment.SetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR",Path.Combine(Path.GetTempPath(),"nre-plantar",Guid.NewGuid().ToString("N")));
            var left=Fibre(PlantarSide.Left);var right=Fibre(PlantarSide.Right);
            var owner=new ConvergentAfferentIngress([new(left.Source,[Route(10)]),new(right.Source,[Route(11)])]);
            using var engine=new StructureEngine(new(StructureId.SpinalCordMotor,"Izhikevich","STDP","isolated skin",new(1,4)),null,diagnosticAfferentConvergence:owner);
            var seen=new List<RubralInputDelivery>();engine.RubralInputObserver=seen.Add;
            var learning=new List<ContactLearningObservation>();engine.ContactLearningObserver=learning.Add;
            var p=Excite(left);
            right.Advance(0,default);
            var silence=right.Seal();
            var receipt=await engine.EnqueueConvergentAfferentPacketAsync(p);
            Assert.Same(receipt,await engine.EnqueueConvergentAfferentPacketAsync(p));
            var delivery=Assert.Single(receipt.Deliveries);
            async Task Tick(long t)=>await engine.ProcessTickAsync(new(t,t*.125,.125,new(),new Dictionary<BrainRhythm,double>(),0,
                NeuralSubstrates:NeuralSubstrateSupply.ReferenceBath));
            for(long t=1;t<20;t++)await Tick(t);
            await Assert.ThrowsAsync<InvalidOperationException>(()=>Tick(20));
            var quiet=await engine.EnqueueConvergentAfferentPacketAsync(silence);
            Assert.Empty(quiet.Deliveries);
            await Tick(20);Assert.Empty(seen);
            await Tick(21);
            var actual=Assert.Single(seen);
            Assert.Equal(delivery.ContactId,actual.ReceivingContactId);
            Assert.Equal(delivery.SourceTimeMs+2.5,actual.ArrivalAtMs);
            Assert.Equal(actual.ArrivalAtMs,actual.AppliedAtMs);
            Assert.Equal(10,actual.ActualTargetIndex);
            Assert.Equal(delivery.ContactId,Assert.Single(learning).ContactId);
            var cells=engine.ReadConvergentTargets(21,2.625).Targets;
            Assert.True(cells.Single(c=>c.Index==10).Ampa>0);
            Assert.Equal(0,cells.Single(c=>c.Index==11).Ampa);
            await Assert.ThrowsAsync<InvalidOperationException>(()=>Tick(22));
        }
        finally
        {
            Environment.SetEnvironmentVariable("SERVICE_INSTANCE",previous);
            Environment.SetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR",directory);
        }
    }
}

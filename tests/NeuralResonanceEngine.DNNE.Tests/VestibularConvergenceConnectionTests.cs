using System.Reflection;
using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class VestibularConvergenceConnectionTests
{
    private const string Instance="isolated-mixed-vestibular-control";
    private static readonly Guid Session=Guid.Parse("99908afe-d5db-42a1-91e6-a5d725ce9d6e");
    private static readonly AvatarSkullVector Zero=new(0,0,0);
    private static string Json(object value)=>JsonSerializer.Serialize(value);
    private static string Folder()=>Path.Combine(Path.GetTempPath(),"nre-mixed-vestibular",Guid.NewGuid().ToString("N"));
    private sealed record Fibre(string Name,OwnedVestibularAfferentSource Source,AvatarVestibularAfferentDynamics Cell,AvatarSkullVector Point);
    private sealed record Rig(PhysicalSampleClock Clock,Fibre[] Fibres);
    private static AvatarSkullObservation Head(PhysicalSampleClock clock,string name,AvatarSkullVector point,long step)=>new(step,
        PhysicalSampleProtocol.Identity(clock,step),"head","sensor-"+name,point,Zero,new(1,0,0),new(0,1,0),new(0,0,1),point,Zero,Zero,new(0,-9.80665,0));
    private static Dictionary<Guid,AvatarSkullObservation> Heads(Rig r,long step=52)=>
        r.Fibres.ToDictionary(f=>f.Source.Source.CellId,f=>Head(r.Clock,f.Name,f.Point,step));
    private static Rig Create(bool mixed=true,int packet=32,bool quiet=false)
    {
        var physical=new PhysicalSampleClock(Session,"fixture-body","fixture-source",50,.125,0,1000);
        Fibre Build(string name,int steps,double x,bool otolith)
        {
            var clock=new AvatarCanalAfferentClock(physical,32,steps);var template=AfferentEventObserverTests.Model(clock.SourceStepMs,session:Session);
            Guid id=StableNeuralIdentity.Create("mixed-vestibular-control",name);var point=new AvatarSkullVector(x,0,0);
            // The retained passive analytic fixture supplies original crossings;
            // these are delivery controls, not physiological otolith firing.
            var cell=new AvatarVestibularAfferentDynamics(Session,id,template.Kernel,template.Settings,0,0,
                [new("p",0,0,5,140)],[new("p",new(.2,.3,.4),new(.2,.3,.4,.5))],
                [new("b",-45,new(.2,.3,.4,.5,.6,.7)),new("a",-65,new(.2,.3,.4,.5,.6,.7))],clock.SourceEpochMs);
            var site=new AvatarAfferentObservationSite("isolated-fibre-"+name,"passive-fibre-"+name,"a",quiet?100:-60);
            if(otolith)
            {
                var projection=new AvatarVestibularBundleProjection(id,"diagnostic dimensional control; not anatomy",
                    AvatarVestibularBundleReceptor.Otolith,0,new(2,3,5),7);
                return new(name,new(new AvatarOtolithAfferentInput(clock,projection,cell,site,
                    Head(physical,name,point,50),Head(physical,name,point,51),packet)),cell,point);
            }
            var p=AvatarCoupledCanalParameters.PublishedRightLabyrinth1();
            var field=AvatarCupulaMechanicalBinding.EquivalentCircularField(p,"control-"+name,AvatarCupulaCanal.Horizontal,"declared control geometry",p.SourceSha256,.37,.5);
            var attachment=new AvatarCupulaBundleAttachment(id,field.OrganId,field.Canal,"declared control attachment",0,40e-6,1);
            var mechanics=new AvatarCanalBundleInput(physical,"head","sensor-"+name,point,AvatarCanalPrimeBasis.PublishedPrintedRightLabyrinth1(),p,
                new(default,default),new AvatarCanalStepSchedule("control",32,new[]{4,4,8,16}),field,attachment);
            mechanics.Consume(Head(physical,name,point,50));mechanics.Consume(Head(physical,name,point,51));
            return new(name,new(new AvatarCanalAfferentInput(mechanics,cell,site,clock,packet)),cell,point);
        }
        return new(physical,[Build("a",16,-.03,false),Build("b",32,.03,mixed)]);
    }
    private static ObservedAfferentRoute[] Routes()=>[new(StableNeuralIdentity.Create("mixed-vestibular-projection"),Instance,17,.25,1,8)];
    private static VestibularConvergenceFibre[] Inputs(Rig r)=>r.Fibres.Select(f=>new VestibularConvergenceFibre(f.Source,Routes())).ToArray();
    private static VestibularConvergenceConnection Connect(Rig r,int capacity=4096,CanalReceiverTimePolicy policy=CanalReceiverTimePolicy.KnownAfferentHorizon)=>
        new(Inputs(r),Instance,Folder(),.0625,NeuralSubstrateSupply.ReferenceBath,capacity,policy);
    private static void Advance(VestibularConvergenceConnection c,Fibre f,int start=0,int? count=null)
    {for(int i=start;i<start+(count??f.Source.Clock.SourceStepsPerInterval);i++)c.AdvanceNext(f.Source.Source.CellId,i);}
    private static ModelNeuron[] Cells(StructureEngine engine)=>(ModelNeuron[])typeof(StructureEngine).GetField("_neurons",BindingFlags.Instance|BindingFlags.NonPublic)!.GetValue(engine)!;
    private static string Electrical(StructureEngine engine)=>Json(Cells(engine).Select(n=>new{n.MembranePotentialMillivolts,n.NetSynapticCurrent,Receptors=n.CaptureCorticalReceptors()}));
    private static string Sources(Rig r)=>Json(r.Fibres.Select(f=>f.Cell.Capture()).ToArray());

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void RecordingTargetsPreservesTheOriginalCellAndContactHistory(bool quiet)
    {
        (string Sources,string Cells,string Deliveries,long Ticks) Run(bool watch)
        {
            var r=Create(quiet:quiet);
            using var c=new VestibularConvergenceConnection(Inputs(r),Instance,Folder(),.0625,
                NeuralSubstrateSupply.ReferenceBath,observeTargets:watch);
            Assert.Throws<InvalidOperationException>(()=>c.ReceiverForDiagnostics.ReadConvergentTargets(1,1000));
            c.ConsumeHeads(Heads(r));foreach(var f in r.Fibres)Advance(c,f);
            var frame=c.PublishCompleted();var state=c.Capture();
            var before=Json(state);var engine=c.ReceiverForDiagnostics;
            if(watch)
            {
                var readings=c.ReadPendingTargets(frame);
                Assert.Equal(state.ReceiverTicks,readings.Count);
                for(int i=0;i<readings.Count;i++)
                {
                    var row=readings[i];Assert.Equal(i+1,row.Tick);
                    Assert.Equal(r.Clock.AtStep(51).NeuralMs+(i+1)*.0625,row.TimeMs);
                    var cell=Assert.Single(row.Targets);Assert.Equal(17,cell.Index);
                    Assert.Equal(Cells(engine)[17].Id,cell.NeuronId);
                    Assert.True(double.IsFinite(cell.VoltageMv)&&double.IsFinite(cell.NetSynapticCurrent));
                }
                var last=readings[^1];var actual=Cells(engine)[17].ObserveIntegratedMembrane();
                Assert.Equal(actual.VoltageMv,last.Targets[0].VoltageMv);
                Assert.Equal(actual.NetSynapticCurrent,last.Targets[0].NetSynapticCurrent);
                Assert.Equal(Cells(engine)[17].CaptureCorticalReceptors().Ampa,last.Targets[0].Ampa);
                Assert.Equal(!quiet,last.Targets[0].Ampa>0);
                Assert.Equal(Json(readings),Json(c.ReadPendingTargets(c.PublishCompleted())));
                Assert.Throws<InvalidOperationException>(()=>c.ReadPendingTargets(frame with{}));
                Assert.Throws<InvalidOperationException>(()=>engine.ReadConvergentTargets(last.Tick-1,last.TimeMs));
                Assert.Throws<InvalidOperationException>(()=>engine.ReadConvergentTargets(last.Tick,Math.BitIncrement(last.TimeMs)));
                Assert.Throws<ArgumentException>(()=>c.Acknowledge("wrong"));
                Assert.Equal(Json(readings),Json(c.ReadPendingTargets(frame)));
            }
            else Assert.Throws<InvalidOperationException>(()=>c.ReadPendingTargets(frame));
            Assert.Equal(before,Json(c.Capture()));
            using var parsed=JsonDocument.Parse(frame.CanonicalJson);
            var delivered=parsed.RootElement.GetProperty("ActualDeliveries").GetRawText();
            c.Acknowledge(frame.Sha256);
            Assert.Throws<InvalidOperationException>(()=>c.ReadPendingTargets(frame));
            return(Sources(r),Electrical(engine),delivered,state.ReceiverTicks);
        }
        Assert.Equal(Run(false),Run(true));
    }

    [Fact]
    public void MixedAttachmentPreservesBothSourcesAndRestoresEnvironment()
    {
        var r=Create();string before=Sources(r);string? folder=Environment.GetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR"),instance=Environment.GetEnvironmentVariable("SERVICE_INSTANCE");
        using var c=Connect(r);Assert.Equal(before,Sources(r));Assert.Equal(VestibularConvergenceConnection.MixedVersion,c.Version);
        var s=c.Capture();Assert.Equal(0,s.ReceiverTicks);Assert.IsType<AvatarCanalAfferentState>(s.Sources[0].Actual.Original);
        Assert.IsType<AvatarOtolithAfferentState>(s.Sources[1].Actual.Original);
        Assert.Equal(folder,Environment.GetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR"));Assert.Equal(instance,Environment.GetEnvironmentVariable("SERVICE_INSTANCE"));
    }

    [Fact]
    public void ActualCanalAndOtolithCrossingsReachDistinctContactsOfTheSameNeuron()
    {
        var r=Create();using var c=Connect(r);c.ConsumeHeads(Heads(r));foreach(var f in r.Fibres)Advance(c,f);
        var frame=c.PublishCompleted();using var doc=JsonDocument.Parse(frame.CanonicalJson);var root=doc.RootElement;
        Assert.Equal(c.Version,root.GetProperty("Version").GetString());var deliveries=root.GetProperty("ActualDeliveries").EnumerateArray().ToArray();Assert.Equal(2,deliveries.Length);
        foreach(var packet in root.GetProperty("Packets").EnumerateArray())
        {
            var ev=Assert.Single(packet.GetProperty("Events").EnumerateArray());string source=packet.GetProperty("Source").GetProperty("InstanceKey").GetString()!;
            var delivery=Assert.Single(deliveries,d=>JsonSerializer.Deserialize<SpikeMessage>(d.GetProperty("OriginalJson").GetString()!)!.SourceInstanceKey==source);
            Assert.Equal(ev.GetProperty("CrossingTimeMs").GetDouble()+.25,delivery.GetProperty("AppliedAtMs").GetDouble());
            Assert.Equal(17,delivery.GetProperty("ActualTargetIndex").GetInt32());
        }
        Assert.Equal(2,deliveries.Select(d=>d.GetProperty("ReceivingContactId").GetGuid()).Distinct().Count());
        Assert.True(Cells(c.ReceiverForDiagnostics)[17].CaptureCorticalReceptors().Ampa>0);
        Assert.Equal(0,Cells(c.ReceiverForDiagnostics)[18].CaptureCorticalReceptors().Ampa);
        Assert.All(c.Capture().Sources,s=>{Assert.Equal(0,s.AcknowledgedSteps);Assert.NotNull(s.Actual.PendingPacket);Assert.True(s.Actual.HasPendingInterval);});
        c.Acknowledge(frame.Sha256);Assert.All(c.Capture().Sources,s=>{Assert.Equal(s.CompletedSteps,s.AcknowledgedSteps);Assert.False(s.Actual.HasPendingInterval);});
    }

    [Fact]
    public void QuietMixedSourcesCarryTimeWithoutReleasesAndRespectTheBodyEndpoint()
    {
        var r=Create(quiet:true);using var c=Connect(r,policy:CanalReceiverTimePolicy.ObservedHeadEndpoint);
        c.ConsumeHeads(Heads(r));foreach(var f in r.Fibres)Advance(c,f);var frame=c.PublishCompleted();
        using var doc=JsonDocument.Parse(frame.CanonicalJson);Assert.Empty(doc.RootElement.GetProperty("ActualDeliveries").EnumerateArray());
        Assert.All(doc.RootElement.GetProperty("Packets").EnumerateArray(),p=>Assert.Empty(p.GetProperty("Events").EnumerateArray()));
        Assert.Equal(r.Clock.AtStep(52).NeuralMs,c.Capture().ReceiverThroughMs);c.Acknowledge(frame.Sha256);
    }

    [Fact]
    public void FasterCanalCannotAdvancePastTheUnknownOtolithHorizon()
    {
        var r=Create();using var c=Connect(r);c.ConsumeHeads(Heads(r));Advance(c,r.Fibres[0]);var first=c.PublishCompleted();
        Assert.Equal(3,c.Capture().ReceiverTicks);c.Acknowledge(first.Sha256);Assert.Throws<InvalidOperationException>(()=>c.ConsumeHeads(Heads(r,53)));
        Advance(c,r.Fibres[1]);var second=c.PublishCompleted();Assert.Equal(5,c.Capture().ReceiverTicks);c.Acknowledge(second.Sha256);c.ConsumeHeads(Heads(r,53));
    }

    [Fact]
    public void PendingMixedOutputRetainsExactReceiptsAndRejectsPrematureAcknowledgement()
    {
        var r=Create();using var c=Connect(r);c.ConsumeHeads(Heads(r));foreach(var f in r.Fibres)Advance(c,f);var frame=c.PublishCompleted();
        string before=Json(c.Capture());Assert.Same(frame,c.PublishCompleted());Assert.Throws<ArgumentException>(()=>c.Acknowledge("wrong"));
        Assert.Throws<InvalidOperationException>(()=>c.ConsumeHeads(Heads(r,53)));Assert.Throws<InvalidOperationException>(()=>Advance(c,r.Fibres[0],16,1));
        Assert.Equal(before,Json(c.Capture()));c.Acknowledge(frame.Sha256);c.Acknowledge(frame.Sha256);
    }

    [Fact]
    public void MixedPacketPartitionsPreserveOriginalSourcesReceiversAndDeliveryOrder()
    {
        (string Source,string Receiver,string Delivery,long Ticks) Run(bool partition)
        {
            var r=Create(packet:partition?2:32);using var c=Connect(r);c.ConsumeHeads(Heads(r));var deliveries=new List<string>();
            void Publish(){var f=c.PublishCompleted();using var d=JsonDocument.Parse(f.CanonicalJson);deliveries.AddRange(d.RootElement.GetProperty("ActualDeliveries").EnumerateArray().Select(x=>x.GetRawText()));c.Acknowledge(f.Sha256);}
            if(partition){for(int i=0;i<16;i++){Advance(c,r.Fibres[1],2*i,2);Advance(c,r.Fibres[0],i,1);Publish();}}
            else{foreach(var f in r.Fibres)Advance(c,f);Publish();}
            return(Sources(r),Electrical(c.ReceiverForDiagnostics),Json(deliveries),c.Capture().ReceiverTicks);
        }
        Assert.Equal(Run(false),Run(true));
    }

    [Fact]
    public void ContradictoryMixedHeadBatchIsRejectedBeforeEitherSourceAdvances()
    {
        var r=Create();using var c=Connect(r);var heads=Heads(r);var key=r.Fibres[1].Source.Source.CellId;string before=Json(c.Capture());
        heads[key]=heads[key] with{GravityWorldMetersPerSecondSquared=new(0,-8,0)};
        Assert.Throws<ArgumentException>(()=>c.ConsumeHeads(heads));Assert.Equal(before,Json(c.Capture()));
    }

    [Fact]
    public void PartialMixedHeadFailurePreservesAcceptedCanalMechanics()
    {
        var r=Create();using var c=Connect(r);var heads=Heads(r);var key=r.Fibres[1].Source.Source.CellId;
        heads[key]=heads[key] with{PointWorldMeters=new(3,0,0)};
        Assert.Throws<ArgumentException>(()=>c.ConsumeHeads(heads));var s=c.Capture();Assert.NotNull(s.Failure);
        Assert.True(s.Sources[0].Actual.HasPendingInterval);Assert.False(s.Sources[1].Actual.HasPendingInterval);
        Assert.Throws<InvalidOperationException>(()=>c.PublishCompleted());
    }

    [Fact]
    public void AdmissionOverloadPreservesBothOriginalPacketsAndOneAcceptedPrefix()
    {
        var r=Create();using var c=Connect(r,capacity:1);c.ConsumeHeads(Heads(r));foreach(var f in r.Fibres)Advance(c,f);
        Assert.Throws<StructureIngressOverloadException>(()=>c.PublishCompleted());var s=c.Capture();Assert.NotNull(s.Failure);Assert.Equal(0,s.ReceiverTicks);
        Assert.All(s.Sources,x=>{Assert.NotNull(x.Actual.PendingPacket);Assert.Equal(0,x.AcknowledgedSteps);});
        using var d=JsonDocument.Parse(s.AttemptJson);Assert.Equal(2,d.RootElement.GetProperty("Packets").GetArrayLength());Assert.Single(d.RootElement.GetProperty("Admissions").EnumerateArray());
    }

    [Fact]
    public void ExternalOtolithAdvancementCannotBypassTheMixedConnection()
    {
        var r=Create();using var c=Connect(r);c.ConsumeHeads(Heads(r));r.Fibres[1].Source.AdvanceNext(0);
        Assert.Throws<InvalidOperationException>(()=>c.PublishCompleted());Assert.Equal(0,c.Capture().ReceiverTicks);Assert.Equal(0,r.Fibres[0].Cell.Capture().CompletedSteps);
    }

    [Fact]
    public void ExistingSaveAndDuplicateCellCannotBeAdopted()
    {
        var r=Create();string folder=Folder();Directory.CreateDirectory(folder);File.WriteAllText(Path.Combine(folder,"old.txt"),"preserved");
        Assert.Throws<InvalidOperationException>(()=>new VestibularConvergenceConnection(Inputs(r),Instance,folder,.0625,NeuralSubstrateSupply.ReferenceBath));
        Assert.Equal("preserved",File.ReadAllText(Path.Combine(folder,"old.txt")));
        var first=Inputs(r)[0];Assert.Throws<ArgumentException>(()=>new VestibularConvergenceConnection([first,first],Instance,Folder(),.0625,NeuralSubstrateSupply.ReferenceBath));
    }

    [Theory]
    [InlineData(false,false,false)] [InlineData(false,true,false)] [InlineData(true,false,false)]
    [InlineData(true,true,false)] [InlineData(false,false,true)] [InlineData(true,true,true)]
    public void OriginalCanalOwnerAndFacadeRemainExact(bool observedHead,bool partition,bool quiet)
    {
        var a=Create(mixed:false,packet:partition?2:32,quiet:quiet);var b=Create(mixed:false,packet:partition?2:32,quiet:quiet);
        CanalConvergenceFibre[] CanalInputs(Rig r)=>r.Fibres.Select(f=>new CanalConvergenceFibre(f.Source.Canal,Routes())).ToArray();
        var policy=observedHead?CanalReceiverTimePolicy.ObservedHeadEndpoint:CanalReceiverTimePolicy.KnownAfferentHorizon;
        using var old=new OriginalCanalConvergenceReference(CanalInputs(a),Instance,Folder(),.0625,NeuralSubstrateSupply.ReferenceBath,timePolicy:policy);
        using var current=new CanalConvergenceConnection(CanalInputs(b),Instance,Folder(),.0625,NeuralSubstrateSupply.ReferenceBath,timePolicy:policy);
        Assert.Equal(old.Fingerprint,current.Fingerprint);Assert.Equal(Json(old.Capture()),Json(current.Capture()));
        for(int interval=0;interval<2;interval++)
        {
            Assert.Equal(Json(old.ConsumeHeads(Heads(a,52+interval))),Json(current.ConsumeHeads(Heads(b,52+interval))));
            int rounds=partition?16:1;
            for(int round=0;round<rounds;round++)
            {
                foreach(int i in new[]{1,0})
                {
                    int count=a.Fibres[i].Source.Clock.SourceStepsPerInterval/rounds;
                    int start=interval*a.Fibres[i].Source.Clock.SourceStepsPerInterval+round*count;
                    for(int step=start;step<start+count;step++)Assert.Equal(Json(old.AdvanceNext(a.Fibres[i].Source.Source.CellId,step)),Json(current.AdvanceNext(b.Fibres[i].Source.Source.CellId,step)));
                }
                var f=old.PublishCompleted();var g=current.PublishCompleted();Assert.Equal(f,g);Assert.Equal(Json(old.Capture()),Json(current.Capture()));
                old.Acknowledge(f.Sha256);current.Acknowledge(g.Sha256);Assert.Equal(Json(old.Capture()),Json(current.Capture()));
            }
        }
        Assert.Equal(Sources(a),Sources(b));
        var oldReceiver=(StructureEngine)typeof(OriginalCanalConvergenceReference).GetField("_receiver",BindingFlags.Instance|BindingFlags.NonPublic)!.GetValue(old)!;
        var newReceiver=(StructureEngine)typeof(CanalConvergenceConnection).GetField("_receiver",BindingFlags.Instance|BindingFlags.NonPublic)!.GetValue(current)!;
        Assert.Equal(Electrical(oldReceiver),Electrical(newReceiver));
    }
}

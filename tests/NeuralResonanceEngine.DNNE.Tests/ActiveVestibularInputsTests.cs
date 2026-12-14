using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using static NativeActiveCanalSource;
using Selection=NativeActiveVestibularInputs.Selection;
using Contact=NativeActiveVestibularInputs.Contact;
using Rig=NeuralResonanceEngine.DNNE.Tests.NativeCanalMotorLoopTests.Rig;

namespace NeuralResonanceEngine.DNNE.Tests;

// Prescribed rigid motion and a dimensioned test projection. The cell, cable,
// membrane threshold and chemical state all come from the retained active input.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class ActiveVestibularInputsTests
{
    private static readonly JsonSerializerOptions Web=new(JsonSerializerDefaults.Web);
    private static JsonDocument Load()
    {
        using var stream=typeof(ActiveVestibularInputsTests).Assembly.GetManifestResourceStream("NativeActiveCanalSource.json")!;
        return JsonDocument.Parse(stream);
    }
    private static GravityFibre Mount(string name,string side,AvatarVestibularVector vector)
    {
        var id=StableNeuralIdentity.Create("active-otolith-component",name);
        return new(new(id,"isolated-otolith-"+name,"otolith-"+name),side,
            new(id,"diagnostic unit projection in nm per m/s^2",AvatarVestibularBundleReceptor.Otolith,0,vector,0));
    }
    private static Selection Pair()=>new(NativeActiveVestibularInputs.MixedProtocol,"diagnostic opposed horizontal fibres",
        [new(Mount("a","left",new(1,0,0)),18),new(Mount("b","right",new(-1,0,0)),19)]);
    private static AvatarCanalAfferentClock Clock(Rig r)=>new(r.Clock,262144,256);
    private static NativeActiveVestibularInputs Build(Rig r,JsonElement protocol,Selection? selection)=>
        new(protocol,Clock(r),r.Baseline,r.Head.Last!,r.Sensory.Instance,selection);

    private static AvatarSkullObservation Head(PhysicalSampleClock clock,int step,double roll,double ax,double ay)
    {
        double c=Math.Cos(roll),s=Math.Sin(roll),time=clock.PhysicsStepMs*step/1000;
        double x=ax*time*time/2,y=1+ay*time*time/2;
        return new(step,PhysicalSampleProtocol.Identity(clock,step),"head","right",new(.0625,0,0),new(x,y,0),
            new(c,s,0),new(-s,c,0),new(0,0,1),new(x+.0625*c,y+.0625*s,0),new(ax*time,ay*time,0),
            new(0,0,0),new(0,-9.81,0));
    }
    private static void Save(string name,object data)
    {
        var dir=Environment.GetEnvironmentVariable("NRE_ACTIVE_VESTIBULAR_EVIDENCE");
        if(dir is null)return;
        Assert.True(Path.IsPathFullyQualified(dir));
        using var file=new FileStream(Path.Combine(dir,name+".json"),FileMode.CreateNew);
        JsonSerializer.Serialize(file,data);
    }

    [Theory]
    [InlineData("supported",0,0,0,true,9.81)]
    [InlineData("free",0,0,-9.81,true,0)]
    [InlineData("roll-positive",30,0,0,false,-4.905)]
    [InlineData("roll-negative",-30,0,0,false,4.905)]
    [InlineData("translation",0,2,0,false,-2)]
    public void MechanicalProjectionReachesTheUnchangedLoadedCell(string name,int degrees,double ax,double ay,bool vertical,double expected)
    {
        using var fixture=Load();var protocol=fixture.RootElement.GetProperty("protocol");
        var physical=new PhysicalSampleClock(ArticulatedTendonBridgeTests.Session,"head-control","avatar_unity_body",0,.125,0,1000);
        var clock=new AvatarCanalAfferentClock(physical,262144,256);
        AvatarSkullObservation At(int step)=>Head(physical,step,degrees*Math.PI/180,ax,ay);
        var mount=Mount("transfer","right",vertical?new(0,1,0):new(1,0,0));
        var owner=CreateOtolith(protocol,clock,At(0),At(1),mount);
        var direct=CreateOtolith(protocol,clock,At(0),At(1),mount).Cell;
        var noDisplacement=CreateOtolith(protocol,clock,At(0),At(1),mount).Cell;
        var start=owner.Source.Capture();
        Assert.Equal(0,start.Neuronal.CompletedSteps);
        Assert.Equal(protocol.GetProperty("thresholdMv").GetDouble(),start.Observer.Site.ThresholdMv);
        Assert.Equal(protocol.GetProperty("observationNode").GetString(),start.Observer.Site.CableNodeId);
        double held=start.Head.Bundle.Sample.DisplacementNanometers;
        Assert.InRange(Math.Abs(expected-held),0,1e-12);
        var closing=owner.Source.ConsumeHead(At(2));
        Assert.Equal(start.Head.Bundle.Sample,closing.Bundle.CompletedInterval!.StartSample);
        var intervals=new List<AvatarAfferentVoltageInterval>();
        for(int i=0;i<clock.SourceStepsPerInterval;i++)
        {
            var step=owner.Source.AdvanceNext(i);
            Assert.Equal(held,step.HeldDisplacementNanometers);
            Assert.Equal(held,step.Observation.BundleDisplacementNanometers);
            intervals.Add(step.Observation.Interval);
            direct.AdvanceHeld(1,held);noDisplacement.AdvanceHeld(1,0);
        }
        var final=owner.Cell.Capture();var zero=noDisplacement.Capture();
        Assert.Equal(JsonSerializer.Serialize(direct.Capture()),JsonSerializer.Serialize(final));
        int charge=Array.IndexOf(final.LedgerLabels,"metOutwardChargeFc");Assert.True(charge>=0);
        if(expected!=0)Assert.NotEqual(zero.Ledgers[charge],final.Ledgers[charge]);
        var packet=owner.Source.Seal();owner.Source.AcknowledgePacket(packet.Fingerprint);
        Assert.Equal(256,owner.Source.Capture().AcknowledgedSteps);Assert.Null(owner.Source.Capture().Mechanical.PendingInterval);
        Save(name,new{Motion=name,Head0=At(0),Head1=At(1),Head2=At(2),Projection=mount.Projection,
            Initial=start.Neuronal,HeldNm=held,Final=final,Zero=zero,Site=start.Observer.Site,Intervals=intervals,
            Packet=packet,DirectStateIdentical=true,PhysiologicalCalibrationQualified=false});
    }

    [Fact]
    public void MixedConstructionRetainsBothCanalOwnersAndDistinctLoadedCells()
    {
        using var r=new Rig();using var f=Load();var p=f.RootElement.GetProperty("protocol");
        var old=Build(r,p,null);var active=Build(r,p,Pair());
        Assert.Equal(2,old.Count);Assert.Equal(4,active.Count);
        for(int i=0;i<2;i++)
        {
            Assert.Equal(old.Canals[i].Source.Fingerprint,active.Canals[i].Source.Fingerprint);
            Assert.Equal(old.Fibres[i].Routes.Single(),active.Fibres[i].Routes.Single());
            Assert.Equal(17,active.Fibres[i].Routes.Single().TargetCell);
        }
        Assert.Equal(4,active.Fibres.Select(fibre=>fibre.Source.Source.CellId).Distinct().Count());
        foreach(var ear in active.Otoliths)
        {
            var state=ear.Source.Capture();var canal=active.Canals[0].Source.Capture();
            Assert.Equal(r.Head.Last!.Samples.Single(s=>s.SensorId==ear.Mount.SensorId).Kinematics,state.ActualSkull);
            Assert.NotSame(active.Canals[0].Cell.Kernel,ear.Cell.Kernel);
            Assert.Equal(canal.Neuronal.Values,state.Neuronal.Values);Assert.Equal(canal.Neuronal.Settings,state.Neuronal.Settings);
            Assert.Equal(canal.Observer.Site.ThresholdMv,state.Observer.Site.ThresholdMv);
            Assert.Equal(canal.Observer.Site.CableNodeId,state.Observer.Site.CableNodeId);
        }
        Assert.Equal(1,r.Peer.PhysicalSteps);
    }

    [Fact]
    public void FourActiveFibresDriveTheActualBodyOwnerOnOnePrescribedHeadInterval()
    {
        using var r=new Rig();using var f=Load();var p=f.RootElement.GetProperty("protocol");
        var active=Build(r,p,Pair());
        using var s=new VestibularConvergenceConnection(active.Fibres,r.Sensory.Instance,
            Path.Combine(Path.GetTempPath(),"nre-active-gravity",Guid.NewGuid().ToString("N")),
            .0625,NeuralSubstrateSupply.ReferenceBath,timePolicy:CanalReceiverTimePolicy.ObservedHeadEndpoint);
        var loop=new NativeCanalMotorLoop(r.Body,r.Head,r.Attachment,s,r.Circuit,"L",r.Muscles,2,128);
        loop.InitializePaused();Assert.Throws<InvalidOperationException>(()=>loop.PublishNext());loop.Resume();
        var initial=active.Otoliths.Select(o=>o.Source.Capture().Head.Bundle.Sample.DisplacementNanometers).ToArray();
        Assert.InRange(initial[0],-2.00001,-1.99999);Assert.Equal(-initial[0],initial[1]);
        for(int i=1;i<=2;i++)
        {
            var frame=loop.PublishNext();Assert.Same(frame,loop.PublishNext());Assert.Equal(i==2,frame.IntervalComplete);
            Assert.Equal(2,r.Peer.PhysicalSteps);
            using var doc=JsonDocument.Parse(frame.CanonicalJson);var root=doc.RootElement;
            Assert.Equal(NativeCanalMotorLoop.MixedVersion,root.GetProperty("Version").GetString());
            Assert.Equal(512,root.GetProperty("SensorySteps").GetArrayLength());
            Assert.Equal(2,root.GetProperty("ActualSourceReceipts").GetArrayLength());
            Assert.All(s.Capture().Sources,a=>{
                Assert.Equal(128*i,a.CompletedSteps);Assert.Equal(a.CompletedSteps,a.AcknowledgedSteps);
                Assert.Equal(a.CompletedSteps,a.Actual.Neuronal.CompletedSteps);Assert.Equal(i<2,a.Actual.HasPendingInterval);
            });
            foreach(var o in active.Otoliths)
            {
                var expected=r.Head.Last!.Samples.Single(x=>x.SensorId==o.Mount.SensorId).Kinematics;
                Assert.Equal(expected,o.Source.Capture().ActualSkull);
            }
            loop.Acknowledge(frame.Sha256);
        }
        loop.Pause();Assert.Equal(1,loop.Capture().CompletedIntervals);
        Save("mixed",new{PrescribedPeer=true,OriginalHead=r.Head.Last,
            Sources=active.Fibres.Select(x=>new{x.Source.Source.CellId,x.Routes,State=x.Source.Capture().Neuronal}),
            CompletedIntervals=loop.Capture().CompletedIntervals,NativeUnityExecuted=false});
    }

    [Theory]
    [InlineData("empty")]
    [InlineData("duplicate")]
    [InlineData("canal")]
    [InlineData("mismatch")]
    [InlineData("sensor")]
    [InlineData("target")]
    [InlineData("version")]
    public void InvalidMountCannotAdvanceTheBody(string change)
    {
        using var r=new Rig();using var f=Load();var protocol=f.RootElement.GetProperty("protocol");
        var selection=Pair();var m=selection.Otoliths[0].Mount;
        switch(change)
        {
            case "empty":selection=selection with{Otoliths=[]};break;
            case "duplicate":selection.Otoliths[1]=selection.Otoliths[0];break;
            case "canal":selection.Otoliths[0]=new(m with{Identity=m.Identity with{Instance="isolated-native-canal-afferent"}},18);break;
            case "mismatch":selection.Otoliths[0]=new(m with{Projection=m.Projection with{HairCellId=Guid.NewGuid()}},18);break;
            case "sensor":selection.Otoliths[0]=new(m with{SensorId="centre"},18);break;
            case "target":selection.Otoliths[0]=new(m,256);break;
            case "version":selection=selection with{Version=NativeActiveVestibularInputs.OriginalProtocol};break;
        }
        Assert.Throws<ArgumentException>(()=>Build(r,protocol,selection));Assert.Equal(1,r.Peer.PhysicalSteps);
    }

    [Fact]
    public void AStaleGravitySampleIsRejectedBeforeJoiningTheCircuit()
    {
        using var r=new Rig();using var f=Load();var current=r.Head.Last!;
        var altered=current with{Samples=current.Samples.Select(x=>x.SensorId!="left"?x:
            x with{Observation=x.Observation with{GravityWorldMetersPerSecondSquared=new(0,-1,0)}}).ToArray()};
        Assert.Throws<ArgumentException>(()=>new NativeActiveVestibularInputs(f.RootElement.GetProperty("protocol"),
            Clock(r),r.Baseline,altered,r.Sensory.Instance,Pair()));
        Assert.Equal(1,r.Peer.PhysicalSteps);
    }

    [Theory]
    [InlineData("complete")]
    [InlineData("offset")]
    [InlineData("target")]
    public void NativeSelectionRequiresExplicitCoordinatesAndRecipient(string variant)
    {
        using var fixture=Load();var id=NativeActiveVestibularInputs.OriginalId(fixture.RootElement.GetProperty("protocol"));
        var spec=Pair();var root=JsonSerializer.SerializeToNode(spec,Web)!;
        var first=root["otoliths"]![0]!;
        if(variant=="complete")
        {
            var decoded=NativeActiveVestibularInputs.ReadSelection(root.ToJsonString(),id);
            Assert.Equal(spec.Otoliths,decoded.Otoliths);Assert.Equal(spec.ParameterSource,decoded.ParameterSource);
            return;
        }
        if(variant=="target")Assert.True(first.AsObject().Remove("targetCell"));
        else Assert.True(first["mount"]!["projection"]!.AsObject().Remove("offsetNanometers"));
        Assert.Throws<JsonException>(()=>NativeActiveVestibularInputs.ReadSelection(root.ToJsonString(),id));
    }
}

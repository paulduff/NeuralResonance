using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

// Dimensional gains and membrane fixtures below are diagnostic controls, not
// fitted otolith physiology. No standing or live distributed source is selected.
public sealed class OtolithAfferentInputTests
{
    private static readonly Guid Session = Guid.Parse("113f4096-5399-4c20-9ef4-8a4367c2a8c8");
    private static readonly AvatarSkullVector Zero = new(0,0,0), Z = new(0,0,1);
    private static string Bytes(object value) => JsonSerializer.Serialize(value);
    private static AvatarCanalAfferentClock Clock(double dt=.125, int steps=16, double epoch=1000) =>
        new(new(Session,"fixture-body","fixture-source",50,dt,0,epoch),32,steps);
    private static AvatarSkullObservation Head(AvatarCanalAfferentClock c, long step, double roll=0,
        AvatarSkullVector? velocity=null, AvatarSkullVector? gravity=null) =>
        new(step,PhysicalSampleProtocol.Identity(c.PhysicalClock,step),"head","centre",Zero,Zero,
            new(Math.Cos(roll),Math.Sin(roll),0),new(-Math.Sin(roll),Math.Cos(roll),0),Z,
            Zero,velocity??Zero,Zero,gravity??new(0,-9.80665,0));
    private static AvatarVestibularBundleProjection Projection(Guid cell) => new(cell,
        "arbitrary dimensional control; not physiological calibration",AvatarVestibularBundleReceptor.Otolith,
        0,new(2,3,5),7);
    private static AvatarAfferentObservationSite Site(double threshold=-60) =>
        new("isolated-otolith-control","original-afferent","a",threshold);
    private sealed record Rig(AvatarOtolithAfferentInput Owner, AvatarVestibularAfferentDynamics Model, AvatarCanalAfferentClock Clock);
    private static Rig Create(int packet=16, double dt=.125, int steps=16, bool passive=true,
        double capacitance=.01, double threshold=-60, double roll=0,
        AvatarVestibularVector? coefficients=null, AvatarSkullVector? gravity=null)
    {
        var clock=Clock(dt,steps);var model=CanalAfferentInputTests.Model(clock,passive,capacitance);
        var projection=Projection(model.Capture().CellId);
        if(coefficients is not null) projection=projection with {OtolithNanometersPerMeterPerSecondSquared=coefficients,OffsetNanometers=0};
        return new(new(clock,projection,model,Site(threshold),Head(clock,50,roll,gravity:gravity),
            Head(clock,51,roll,gravity:gravity),packet),model,clock);
    }
    private static void Close(Rig r,long step=52,double roll=0,AvatarSkullVector? gravity=null) =>
        r.Owner.ConsumeHead(Head(r.Clock,step,roll,gravity:gravity));
    private static ObservedAfferentPacket Drain(Rig r,int count,long start=0)
    {
        for(int i=0;i<count;i++)r.Owner.AdvanceNext(start+i);
        var p=r.Owner.Seal();r.Owner.AcknowledgePacket(p.Fingerprint);return p;
    }

    [Fact]
    public void AttachmentRetainsCompleteSensoryStateAndEvaluatesNoNeuron()
    {
        var c=Clock();var model=CanalAfferentInputTests.Model(c);string before=Bytes(model.Capture());
        var owner=new AvatarOtolithAfferentInput(c,Projection(model.Capture().CellId),model,Site(),Head(c,50),Head(c,51),16);
        Assert.Equal(before,Bytes(model.Capture()));var s=owner.Capture();
        Assert.Equal(0,s.CompletedSteps);Assert.Equal(0,s.Observer.EndpointEvaluations);
        Assert.Equal(51,s.ActualSkull.PhysicsStep);Assert.Equal(50,s.ActualSkull.AccelerationFromStep);
        Assert.Null(s.Mechanical.PendingInterval);Assert.Equal(0,s.Mechanical.Mechanics.IntegratedIntervals);
        Assert.Equal(9.80665,s.Mechanical.Mechanics.Otolith.Down);
    }

    [Theory]
    [InlineData(0)] [InlineData(.25)] [InlineData(-.25)]
    public void SignedHeadTiltReachesTheDeclaredDimensionalProjection(double roll)
    {
        var r=Create(roll:roll);var s=r.Owner.Capture();var v=s.ActualSkull.VestibularInput!;
        Assert.InRange(Math.Abs(v.GravitoInertialRightMetersPerSecondSquared+9.80665*Math.Sin(roll)),0,1e-12);
        Assert.InRange(Math.Abs(v.GravitoInertialDownMetersPerSecondSquared-9.80665*Math.Cos(roll)),0,1e-12);
        double expected=7-2*9.80665*Math.Sin(roll)+3*9.80665*Math.Cos(roll);
        Assert.InRange(Math.Abs(s.Head.Bundle.Sample.DisplacementNanometers-expected),0,1e-12);
        Close(r,roll:roll);Assert.Equal(s.Head.Bundle.Sample.DisplacementNanometers,r.Owner.AdvanceNext(0).Observation.BundleDisplacementNanometers);
    }

    [Fact]
    public void TranslationUsesBothOriginalVelocityMeasurementsAndWorldGravity()
    {
        var c=Clock();var model=CanalAfferentInputTests.Model(c);double seconds=c.PhysicalClock.PhysicsStepMs/1000;
        var first=Head(c,50);var second=Head(c,51,velocity:new(2*seconds,0,0));
        var owner=new AvatarOtolithAfferentInput(c,Projection(model.Capture().CellId),model,Site(),first,second,16);
        var s=owner.Capture();Assert.Equal(2,s.ActualSkull.AverageAccelerationWorldMetersPerSecondSquared!.X);
        Assert.Equal(-2,s.ActualSkull.VestibularInput!.GravitoInertialRightMetersPerSecondSquared);
        Assert.Equal(PhysicalSampleProtocol.Digest(JsonSerializer.Serialize(first)),s.ActualSkull.PreviousObservationSha256);
        Assert.Equal(JsonSerializer.Serialize(second),s.ActualSkull.RawObservationJson);
    }

    [Theory]
    [InlineData("cell")] [InlineData("epoch")] [InlineData("step")] [InlineData("head")]
    public void InvalidAttachmentCannotChangeTheSuppliedNeuron(string kind)
    {
        var c=Clock();var model=CanalAfferentInputTests.Model(c,epoch:kind=="epoch"?1234:null,step:kind=="step"?.001:null);
        var p=Projection(kind=="cell"?Guid.NewGuid():model.Capture().CellId);string before=Bytes(model.Capture());
        Assert.Throws<ArgumentException>(()=>new AvatarOtolithAfferentInput(c,p,model,Site(),Head(c,50),Head(c,kind=="head"?52:51),16));
        Assert.Equal(before,Bytes(model.Capture()));
    }

    [Fact]
    public void CanalProjectionCannotBeSelectedAsAnOtolith()
    {
        var c=Clock();var m=CanalAfferentInputTests.Model(c);var p=Projection(m.Capture().CellId) with
            {Receptor=AvatarVestibularBundleReceptor.LeftHorizontal,OtolithNanometersPerMeterPerSecondSquared=new(0,0,0),CanalNanometersPerRadianPerSecond=1};
        Assert.Throws<ArgumentException>(()=>new AvatarOtolithAfferentInput(c,p,m,Site(),Head(c,50),Head(c,51),16));
    }

    [Fact]
    public void NoCompletedIntervalCannotBecomeFutureInput()
    {
        var r=Create();string before=Bytes(r.Owner.Capture());
        Assert.Throws<InvalidOperationException>(()=>r.Owner.AdvanceNext(0));
        Assert.Throws<InvalidOperationException>(()=>r.Owner.Seal());Assert.Equal(before,Bytes(r.Owner.Capture()));
    }

    [Fact]
    public void HeldInputRetainsCausalDelayAcrossChangingHeadEndpoints()
    {
        var r=Create();double first=r.Owner.Capture().Head.Bundle.Sample.DisplacementNanometers;
        Close(r,roll:.5);Assert.Equal(first,r.Owner.Capture().Head.Bundle.Sample.DisplacementNanometers);
        for(int i=0;i<16;i++)Assert.Equal(first,r.Owner.AdvanceNext(i).HeldDisplacementNanometers);
        var p=r.Owner.Seal();r.Owner.AcknowledgePacket(p.Fingerprint);
        Close(r,53,roll:.5);Assert.NotEqual(first,r.Owner.Capture().Head.Bundle.Sample.DisplacementNanometers);
        // The newly computed endpoint is for the next interval, not this one.
        Assert.Equal(first,r.Owner.AdvanceNext(16).HeldDisplacementNanometers);
    }

    [Fact]
    public void SmallQuietPacketsHoldBackHeadTimeUntilEveryStepIsAcknowledged()
    {
        var r=Create(packet:1,threshold:100);Close(r);var receipt=r.Owner.AdvanceNext(0);
        Assert.Same(receipt,r.Owner.AdvanceNext(0));var p=r.Owner.Seal();Assert.Empty(p.Events);
        Assert.Same(p,r.Owner.Seal());string before=Bytes(r.Owner.Capture());
        Assert.Throws<InvalidOperationException>(()=>r.Owner.AdvanceNext(1));
        Assert.Throws<InvalidOperationException>(()=>Close(r,53));
        Assert.Throws<ArgumentException>(()=>r.Owner.AcknowledgePacket(new string('A',64)));
        Assert.Equal(before,Bytes(r.Owner.Capture()));r.Owner.AcknowledgePacket(p.Fingerprint);r.Owner.AcknowledgePacket(p.Fingerprint);
        Assert.Throws<InvalidOperationException>(()=>Close(r,53));
        for(int i=1;i<16;i++)Drain(r,1,i);
        Assert.Null(r.Owner.Capture().Mechanical.PendingInterval);Close(r,53);
    }

    [Fact]
    public void PacketSizesPreserveOriginalCrossingEventsAndContinuousState()
    {
        var a=Create(packet:1);var b=Create(packet:16);var ea=new List<ObservedAfferentEvent>();var eb=new List<ObservedAfferentEvent>();
        for(int interval=0;interval<2;interval++)
        {
            Close(a,52+interval);Close(b,52+interval);
            for(int i=0;i<16;i++)
            {
                long step=interval*16+i;a.Owner.AdvanceNext(step);b.Owner.AdvanceNext(step);
                var p=a.Owner.Seal();ea.AddRange(p.Events);a.Owner.AcknowledgePacket(p.Fingerprint);
                Assert.Equal(Bytes(a.Model.Capture()),Bytes(b.Model.Capture()));
            }
            var q=b.Owner.Seal();eb.AddRange(q.Events);b.Owner.AcknowledgePacket(q.Fingerprint);
        }
        Assert.Single(ea);Assert.Equal(ea,eb);Assert.Equal(32,a.Owner.Capture().AcknowledgedSteps);
        Assert.Equal(a.Owner.Source.EventId(ea[0].Ordinal),ea[0].MessageId);
    }

    [Fact]
    public void ReplayedOrInvalidHeadCannotAlterTheAcceptedPrefix()
    {
        var r=Create();string before=Bytes(r.Owner.Capture());Assert.Throws<ArgumentException>(()=>Close(r,53));
        Assert.Equal(before,Bytes(r.Owner.Capture()));var h=Head(r.Clock,52);var receipt=r.Owner.ConsumeHead(h);
        before=Bytes(r.Owner.Capture());Assert.Same(receipt,r.Owner.ConsumeHead(h));
        Assert.Throws<ArgumentException>(()=>r.Owner.ConsumeHead(h with {GravityWorldMetersPerSecondSquared=new(1,-9.80665,0)}));
        Assert.Equal(before,Bytes(r.Owner.Capture()));Assert.Null(r.Owner.Capture().Failure);
    }

    [Fact]
    public void ExternalNeuronalAdvancementCannotBypassTheOwner()
    {
        var r=Create();r.Model.AdvanceHeld(1,0);string before=Bytes(r.Model.Capture());
        Assert.Throws<InvalidOperationException>(()=>Close(r));Assert.Throws<InvalidOperationException>(()=>r.Owner.AdvanceNext(0));
        Assert.Equal(before,Bytes(r.Model.Capture()));
    }

    [Fact]
    public void AnotherThreadCannotTakeThePhysicalOrSensoryClock()
    {
        var r=Create();string before=Bytes(r.Owner.Capture());Exception? error=null;
        var t=new Thread(()=>{try{Close(r);}catch(Exception e){error=e;}});t.Start();t.Join();
        Assert.IsType<InvalidOperationException>(error);Assert.Equal(before,Bytes(r.Owner.Capture()));
    }

    [Fact]
    public void AmbiguousCrossingRetainsTheAcceptedNeuronalAndMechanicalPrefix()
    {
        var r=Create(dt:.1,steps:2,capacitance:.0001);Close(r);
        Assert.Throws<InvalidOperationException>(()=>r.Owner.AdvanceNext(0));var s=r.Owner.Capture();
        Assert.NotNull(s.Failure);Assert.NotNull(s.Observer.Failure);Assert.Equal(1,s.Neuronal.CompletedSteps);Assert.Equal(0,s.CompletedSteps);
        Assert.NotNull(s.Mechanical.PendingInterval);Assert.Equal(52,s.ActualSkull.PhysicsStep);
        Assert.Throws<InvalidOperationException>(()=>r.Owner.AdvanceNext(0));Assert.Throws<InvalidOperationException>(()=>r.Owner.Seal());
    }

    [Fact]
    public void ProjectionOverflowRetainsTheActualAcceptedHeadInsteadOfHidingIt()
    {
        var r=Create(threshold:100,coefficients:new(double.MaxValue,0,0),gravity:Zero);
        Close(r,gravity:new(double.MaxValue,0,0));Drain(r,16);
        string before=Bytes(r.Model.Capture());Assert.Throws<ArithmeticException>(()=>Close(r,53,gravity:new(double.MaxValue,0,0)));
        var s=r.Owner.Capture();Assert.NotNull(s.Failure);Assert.NotNull(s.Mechanical.Failure);
        Assert.Equal(53,s.ActualSkull.PhysicsStep);Assert.Equal(52,s.Head.Skull.PhysicsStep);
        Assert.Equal(before,Bytes(r.Model.Capture()));Assert.Throws<InvalidOperationException>(()=>r.Owner.AdvanceNext(16));
    }

    [Fact]
    public void ActiveHairCleftCalyxAndCableReceiveTheSamePhysicalDisplacement()
    {
        var r=Create(packet:8,dt:.000008,steps:8,passive:false,threshold:0);Close(r);
        var original=CanalAfferentInputTests.Model(r.Clock,passive:false);var zero=CanalAfferentInputTests.Model(r.Clock,passive:false);
        double displacement=r.Owner.Capture().Mechanical.PendingInterval!.HeldDisplacementNanometers;
        for(int i=0;i<8;i++)
        {
            original.AdvanceHeld(1,displacement);zero.AdvanceHeld(1,0);r.Owner.AdvanceNext(i);
            Assert.Equal(Bytes(original.Capture()),Bytes(r.Model.Capture()));
        }
        var actual=r.Model.Capture();int met=Array.IndexOf(actual.LedgerLabels,"metOutwardChargeFc");Assert.True(met>=0);
        Assert.NotEqual(zero.Capture().Ledgers[met],actual.Ledgers[met]);
        Assert.InRange(actual.MaximumInterfaceChargeResidualFc,0,1e-10);
        var packet=r.Owner.Seal();r.Owner.AcknowledgePacket(packet.Fingerprint);
        Assert.Null(r.Owner.Capture().Mechanical.PendingInterval);
    }
}

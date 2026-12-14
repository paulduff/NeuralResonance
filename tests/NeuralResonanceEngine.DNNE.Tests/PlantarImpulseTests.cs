using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class PlantarImpulseTests
{
    private const string Session="166109fd2a104d61b89c1c71fc107f61";
    private static readonly string State=new('A',64), Observation=new('B',64);
    private static PlantarPoint Point(double ns, double x=0, double z=0) =>
        new(default,new(0,1,0),new(0,ns,0),new(x,0,z),0,true,"floor");
    private static PlantarPair Pair(double ns, params PlantarPoint[] points) => new(false,new(0,ns,0),points);
    private static PlantarPointEndpoint Frame(params PlantarPair[] pairs) =>
        new(Session,State,Observation,3,2,[new("left_foot",pairs),new("right_foot",pairs)]);
    private static PlantarPointReading Read(PlantarPointEndpoint endpoint,double ms=5,long step=2) =>
        AvatarPlantarImpulse.Resolve(endpoint,Session,step,State,Observation,ms);
    private static PlantarFootLoad Left(params PlantarPair[] pairs) => Read(Frame(pairs)).Feet[0];

    [Fact]
    public void UnevenPointsKeepTheirOwnImpulseAndCentre()
    {
        var load=Left(Pair(4,Point(3,.02,-.1),Point(1,-.02,.1)));
        Assert.True(load.Consistent);
        Assert.Equal(new double[]{3,0,0,1},load.RegionNs);
        Assert.Equal(800,load.NormalNewtons);
        Assert.Equal(.01,load.CentreX!.Value,12);
        Assert.Equal(-.05,load.CentreZ!.Value,12);
    }

    [Fact]
    public void SidesMirrorAndMidlineIsMedial()
    {
        var feet=Read(Frame(Pair(3,Point(2,.02,-.02),Point(1)))).Feet;
        Assert.Equal(new double[]{2,0,1,0},feet[0].RegionNs);
        Assert.Equal(new double[]{0,2,1,0},feet[1].RegionNs);
    }

    [Fact]
    public void EmptyStepHasNoCentre()
    {
        var left=Left();
        Assert.True(left.Consistent);
        Assert.Null(left.CentreX);Assert.Null(left.CentreZ);
        Assert.Equal(0,left.NormalNewtons);
    }

    [Fact]
    public void CollisionMayReverseAsOneUnit()
    {
        var load=Left(Pair(3,Point(-2),Point(-1)));
        Assert.True(load.Consistent);
        Assert.Equal(-1,Assert.Single(load.Audits).Orientation);
        Assert.Equal(3,load.SupportNs);
    }

    [Fact]
    public void OpposedSignsDoNotBecomeTwoPositiveLoads()
    {
        var load=Left(Pair(1,Point(2),Point(-1)));
        Assert.False(load.Consistent);
        Assert.Equal(1,load.SupportNs);
    }

    [Fact]
    public void WallContributionIsRetainedOutsideTheSole()
    {
        var wall=Point(0) with {Impulse=new(3,0,0),Normal=new(1,0,0),Other="wall"};
        var load=Left(new PlantarPair(true,new(3,2,0),[wall,Point(2)]));
        Assert.True(load.Consistent);
        Assert.Equal(3,load.ExcludedNs);
        Assert.Equal(2,load.SupportNs);
    }

    [Fact]
    public void TangentialImpulseIsSeparate()
    {
        var p=Point(2) with {Impulse=new(1,2,0)};
        var load=Left(new PlantarPair(true,p.Impulse,[p]));
        Assert.True(load.Consistent);
        Assert.Equal(1,Assert.Single(load.Audits).TangentialNs);
        Assert.Equal(2,load.SupportNs);
    }

    [Fact]
    public void MissingPointImpulseDoesNotFallBackToEqualShares()
    {
        var load=Left(Pair(2,Point(0),Point(0)));
        Assert.False(load.Consistent);Assert.Equal(0,load.SupportNs);
    }

    [Fact]
    public void PairMismatchCannotCancelAcrossCollisions()
    {
        var load=Left(Pair(1,Point(2)),Pair(2,Point(1)));
        Assert.False(load.Consistent);
        Assert.All(load.Audits,a=>Assert.False(a.Consistent));
    }

    [Fact]
    public void HalvingTheIntervalPreservesImpulseAndDoublesMeanForce()
    {
        var sample=Frame(Pair(2,Point(2)));
        var a=Read(sample).Feet[0];var b=Read(sample,2.5).Feet[0];
        Assert.Equal(a.SupportNs,b.SupportNs);Assert.Equal(a.NormalNewtons*2,b.NormalNewtons);
    }

    [Fact]
    public void RejectForeignOrIncompletePairs()
    {
        Assert.Throws<InvalidDataException>(()=>Left(Pair(1,Point(1) with {OwnCollider=false})));
        Assert.Throws<InvalidDataException>(()=>Left(Pair(1)));
    }

    [Fact]
    public void RejectMalformedVectors()
    {
        Assert.Throws<InvalidDataException>(()=>Left(Pair(1,Point(double.NaN))));
        Assert.Throws<InvalidDataException>(()=>Left(Pair(1,Point(1) with {Normal=default})));
        Assert.Throws<InvalidDataException>(()=>Left(Pair(1,Point(1,double.PositiveInfinity))));
    }

    [Fact]
    public void RejectStaleOrUnboundRecords()
    {
        Assert.Throws<InvalidDataException>(()=>Read(Frame() with {Sequence=4}));
        Assert.Throws<InvalidDataException>(()=>Read(Frame() with {SessionId=Guid.NewGuid().ToString("N")}));
        Assert.Throws<InvalidDataException>(()=>Read(Frame() with {StateHash=Observation}));
        Assert.Throws<InvalidDataException>(()=>Read(Frame() with {ObservationsHash=State}));
        Assert.Throws<InvalidDataException>(()=>Read(Frame() with {PhysicsStep=1}));
    }

    [Fact]
    public void RejectDuplicateFoot()
    {
        var f=Frame();
        Assert.Throws<InvalidDataException>(()=>Read(f with {Feet=[f.Feet[0],f.Feet[0]]}));
    }

    [Fact]
    public void RejectInvalidInterval()
    {
        Assert.Throws<InvalidDataException>(()=>Read(Frame(),0));
        Assert.Throws<InvalidDataException>(()=>Read(Frame(),double.NaN));
    }

    [Fact]
    public void PausedHelloCannotHaveStepLoads()
    {
        var fresh=Frame() with {Sequence=0,PhysicsStep=0};
        Assert.True(Read(fresh,step:0).Feet.All(f=>f.Consistent));
        Assert.Throws<InvalidDataException>(()=>Read(Frame(Pair(1,Point(1))) with {Sequence=0,PhysicsStep=0},step:0));
    }
}

using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class PlantarStressTests
{
    private static readonly PhysicalSampleClock Clock=new(Guid.Parse("ac0c370f-da6a-4589-9a64-f4c25637a4b6"),
        "native-foot-load","avatar_unity_body",0,5,0,1000);
    private static readonly PlantarStressGeometry Shape=new(.002,.015);
    private static readonly string A=new('A',64),B=new('B',64);
    private static PlantarPair Hit(double ns=1,double x=.055,double z=-.125)
    {
        PlantarVector j=new(0,ns,0);
        return new(true,j,[new(default,new(0,1,0),j,new(x,-.04,z),0,true,"Physical floor")]);
    }
    private static PlantarPointEndpoint Frame(long step,PlantarPair[]? left=null,PlantarPair[]? right=null)=>
        new(Clock.SessionId.ToString("N"),A,B,step==0 ? 0 : 2*step-1,step,
            [new("left_foot",left??[]),new("right_foot",right??[])]);
    private static AvatarPlantarStressInput Ready(double dt=5)
    {
        var input=new AvatarPlantarStressInput(Clock with { PhysicsStepMs=dt },Shape);
        var r=input.Publish(Frame(0),0,A,B);
        Assert.All(r.Fields,q=>Assert.Equal(default(MerkelStressPa),q.Pascals));
        return input;
    }
    private static MerkelStressPa Read(params PlantarPair[] points)=>
        Ready().Publish(Frame(1,points),1,A,B).Fields[0].Pascals;

    [Fact]
    public void OnAxisStressAndRadialFalloffFollowThePointSolution()
    {
        double axis=3*4/(2*Math.PI*.002*.002);
        Assert.Equal(axis,Shape.CompressionPa(4,0,0),7);
        Assert.Equal(axis/Math.Pow(2,2.5),Shape.CompressionPa(4,-.002,0),7);
        Assert.Equal(axis/4,(Shape with { DepthM=.004 }).CompressionPa(4,0,0),7);
        Assert.Equal(0,Shape.CompressionPa(0,.001,.002));
    }

    [Fact]
    public void ResolvesAnActualPointAtEachDeclaredTrigger()
    {
        for(int i=0;i<4;i++)
        {
            var q=Shape.Site(new(PlantarSide.Left,PlantarRegion.HeelMedial),i);
            var stress=Read(Hit(.005,q.X,q.Z));
            Assert.Equal(Shape.CompressionPa(1,0,0),stress.At(i));
            Assert.All(Enumerable.Range(0,4).Where(j=>j!=i),j=>Assert.True(stress.At(j)<stress.At(i)));
        }
    }

    [Fact]
    public void MirrorsAllFourRegionsAndDoesNotInjectAcrossTheMidline()
    {
        var a=Ready().Publish(Frame(1,[Hit()],[Hit(1,-.055)]),1,A,B);
        Assert.Equal(8,a.Fields.Select(x=>x.Field).Distinct().Count());
        for(int k=0;k<4;k++)Assert.Equal(a.Fields[k].Pascals,a.Fields[4+k].Pascals);
        Assert.True(a.Fields[0].Pascals.Eight>a.Fields[1].Pascals.Eight);
        Assert.True(a.Fields[1].Pascals.Eight>a.Fields[2].Pascals.Eight);
        Assert.All(Ready().Publish(Frame(1,[Hit()]),1,A,B).Fields.Skip(4),q=>Assert.Equal(default(MerkelStressPa),q.Pascals));
    }

    [Fact]
    public void SuperposesAllLoadsOnThisFootIncludingDistantRegions()
    {
        var a=Hit();var b=Hit(.7,-.05,.12);
        Assert.Equal(Read(a).Eight+Read(b).Eight,Read(a,b).Eight);
        Assert.True(Read(b).Eight>0);
        Assert.Equal(Read(a).Eight,Read(Hit(-1)).Eight);
    }

    [Fact]
    public void OneImpulseOverHalfTheTimeDoublesStress()
    {
        var f=Frame(1,[Hit()]);
        var x=Ready(5).Publish(f,1,A,B);
        var y=Ready(2.5).Publish(f,1,A,B);
        Assert.Equal(2*x.Fields[0].Pascals.Eight,y.Fields[0].Pascals.Eight);
        Assert.NotEqual(x.SourceDigest,y.SourceDigest);
    }

    [Fact]
    public void NoBackdatingOrInventedMissingSupport()
    {
        var m=Ready();
        Assert.Throws<InvalidDataException>(()=>m.Publish(Frame(2),2,A,B));
        var r=m.Publish(Frame(1,[Hit()]),1,A,B);
        Assert.Equal(1005,r.AvailableAtMs);
        Assert.Equal(1010,r.UntilMs);
        Assert.Same(r,m.Publish(Frame(1,[Hit()]),1,A,B));
        Assert.Throws<InvalidDataException>(()=>m.Publish(Frame(1,[Hit(.5)]),1,A,B));
        var next=m.Publish(Frame(2),2,A,B);
        Assert.Equal(r.UntilMs,next.AvailableAtMs);
        Assert.All(next.Fields,q=>Assert.Equal(default(MerkelStressPa),q.Pascals));
        Assert.Throws<InvalidDataException>(()=>m.Publish(Frame(1),1,A,B));
    }

    [Theory]
    [InlineData(.0,.01)]
    [InlineData(.002,.055)]
    [InlineData(double.NaN,.015)]
    [InlineData(.002,.001)]
    [InlineData(.002,double.PositiveInfinity)]
    public void RejectsInvalidPlacement(double depth,double inset)=>
        Assert.Throws<ArgumentException>(()=>new AvatarPlantarStressInput(Clock,new(depth,inset)));

    [Theory]
    [InlineData("wall")]
    [InlineData("normal")]
    [InlineData("otherFoot")]
    [InlineData("pairMismatch")]
    [InlineData("otherSession")]
    public void InvalidSampleOnEitherSideLeavesTheClockUnchanged(string fault)
    {
        var m=Ready();
        var pair=Hit();
        var point=pair.Points[0];
        if(fault=="wall")pair.Points[0]=point with { Other="Wall" };
        if(fault=="normal")pair.Points[0]=point with { Normal=new(1,0,0) };
        if(fault=="pairMismatch")pair=pair with { Impulse=default };
        var sample=Frame(1,[Hit()],[pair]);
        if(fault=="otherFoot")sample.Feet[1]=sample.Feet[0];
        if(fault=="otherSession")sample=sample with { SessionId=Guid.Empty.ToString("N") };
        Assert.Throws<InvalidDataException>(()=>m.Publish(sample,1,A,B));
        Assert.Equal(1,m.Publish(Frame(1),1,A,B).Step);
    }
}

using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class MerkelFibreTests
{
    private static readonly Guid Session = Guid.Parse("545625B4-F210-47A1-859B-11615E21E26C");
    private static readonly Guid Cell = Guid.Parse("482EA56E-C273-4C59-9471-0E2691210FAC");
    private static readonly PlantarField Left = new(PlantarSide.Left, PlantarRegion.HeelMedial);
    private static AvatarMerkelFibre Fibre(double dt = 1) => new(Session, Cell, Left, 1000, dt);

    [Theory]
    [InlineData(0)]
    [InlineData(-1)]
    [InlineData(1.01)]
    [InlineData(double.NaN)]
    [InlineData(double.PositiveInfinity)]
    public void OnlyRepresentableIntervalsWithinRefractoryAreValid(double dt)
        => Assert.Throws<ArgumentException>(() => Fibre(dt));

    [Fact]
    public void InvalidEpochAndUnknownIdentityAreRejected()
    {
        Assert.Throws<ArgumentException>(() => new AvatarMerkelFibre(Guid.Empty, Cell, Left, 0, 1));
        Assert.Throws<ArgumentException>(() => new AvatarMerkelFibre(Session, Guid.Empty, Left, 0, 1));
        Assert.Throws<ArgumentException>(() => new AvatarMerkelFibre(Session, Cell, Left, 1e24, 1));
        Assert.Throws<ArgumentException>(() => new AvatarMerkelFibre(Session, Cell, Left with { Region = (PlantarRegion)99 }, 0, 1));
    }

    [Theory]
    [InlineData(-1)]
    [InlineData(double.PositiveInfinity)]
    [InlineData(double.NaN)]
    public void InvalidLastSiteCannotAdvanceOtherSites(double bad)
    {
        var f=Fibre();
        Assert.Throws<ArgumentException>(()=>f.Advance(0,new(500,0,0,bad)));
        Assert.Equal(0,f.CompletedSteps);
        Assert.Equal(0,f.EventCount);
        Assert.All(f.Advance(0,default).Heminodes,h=>Assert.Equal(default,h));
    }

    [Fact]
    public void PressureJumpProducesSignedHistoriesAndRectifiedTotal()
    {
        var f=Fibre();
        var r=f.Advance(0,MerkelStressPa.Uniform(5));
        Assert.Null(r.Spike);
        double a=5*Math.Exp(-1d/8), b=5*Math.Exp(-1d/200), c=5*Math.Exp(-1d/1744.6);
        var h=r.Heminodes[0];
        Assert.Equal(a,h.FastPa,12);
        Assert.Equal(b,h.SlowPa,12);
        Assert.Equal(c,h.UltraSlowPa,12);
        Assert.Equal(.74*a+.24*(.87*b+.13*5)+.07*c,h.CurrentPicoampsPerComplex,12);
        Assert.Equal(8*r.Heminodes[3].VoltageMv,h.VoltageMv,12);
        var release=f.Advance(1,default).Heminodes[0];
        Assert.True(release.FastPa<0 && release.SlowPa<0 && release.UltraSlowPa<0);
        Assert.Equal(0,release.CurrentPicoampsPerComplex);
        Assert.Equal(h.VoltageMv*Math.Exp(-1d/150),release.VoltageMv,12);
        Assert.True(f.Advance(2,MerkelStressPa.Uniform(5)).Heminodes[0].FastPa<a);
    }

    [Theory]
    [InlineData(8)]
    [InlineData(5)]
    [InlineData(3)]
    [InlineData(1)]
    public void EachClusterCanInitiateOneSharedSpike(int n)
    {
        var f=Fibre();
        var stress=new MerkelStressPa(n==8?1200:1,n==5?1200:1,n==3?1200:1,n==1?1200:1);
        var first=f.Advance(0,stress);
        var spike=Assert.IsType<MerkelFibreSpike>(first.Spike);
        Assert.Equal(n,spike.InitiatingClusterSize);
        Assert.InRange(spike.TimeMs,1000.0001,1000.9999);
        Assert.Equal(1,spike.Ordinal);
        Assert.All(first.Heminodes,h=>Assert.Equal(0,h.VoltageMv));
        Assert.Equal(spike.TimeMs-1000,first.RefractoryRemainingMs,10);
        Assert.Same(first,f.Advance(0,stress));
        Assert.Throws<ArgumentException>(()=>f.Advance(0,default));
        Assert.Throws<ArgumentException>(()=>f.Advance(2,stress));
        Assert.Equal(1,f.EventCount);
        Assert.Null(f.Advance(1,default).Spike);
        Assert.Throws<ArgumentException>(()=>f.Advance(0,stress));
    }

    [Fact]
    public void SimultaneousInitiationProducesOneEventAcrossAllSites()
    {
        var f=Fibre();
        var r=f.Advance(0,new(250,400,0,2000));
        Assert.NotNull(r.Spike);
        Assert.Equal(1,f.EventCount);
        Assert.All(r.Heminodes,h=>Assert.Equal(0,h.VoltageMv));
    }

    [Fact]
    public void IdentifiedFieldSurvivesMidlineAndCrossedFeet()
    {
        AvatarFootObservation Foot(string side, float x, float load)
        {
            var contact=new SomaticContactFrameRequest(1,10,x,0,0,0,1,0,load,.005f*load,0,0,8000,5,
                "avatar_unity_"+side+"_foot_contact");
            return new(side+"_foot",contact,new(load/10,load*2/10,load*3/10,load*4/10),true);
        }
        foreach(float x in new[]{-.2f,0,.024f,.2f})
        {
            var r=new AvatarPlantarReading(Session,"fixture",1,5,1005,0,Foot("left",x,100),Foot("right",-x,200));
            Assert.Equal(10,Left.ReadNewtons(r));
            Assert.Equal(80,new PlantarField(PlantarSide.Right,PlantarRegion.ForefootLateral).ReadNewtons(r));
            Assert.Throws<ArgumentException>(()=>Left.ReadNewtons(r with{Left=r.Right}));
        }
    }

    [Fact]
    public void PerFieldIdentitySurvivesRefinementAndSeparatesFeet()
    {
        var input=MerkelStressPa.Uniform(100);
        MerkelFibreSpike First(AvatarMerkelFibre f)
        {
            for(int i=0;i<30;i++)
                if(f.Advance(i,input).Spike is { } spike)return spike;
            throw new InvalidOperationException("No crossing.");
        }
        var coarse=First(Fibre());
        var fine=First(Fibre(.25));
        Assert.Equal(coarse.EventId,fine.EventId);
        Assert.Equal(coarse.TimeMs,fine.TimeMs,9);
        var other=First(new(Session,Cell,Left with{Side=PlantarSide.Right},1000,1));
        Assert.NotEqual(coarse.EventId,other.EventId);
    }

    [Fact]
    public void SustainedDriveAdaptsAndCannotBypassRefractory()
    {
        var f=Fibre(.5);
        var spikes=new List<double>();
        for(int i=0;i<4000;i++)
            if(f.Advance(i,MerkelStressPa.Uniform(25)).Spike is { } spike)spikes.Add(spike.TimeMs);
        Assert.True(spikes.Count>5);
        Assert.True(spikes[1]-spikes[0]<spikes[^1]-spikes[^2]);
        for(int i=1;i<spikes.Count;i++)Assert.True(spikes[i]-spikes[i-1]>1);
    }
}

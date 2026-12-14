using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class PlantarInputTests
{
    private static readonly PhysicalSampleClock Clock = new(Guid.Parse("a25ee18c-7b84-4d4e-87d3-5b2a012f4416"),
        "avatar", "avatar_unity_body", 0, 2.5, 0, 1000);
    private static readonly PhysicalContactSite[] Sites =
        [new("left_foot", "avatar_unity_left_foot_contact"), new("right_foot", "avatar_unity_right_foot_contact")];
    private static PhysicalObservationLayout Layout() => new(Clock, "unity-contact-test", Sites,
        new("complete-test", [], []));
    private static PhysicalFootPressureFrame Spread(float force) => new(force/4, force/4, force/4, force/4);
    private static PhysicalObservationFrame Frame(long step = 0, float left = 0, float right = 0)
    {
        var a = PhysicalArticulationFrame.Neutral with
        {
            LeftFootLoadNewtons = left, LeftFootPressure = Spread(left),
            RightFootLoadNewtons = right, RightFootPressure = Spread(right)
        };
        var body = new PhysicalBodyFrameRequest(step, 40000-step, 0, 0, 0, 0, 0, 0,
            6_000_000, 1, 37, .98f, .75f, Clock.SourceId, a);
        return new(body, Sites.Select((s,i) =>
        {
            float load = i == 0 ? left : right;
            return new PhysicalContactObservation(s.SiteId, new(step, 70000-step, 0, 0, 0, 0, 1, 0,
                load, load*.0025f, 0, 0, 8000, 2.5f, s.SourceId));
        }).ToArray());
    }
    private static PhysicalObservationSample Capture(PhysicalObservationFrame f) =>
        PhysicalObservationProtocol.Capture(Layout(), f.Body.Sequence, f);

    [Theory]
    [InlineData(0f, 0f)]
    [InlineData(5000f, 5000f)]
    [InlineData(6679.3335f, 5299.1987f)]
    [InlineData(20000f, 0f)]
    [InlineData(0f, 20000f)]
    public void MatchingImpactRetainsEveryEncodedLoad(float left, float right)
    {
        var f=Frame(0,left,right);
        Assert.True(PhysicalBodyFrameDescriptor.TryCreate(f.Body,out var b,out var reason),reason);
        Assert.Equal(f.Body.Articulation,b!.Articulation);
        Assert.All(f.Contacts,c=>Assert.True(SomaticContactDescriptor.TryCreate(c.Observation,out _,out var error),error));
        var pair=new AvatarPlantarInput(Layout()).Publish(Capture(f)).Reading;
        Assert.Equal(left,pair.Left.Contact.ForceNewtons);
        Assert.Equal(right,pair.Right.Contact.ForceNewtons);
        Assert.Equal(Spread(left),pair.Left.RegionalLoads);
        Assert.Equal(Spread(right),pair.Right.RegionalLoads);
        Assert.Equal(left>0,pair.Left.HasRegionalLoad);
        Assert.Equal(right>0,pair.Right.HasRegionalLoad);
        Assert.Null(pair.PreviousPhysicalTimeMs);
    }

    [Theory]
    [InlineData("absent")]
    [InlineData("unloaded")]
    [InlineData("mismatch")]
    [InlineData("negative")]
    [InlineData("nonfinite")]
    [InlineData("overrange")]
    [InlineData("hand")]
    [InlineData("ordinary-regional-overflow")]
    public void RejectInvalidOrUnaccountedImpact(string fault)
    {
        float force=fault=="overrange"?MathF.BitIncrement(20000f):6000f;
        var body=Frame(left:force).Body;var a=body.Articulation!;
        a=fault switch
        {
            "absent"=>a with{LeftFootPressure=null},
            "unloaded"=>a with{LeftFootPressure=PhysicalFootPressureFrame.Unloaded},
            "mismatch"=>a with{LeftFootPressure=Spread(5999)},
            "negative"=>a with{LeftFootPressure=new(-1,1,3000,3000)},
            "nonfinite"=>a with{LeftFootPressure=new(float.NaN,0,0,0)},
            "hand"=>a with{RightHandLoadNewtons=5001},
            "ordinary-regional-overflow"=>a with{LeftFootLoadNewtons=5000,LeftFootPressure=new(5001,0,0,0)},
            _=>a
        };
        Assert.False(PhysicalBodyFrameDescriptor.TryCreate(body with{Articulation=a},out var accepted,out var reason));
        Assert.Null(accepted);Assert.False(string.IsNullOrWhiteSpace(reason));
    }

    [Fact]
    public void SingleRegionImpactAndLegacyAbsentRegionsKeepTheirMeaning()
    {
        var f=Frame(left:6100).Body;
        var a=f.Articulation! with{LeftFootPressure=new(0,6100,0,0)};
        Assert.True(PhysicalBodyFrameDescriptor.TryCreate(f with{Articulation=a},out var d,out var error),error);
        Assert.Equal(6100,d!.Articulation.LeftFootPressure!.HeelLateralLoadNewtons);
        var legacy=a with{LeftFootLoadNewtons=5000,LeftFootPressure=null};
        Assert.True(PhysicalBodyFrameDescriptor.TryCreate(f with{Articulation=legacy},out var old,out error),error);
        Assert.Null(old!.Articulation.LeftFootPressure);
    }

    [Fact]
    public void RetryIsIdempotentAndTimeBelongsToThePhysicalClock()
    {
        var owner=new AvatarPlantarInput(Layout());var zero=Capture(Frame());
        var first=owner.Publish(zero);
        var step=Capture(Frame(1,6000,120));
        Assert.Throws<InvalidOperationException>(()=>owner.Publish(step));
        Assert.Throws<ArgumentException>(()=>owner.Acknowledge("other"));
        Assert.Same(first,owner.Publish(zero));owner.Acknowledge(first.Sha256);owner.Acknowledge(first.Sha256);
        Assert.Same(first,owner.Publish(zero));Assert.False(owner.Pending);
        var next=owner.Publish(step);
        Assert.Equal(0,next.Reading.PreviousPhysicalTimeMs);Assert.Equal(1002.5,next.Reading.AvailableAtNeuralMs);
        Assert.Equal(15,next.Reading.Left.Contact.ImpulseNewtonSeconds);
        Assert.Throws<ArgumentException>(()=>owner.Publish(Capture(Frame(1,5999,120))));
        Assert.Throws<ArgumentException>(()=>owner.Acknowledge(first.Sha256));
        owner.Acknowledge(next.Sha256);
        Assert.Throws<ArgumentException>(()=>owner.Publish(zero));
        Assert.Throws<ArgumentException>(()=>owner.Publish(Capture(Frame(3))));
    }

    [Theory]
    [InlineData("force")]
    [InlineData("impulse")]
    [InlineData("missing")]
    [InlineData("distribution")]
    [InlineData("clock")]
    [InlineData("digest")]
    public void CorruptRightFootCannotCommitEitherSide(string fault)
    {
        var f=Frame(0,140,360);var a=f.Body.Articulation!;var right=f.Contacts[1];
        var changed=right.Observation with{ForceNewtons=fault=="force"?359:360,
            ImpulseNewtonSeconds=fault=="impulse"?3:right.Observation.ImpulseNewtonSeconds};
        var candidate=Capture(f with{Body=f.Body with{Articulation=a with{RightFootPressure=fault switch
            {"missing"=>null,"distribution"=>Spread(10),_=>a.RightFootPressure}}},
            Contacts=[f.Contacts[0],right with{Observation=changed}]});
        candidate=fault switch{"clock"=>candidate with{NeuralTimeMs=1001},"digest"=>candidate with{ObservationSha256="wrong"},_=>candidate};
        var owner=new AvatarPlantarInput(Layout());Assert.Throws<ArgumentException>(()=>owner.Publish(candidate));
        Assert.False(owner.Pending);Assert.Equal(360,owner.Publish(Capture(f)).Reading.Right.Contact.ForceNewtons);
    }

    [Fact]
    public void LinkLoadWithoutSoleSupportStaysSeparate()
    {
        var f=Frame(0,150);
        var sample=Capture(f with{Body=f.Body with{Articulation=f.Body.Articulation! with{LeftFootPressure=PhysicalFootPressureFrame.Unloaded}}});
        var left=new AvatarPlantarInput(Layout()).Publish(sample).Reading.Left;
        Assert.Equal(150,left.Contact.ForceNewtons);Assert.False(left.HasRegionalLoad);
    }

    [Fact]
    public void ReferenceAndMissingFootChannelsCannotMasqueradeAsObservations()
    {
        Assert.Throws<ArgumentException>(()=>new AvatarPlantarInput(new(Clock,"test",Sites,
            new("test",[],["/articulation/rightFootPressure"]))));
        Assert.Throws<ArgumentException>(()=>new AvatarPlantarInput(new(Clock,"test",Sites,
            new("test",["/articulation/leftFootLoadNewtons"],[]))));
        Assert.Throws<ArgumentException>(()=>new AvatarPlantarInput(new(Clock,"test",[Sites[1]],
            new("test",[],[]))));
    }
}

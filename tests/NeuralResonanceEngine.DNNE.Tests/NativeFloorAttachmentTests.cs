using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

// Isolated binding controls. Reuse the existing equilibrium fixture, with
// deliberately distinct velocities. No claim about a live player or posture.
public sealed class NativeFloorAttachmentTests
{
    private static readonly Guid Session=Guid.Parse("a7c103b9-59f2-440a-9721-bc4561ac0385");
    private static readonly Guid Prior=Guid.Parse("9e5924f3-9199-41a7-a061-03ffd597b448");
    private static readonly string Before=new('A',64),After=new('B',64);
    private static readonly JsonSerializerOptions Web=new(JsonSerializerDefaults.Web);
    private const double Step=1000d*(double).005f;
    private const string Body="fresh-session-body";

    private static (NativeFloorAttachment Reference,byte[] Bytes,CausalMotorAttachment Receipt) Fixture()
    {
        using var stream=typeof(NativeFloorAttachmentTests).Assembly.GetManifestResourceStream("NativeFeedbackPopulationSource.json")!;
        using var file=JsonDocument.Parse(stream);
        var input=file.RootElement.GetProperty("input");
        var bytes=JsonSerializer.SerializeToUtf8Bytes(input);
        var cases=input.GetProperty("cases");
        NativeFloorAttachment.Leg Leg(int index,string id,double velocity)=>new(id,
            cases[index].GetProperty("initialMusculotendonLengthMeters").GetDouble(),velocity);
        var saved=new NativeFloorAttachment(NativeFloorAttachment.Format,Prior,Before,After,
            Convert.ToHexString(SHA256.HashData(bytes)),Step,[Leg(0,"tibant_l",-.02),Leg(1,"tibant_r",.01)]);
        var frame=new MotorMechanicalFrame(Session,Body,1,Step,Guid.Empty,saved.Legs.Select(
            path=>new MusculotendonPathMeasurement(path.MuscleId,path.LengthMeters,path.VelocityMetersPerSecond)).ToArray());
        var clock=new PhysicalSampleClock(Session,"native-active-feedback","avatar_unity_body",0,Step,0,1000);
        return (saved,bytes,new CausalMotorAttachment(clock,frame,new string('C',64)));
    }

    private static NativeFeedbackPopulation Plan(byte[] bytes)
    {
        using var input=JsonDocument.Parse(bytes);
        return NativeFeedbackPopulation.FromPreservedInput(input.RootElement,Session,"isolated-native-feedback-motor",
            new("Fixture only",MotoneuronReferenceParameters.CatLowThreshold,-65,.125,.003125,1,
                MotorReceptorKind.AmpaReference,50,.125,2.0625));
    }

    [Fact]
    public void PassiveCheckPreservesTheObservedPathMotionAndAllFreshMotorContacts()
    {
        var (saved,bytes,receipt)=Fixture();
        var actual=NativeFloorAttachment.Read(JsonSerializer.Serialize(saved,Web),bytes);
        var plan=Plan(bytes);
        var contacts=plan.Muscles.SelectMany(m=>m.Units.Select(u=>u.Contact)).ToArray();
        Assert.Equal(294,contacts.Length);
        var result=actual.Verify(plan,receipt,Body,Before,After);
        Assert.Equal(2,result.Length);
        for(int i=0;i<2;i++)
        {
            Assert.Equal(saved.Legs[i].VelocityMetersPerSecond,result[i].VelocityMetersPerSecond);
            Assert.Equal(plan.Muscles[i].InitialFiberLengthMeters,result[i].FiberLengthMeters);
            Assert.Equal(0d,plan.Muscles[i].InitialFiberVelocityMetersPerSecond);
            Assert.InRange(Math.Abs(result[i].ResidualNewtons),0,result[i].AllowanceNewtons);
            Assert.True(result[i].TendonNewtons>0);
        }
        Assert.Equal(contacts,plan.Muscles.SelectMany(m=>m.Units.Select(u=>u.Contact)).ToArray());
    }

    [Theory]
    [InlineData("session")]
    [InlineData("prior-pose")]
    [InlineData("post-pose")]
    [InlineData("body")]
    [InlineData("time")]
    [InlineData("right-length")]
    [InlineData("left-speed")]
    [InlineData("side-order")]
    public void DifferentPhysicalEndpointsCannotUseARecordedStart(string change)
    {
        var (saved,bytes,receipt)=Fixture();
        var left=saved.Legs[0];var right=saved.Legs[1];
        var altered=change switch
        {
            "session"=>saved with{SourceSession=Session},
            "prior-pose"=>saved with{BeforeSha256=new string('D',64)},
            "post-pose"=>saved with{AfterSha256=new string('E',64)},
            "time"=>saved with{PhysicalTimeMs=5},
            "right-length"=>saved with{Legs=[left,right with{LengthMeters=Math.BitIncrement(right.LengthMeters)}]},
            "left-speed"=>saved with{Legs=[left with{VelocityMetersPerSecond=0},right]},
            "side-order"=>saved with{Legs=[right,left]},
            "body"=>saved,
            _=>throw new ArgumentOutOfRangeException(nameof(change))
        };
        var plan=Plan(bytes);
        Assert.Throws<ArgumentException>(()=>altered.Verify(plan,receipt,change=="body"?"different":Body,Before,After));
    }

    [Fact]
    public void CorrectTimeAndPathCannotConcealAStaleFiberEvenWithARecomputedFileHash()
    {
        var (saved,bytes,receipt)=Fixture();
        var input=JsonNode.Parse(bytes)!;
        var right=input["cases"]![1]!;
        right["initialFiberLengthMeters"]=Math.BitIncrement(right["initialFiberLengthMeters"]!.GetValue<double>());
        var changed=JsonSerializer.SerializeToUtf8Bytes(input);
        Assert.Throws<ArgumentException>(()=>NativeFloorAttachment.Read(JsonSerializer.Serialize(saved,Web),changed));
        var rehashed=saved with{PopulationSha256=Convert.ToHexString(SHA256.HashData(changed))};
        var reference=NativeFloorAttachment.Read(JsonSerializer.Serialize(rehashed,Web),changed);
        var plan=Plan(changed);
        plan.ValidatePassiveEndpoint(receipt.Frame);
        Assert.Throws<ArgumentException>(()=>reference.Verify(plan,receipt,Body,Before,After));
    }

    [Theory]
    [InlineData("missing-velocity")]
    [InlineData("extra-field")]
    [InlineData("duplicate-session")]
    public void IncompleteOrAmbiguousDeclarationsFailBeforeAPlayerStarts(string change)
    {
        var (saved,bytes,_)=Fixture();
        var data=JsonSerializer.SerializeToNode(saved,Web)!;
        if(change=="missing-velocity")data["legs"]![1]!.AsObject().Remove("velocityMetersPerSecond");
        if(change=="extra-field")data["posturalTorque"]=0;
        var text=data.ToJsonString();
        if(change=="duplicate-session")text="{\"sourceSession\":\""+Prior+"\","+text[1..];
        Assert.Throws<JsonException>(()=>NativeFloorAttachment.Read(text,bytes));
    }
}

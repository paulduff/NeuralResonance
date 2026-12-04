using System.Globalization;
using System.Reflection;
using System.Text.Json;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;
public sealed class HipMuscleFrameTests
{
    private readonly Xunit.Abstractions.ITestOutputHelper _output;
    public HipMuscleFrameTests(Xunit.Abstractions.ITestOutputHelper output)=>_output=output;
    private static readonly MusclePathVector X=new(1,0,0),Y=new(0,1,0),Z=new(0,0,1),Zero=default;
    private static readonly string SourceHash=new('A',64),BodyHash=new('B',64);
    private static void Close(MusclePathVector a,MusclePathVector b)=>Assert.InRange((a-b).Magnitude,0,2e-12);
    private static HipMaterialLandmarks Source()=>new("pelvis","femur_l","femur_r",(Z*-1),Z,Zero,(Y*-1)*2,Zero,(Y*-1)*4,Y,X,1);
    private static HipMaterialLandmarks Target()=>new("native_pelvis","left_thigh","right_thigh",(X*-1)*2,X*2,Zero,(Y*-1)*3,Zero,(Y*-1)*8,Y,Z,-1);
    private static AvatarHipMuscleFrameMap Map()=>new(Source(),Target(),SourceHash,BodyHash);
    [Fact] public void Both_hip_centres_and_each_femur_landmark_are_retained()
    {
        var m=Map();var s=Source();var t=Target();
        Close(t.LeftHipInPelvis,m.Pelvis.MapPoint(s.LeftHipInPelvis));Close(t.RightHipInPelvis,m.Pelvis.MapPoint(s.RightHipInPelvis));
        Close(t.LeftHipInFemur,m.LeftFemur.MapPoint(s.LeftHipInFemur));Close(t.LeftKneeInFemur,m.LeftFemur.MapPoint(s.LeftKneeInFemur));
        Close(t.RightHipInFemur,m.RightFemur.MapPoint(s.RightHipInFemur));Close(t.RightKneeInFemur,m.RightFemur.MapPoint(s.RightKneeInFemur));
        Assert.Equal(2,m.Pelvis.Scale);Assert.Equal(1.5,m.LeftFemur.Scale);Assert.Equal(2,m.RightFemur.Scale);
        Assert.Equal(-1,m.Pelvis.OrientationParity);
    }
    [Fact] public void Asymmetric_hip_line_is_preserved_without_flattening()
    {
        var left=new MusclePathVector(-2,1,3);var right=new MusclePathVector(4,3,5);
        var frame=MuscleAnatomicalFrame.FromLeftRight("pelvis",left,right,Y,-1);
        Close(left,frame.OriginMeters-frame.Right*((right-left).Magnitude/2));
        Close(right,frame.OriginMeters+frame.Right*((right-left).Magnitude/2));
        Assert.NotEqual(0,frame.Right.Y);Assert.NotEqual(0,frame.Right.Z);
    }
    [Theory]
    [InlineData(1)]
    [InlineData(-1)]
    public void Declared_handedness_and_axial_mapping_are_explicit(int hand)
    {
        var f=MuscleAnatomicalFrame.FromLeftRight("pelvis",(Z*-1),Z,Y,hand);
        Close(X*hand,f.Anterior);Close(Y,f.Superior);Close(Z,f.Right);Assert.Equal(hand,f.Handedness);
        var map=new AvatarMuscleFrameMap(f,new("native",Zero,Z,Y,X),1,SourceHash,BodyHash,"analytic");
        Close(MuscleAnatomicalFrame.Cross(map.MapDirection(X),map.MapDirection(Y)),map.MapAxialDirection(Z));
    }
    [Fact] public void Swapped_labels_change_the_map_instead_of_being_silently_corrected()
    {
        var ordinary=MuscleAnatomicalFrame.FromLeftRight("p",(Z*-1),Z,Y,1);
        var reversed=MuscleAnatomicalFrame.FromLeftRight("p",Z,(Z*-1),Y,1);
        Close(ordinary.Right*-1,reversed.Right);Close(ordinary.Anterior*-1,reversed.Anterior);Close(ordinary.Superior,reversed.Superior);
    }
    [Theory]
    [InlineData(0)]
    [InlineData(1)]
    [InlineData(2)]
    [InlineData(3)]
    [InlineData(4)]
    [InlineData(5)]
    public void Reject_degenerate_or_nonfinite_pelvis_frame(int kind)
    {
        var left=kind==0?Z:kind==1?new MusclePathVector(double.NaN,0,0):(Z*-1);
        var hint=kind==2?Z:kind==3?Zero:kind==4?new MusclePathVector(0,double.PositiveInfinity,0):Y;
        Assert.Throws<ArgumentException>(()=>MuscleAnatomicalFrame.FromLeftRight("p",left,Z,hint,kind==5?0:1));
    }
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Duplicate_body_identity_is_rejected(bool target)
    {
        var s=Source();var t=Target();if(target)t=t with{RightFemurId=t.LeftFemurId};else s=s with{PelvisId=s.LeftFemurId};
        Assert.Throws<ArgumentException>(()=>new AvatarHipMuscleFrameMap(s,t,SourceHash,BodyHash));
    }
    [Fact] public void Fixed_path_keeps_original_attachment_order_and_side()
    {
        var m=Map();var source=new[]{new MusclePathAnchor("origin","pelvis",new(.5,.2,-1)),new MusclePathAnchor("via","pelvis",new(.2,0,-1)),new MusclePathAnchor("insert","femur_l",new(.1,-1,0))};
        string before=JsonSerializer.Serialize(source);var path=m.BindFixedHipPath("hip_l",MuscleHipSide.Left,source);
        Assert.Equal(before,JsonSerializer.Serialize(source));Assert.Equal(new[]{"origin","via","insert"},path.Anchors.Select(p=>p.AttachmentId));
        Assert.Equal(new[]{"native_pelvis","native_pelvis","left_thigh"},path.Anchors.Select(p=>p.BodyId));
        Assert.Equal(m.Fingerprint,path.Provenance);Assert.Equal(BodyHash,path.BodyGeometryFingerprint);
        Assert.Equal(path.Fingerprint,m.BindFixedHipPath("hip_l",MuscleHipSide.Left,source).Fingerprint);
    }
    [Theory]
    [InlineData("femur_r")]
    [InlineData("unknown")]
    [InlineData("pelvis")]
    public void Wrong_side_or_missing_crossing_is_rejected(string body)
    {
        Assert.Throws<ArgumentException>(()=>Map().BindFixedHipPath("m",MuscleHipSide.Left,
            new[]{new MusclePathAnchor("a","pelvis",Zero),new MusclePathAnchor("b",body,X)}));
    }
    [Fact] public void Undeclared_side_is_rejected()
    {Assert.Throws<ArgumentOutOfRangeException>(()=>Map().BindFixedHipPath("m",(MuscleHipSide)42,Array.Empty<MusclePathAnchor>()));}
    [Fact] public void All_original_fixed_hip_paths_are_retained_in_the_declared_frames()
    {
        using var resource=Assembly.GetExecutingAssembly().GetManifestResourceStream("HipAnatomicalInput.json")!;
        using var document=JsonDocument.Parse(resource);var root=document.RootElement;
        Assert.Equal("paired-hip-anatomical-input-v1",root.GetProperty("version").GetString());
        var sides=root.GetProperty("sides").EnumerateArray().ToArray();Assert.Equal(new[]{"l","r"},sides.Select(s=>s.GetProperty("side").GetString()));
        var left=sides[0];var right=sides[1];
        var source=new HipMaterialLandmarks("/bodyset/pelvis","/bodyset/femur_l","/bodyset/femur_r",
            Text(left,"sourceHipInPelvis"),Text(right,"sourceHipInPelvis"),Text(left,"sourceHipInFemur"),Text(left,"sourceKneeInFemur"),
            Text(right,"sourceHipInFemur"),Text(right,"sourceKneeInFemur"),Y,X,1);
        var target=new HipMaterialLandmarks("pelvis","left_thigh","right_thigh",
            Native(left,"nativeThighGeometry","parentAnchorPosition"),Native(right,"nativeThighGeometry","parentAnchorPosition"),
            Native(left,"nativeThighGeometry","anchorPosition"),Native(left,"nativeShinGeometry","parentAnchorPosition"),
            Native(right,"nativeThighGeometry","anchorPosition"),Native(right,"nativeShinGeometry","parentAnchorPosition"),Y,Z,-1);
        var maps=new AvatarHipMuscleFrameMap(source,target,root.GetProperty("sourceSha256").GetString()!,root.GetProperty("originalNativeGeometrySha256").GetString()!);
        int count=0,points=0;
        foreach(var side in sides)
        {
            bool l=side.GetProperty("side").GetString()=="l";
            foreach(var muscle in side.GetProperty("muscles").EnumerateArray())
            {
                Assert.False(muscle.GetProperty("requiresWrapping").GetBoolean());Assert.Empty(muscle.GetProperty("wrapping").EnumerateArray());
                var original=muscle.GetProperty("points").EnumerateArray().Select(p=>new MusclePathAnchor(p.GetProperty("name").GetString()!,p.GetProperty("parentFrame").GetString()!,
                    ArrayVector(p.GetProperty("locationMeters")))).ToArray();
                var path=maps.BindFixedHipPath(muscle.GetProperty("name").GetString()!,l?MuscleHipSide.Left:MuscleHipSide.Right,original);
                _output.WriteLine("HIP_PATH_JSON "+JsonSerializer.Serialize(new{Side=l?"l":"r",Path=path,Maps=maps,Source=source,Target=target}));
                count++;points+=original.Length;
            }
        }
        Assert.Equal(14,count);Assert.Equal(30,points);
    }
    private static MusclePathVector Text(JsonElement e,string key)
    {var v=e.GetProperty(key).GetProperty("translationText").GetString()!.Split((char[]?)null,StringSplitOptions.RemoveEmptyEntries).Select(x=>double.Parse(x,CultureInfo.InvariantCulture)).ToArray();return new(v[0],v[1],v[2]);}
    private static MusclePathVector Native(JsonElement e,string frame,string key)
    {var v=e.GetProperty(frame).GetProperty(key);return new(v.GetProperty("x").GetDouble(),v.GetProperty("y").GetDouble(),v.GetProperty("z").GetDouble());}
    private static MusclePathVector ArrayVector(JsonElement e)=>new(e[0].GetDouble(),e[1].GetDouble(),e[2].GetDouble());
}

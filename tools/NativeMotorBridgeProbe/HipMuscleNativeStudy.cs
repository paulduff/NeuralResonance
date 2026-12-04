#nullable enable
using System.Text.Json;

// Actual native mechanics with prescribed tensions. This is deliberately not
// a neuronal recruitment or standing experiment.
internal static class HipMuscleNativeStudy
{
    internal const string Version="native-hip-and-lower-leg-paths-v1";
    internal static void Run(string player,string mappingFile,string inputFile,string output,bool visible)
    {
        if(!new[]{player,mappingFile,inputFile,output}.All(Path.IsPathFullyQualified)||!File.Exists(player)||
            !File.Exists(mappingFile)||!File.Exists(inputFile)||Directory.Exists(output))
            throw new ArgumentException("Use frozen mapped anatomy, a preserved player and a fresh absolute output directory.");
        using var mapping=JsonDocument.Parse(File.ReadAllText(mappingFile));using var input=JsonDocument.Parse(File.ReadAllText(inputFile));
        var root=mapping.RootElement;
        if(root.GetProperty("version").GetString()!="declared-hip-and-lower-leg-paths-v1"||root.GetProperty("runtimeSelected").GetBoolean()||
            root.GetProperty("hipMuscles").GetInt32()!=14||root.GetProperty("lowerLegMuscles").GetInt32()!=10)
            throw new ArgumentException("Retain both reviewed path families.");
        var paths=root.GetProperty("paths").EnumerateArray().Select(p=>p.GetProperty("path"))
            .OrderBy(p=>p.GetProperty("MuscleId").GetString(),StringComparer.Ordinal).ToArray();
        var expected=new[]{"glmed1","glmed2","glmed3","glmin1","glmin2","glmin3","piri","tibant","soleus","tibpost","perlong","perbrev"}
            .SelectMany(name=>new[]{name+"_l",name+"_r"}).OrderBy(name=>name,StringComparer.Ordinal).ToArray();
        if(!paths.Select(p=>p.GetProperty("MuscleId").GetString()).SequenceEqual(expected)||paths.Sum(p=>p.GetProperty("Anchors").GetArrayLength())!=74)
            throw new ArgumentException("Retain all 24 original muscle identities and 74 attachment points.");
        using var original=JsonDocument.Parse(input.RootElement.GetProperty("originalNativeEndpointJson").GetString()!);
        using var geometry=JsonDocument.Parse(original.RootElement.GetProperty("geometryJson").GetString()!);
        if(paths.Any(p=>p.GetProperty("BodyGeometryFingerprint").GetString()!=original.RootElement.GetProperty("bodyFingerprint").GetString()))
            throw new ArgumentException("The source body differs from the mapped body.");
        var cases=new[]{new NamedMuscleNativeStudy.Condition("quiet","",0)}
            .Concat(expected.Select(name=>new NamedMuscleNativeStudy.Condition(name,name,0)))
            .Append(new NamedMuscleNativeStudy.Condition("quiet-inspected","",2)).ToArray();
        Directory.CreateDirectory(output);
        NativeHingeBody.Write(Path.Combine(output,"protocol.json"),new{Version,CaseOwnerVersion=NamedMuscleNativeStudy.Version,Cases=cases,
            PrescribedTensionNewtons=40,PassivePreludeSteps=1,VisiblePlayer=visible,HipMuscles=14,LowerLegMuscles=10,
            FootScaleIsDeclaredShinRatio=true,AnatomicalFitQualified=false,NeuronalSourceExecuted=false,MuscleCellExecuted=false});
        foreach(var condition in cases)NamedMuscleNativeStudy.RunCase(player,output,paths,original.RootElement,geometry.RootElement,condition,visible);
        NativeHingeBody.Write(Path.Combine(output,"result.json"),new{Version,Completed=true,NativeCases=26,PhysicsSteps=208,
            PhysicalEndpoints=234,HeadReceipts=702,ExtraInspections=18,IndependentSavedComparisonRequired=true,
            NeuronalSourceExecuted=false,MuscleCellExecuted=false,AvatarStandingQualified=false});
    }
}

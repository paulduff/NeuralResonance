using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

namespace NeuralResonanceEngine.DNNE.Tests;

// Frozen completed evidence, initial construction only. No active sensory,
// motor, muscle or Unity trajectory is inferred from these controls.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class NativeFeedbackSetupTests
{
    static readonly JsonSerializerOptions Json=new(JsonSerializerDefaults.Web){IncludeFields=true};
    static readonly Guid Session=Guid.Parse("3bcafc63-b02c-4b11-bc59-b51527a951ca");
    static JsonDocument Fixture(string name)=>JsonDocument.Parse(typeof(NativeFeedbackSetupTests).Assembly.GetManifestResourceStream(name)!);
    static NativeFeedbackPopulation.Assumptions Assumptions()=>new(
        "Existing isolated CatLowThreshold cell, AMPA reference and 2.0625 ms axon; recruitment/spinal conductance uncalibrated",
        MotoneuronReferenceParameters.CatLowThreshold,-65,.125,.003125,1,MotorReceptorKind.AmpaReference,50,.125,2.0625);
    static NativeFeedbackPopulation Population(JsonElement input)=>NativeFeedbackPopulation.FromPreservedInput(input,Session,"isolated-complete-ta",Assumptions());
    static void Evidence(string name,object value)
    {
        var root=Environment.GetEnvironmentVariable("NRE_NATIVE_FEEDBACK_SETUP_EVIDENCE_DIR");if(string.IsNullOrWhiteSpace(root))return;
        Assert.True(Path.IsPathFullyQualified(root));Directory.CreateDirectory(root);
        using var file=new FileStream(Path.Combine(root,name+".json"),FileMode.CreateNew);JsonSerializer.Serialize(file,value,Json);
    }
    static (AvatarCanalAfferentClock Clock,AvatarSkullObservation First,AvatarSkullObservation Second,NativeActiveCanalSource.Identity Identity) SourceInput(JsonElement root)
    {
        var initial=root.GetProperty("originalInitial");var binding=initial.GetProperty("binding");
        var physical=binding.GetProperty("physicalClock").Deserialize<PhysicalSampleClock>(Json)!;
        var clock=new AvatarCanalAfferentClock(physical,binding.GetProperty("mechanicalTicksPerInterval").GetInt32(),binding.GetProperty("sourceStepsPerInterval").GetInt32());
        AvatarSkullObservation Head(JsonElement frame)=>frame.GetProperty("samples").EnumerateArray().Single(s=>s.GetProperty("sensorId").GetString()=="right")
            .GetProperty("observation").Deserialize<AvatarSkullObservation>(Json)!;
        var id=initial.GetProperty("source");
        return (clock,Head(root.GetProperty("heads")[0]),Head(root.GetProperty("heads")[1]),
            new(id.GetProperty("cellId").GetGuid(),id.GetProperty("instanceKey").GetString()!,id.GetProperty("neuronId").GetString()!));
    }

    [Fact]
    public void EveryOriginalSlowParameterRowOwnsASeparateMotorCellAndNmj()
    {
        using var fixture=Fixture("NativeFeedbackPopulationSource.json");var input=fixture.RootElement.GetProperty("input");var plan=Population(input);
        var rows=input.GetProperty("parameterRows").EnumerateArray().ToArray();Assert.Equal(147,rows.Length);
        Assert.Equal(294,plan.Bindings.Count);Assert.Equal(294,plan.MotorBranch.Cells.Count);Assert.Equal(294,plan.Descending.Contacts.Count);
        Assert.Equal(294,plan.Bindings.Select(b=>b.Motor.Instance).Distinct().Count());
        Assert.Equal(294,plan.Bindings.Select(b=>b.Motor.Projection).Distinct().Count());
        Assert.Equal(294,plan.Bindings.Select(b=>b.Motor.Synapse).Distinct().Count());
        foreach(var muscle in plan.Muscles)for(int i=0;i<147;i++)
        {
            Assert.Equal(147,muscle.Units.Count);var unit=muscle.Units[i];var binding=Assert.Single(plan.Bindings,b=>b.MuscleId==muscle.MuscleId&&b.SourceRow==i+1);
            Assert.Equal(rows[i].GetProperty("calcium").Deserialize<MotorUnitCalciumParameters>(Json),unit.Calcium);
            Assert.Equal(rows[i].GetProperty("lengthGainAboveOptimal").GetDouble(),unit.LengthGainAboveOptimal);
            Assert.Equal(rows[i].GetProperty("lengthGainBelowOptimal").GetDouble(),unit.LengthGainBelowOptimal);
            Assert.Equal(binding.Contact,unit.Contact);
            Assert.True(plan.Descending.DeclaresContact(binding.ReticularSourceIndex,binding.Motor.Neuron));
        }
        plan.MotorBranch.ValidateDeclaration(plan.Descending,"isolated-complete-ta-nucleus");
        Assert.Equal(plan.CanonicalJson,Population(input).CanonicalJson);
        Evidence("population",new{plan.CanonicalJson,plan.Fingerprint,Source=fixture.RootElement.GetProperty("provenance"),
            DistinctMotorOwners=294,OriginalRowsPerMuscle=147,NeuronalTrajectoryAdvanced=false,StandingQualified=false});
    }

    [Theory]
    [InlineData("missing-row")]
    [InlineData("duplicate-row")]
    [InlineData("changed-order")]
    public void IncompleteOrReorderedOriginalPopulationIsRejected(string change)
    {
        using var fixture=Fixture("NativeFeedbackPopulationSource.json");
        var root=System.Text.Json.Nodes.JsonNode.Parse(fixture.RootElement.GetProperty("input").GetRawText())!;
        var rows=root["parameterRows"]!.AsArray();
        if(change=="missing-row")rows.RemoveAt(146);
        else if(change=="duplicate-row")rows[146]=rows[145]!.DeepClone();
        else{var first=rows[0]!.DeepClone();rows[0]=rows[1]!.DeepClone();rows[1]=first;}
        using var changed=JsonDocument.Parse(root.ToJsonString());Assert.Throws<ArgumentException>(()=>Population(changed.RootElement));
    }

    [Fact]
    public void SavedPopulationCannotAttachAtADifferentBodyLengthOrEpoch()
    {
        using var fixture=Fixture("NativeFeedbackPopulationSource.json");var input=fixture.RootElement.GetProperty("input");var plan=Population(input);
        var cases=new[]{"left-mixed","right-mixed"}.Select(key=>input.GetProperty("cases").EnumerateArray().Single(c=>c.GetProperty("key").GetString()==key)).ToArray();
        var frame=new MotorMechanicalFrame(Session,"saved-test-body",1,cases[0].GetProperty("initialTimeMs").GetDouble(),Guid.Empty,
            cases.Select((c,i)=>new MusculotendonPathMeasurement(i==0?"tibant_l":"tibant_r",c.GetProperty("initialMusculotendonLengthMeters").GetDouble(),0)).ToArray());
        plan.ValidatePassiveEndpoint(frame);
        Assert.Throws<ArgumentException>(()=>plan.ValidatePassiveEndpoint(frame with{PhysicalTimeMs=frame.PhysicalTimeMs+.001}));
        Assert.Throws<ArgumentException>(()=>plan.ValidatePassiveEndpoint(frame with{SessionId=Guid.NewGuid()}));
        Assert.Throws<ArgumentException>(()=>plan.ValidatePassiveEndpoint(frame with{Paths=[frame.Paths[0],frame.Paths[1] with{LengthMeters=frame.Paths[1].LengthMeters+1e-9}]}));
        Assert.Throws<ArgumentException>(()=>plan.ValidatePassiveEndpoint(frame with{Paths=[frame.Paths[0]]}));
    }

    [Fact]
    public void OriginalActiveSensoryInitializationMatchesTheCompletedNativeCaptureExactly()
    {
        using var fixture=Fixture("NativeActiveCanalSource.json");var r=fixture.RootElement;var args=SourceInput(r);
        var built=NativeActiveCanalSource.Create(r.GetProperty("protocol"),args.Clock,args.First,args.Second,args.Identity);
        var original=r.GetProperty("originalInitial");var expected=original.GetProperty("neuronal").Deserialize<AvatarAfferentDynamicsState>(Json)!;
        Assert.Equal(JsonSerializer.Serialize(expected,Json),JsonSerializer.Serialize(built.Cell.Capture(),Json));
        Assert.Equal(original.GetProperty("fingerprint").GetString(),built.Source.Fingerprint);
        Assert.Equal(original.GetProperty("field").GetProperty("fingerprint").GetString(),built.Field.Fingerprint);
        Assert.Equal(original.GetProperty("attachment").GetProperty("fingerprint").GetString(),built.Attachment.Fingerprint);
        Assert.Equal(0,built.Source.Capture().CompletedSteps);Assert.Equal(0,built.Cell.Capture().CompletedSteps);
        Evidence("sensory",new{built.Source.Fingerprint,OriginalFingerprint=original.GetProperty("fingerprint").GetString(),
            OriginalInitialStateExact=true,InitialState=built.Cell.Capture(),Source=fixture.RootElement.GetProperty("provenance"),
            SensoryTrajectoryAdvanced=false,PhysiologicalFiringQualified=false,StandingQualified=false});
    }

    [Fact]
    public void ASecondReferenceCellHasIndependentIdentityWithoutChangingItsLoadedState()
    {
        using var fixture=Fixture("NativeActiveCanalSource.json");var r=fixture.RootElement;var args=SourceInput(r);
        var first=NativeActiveCanalSource.Create(r.GetProperty("protocol"),args.Clock,args.First,args.Second,args.Identity);
        var second=NativeActiveCanalSource.Create(r.GetProperty("protocol"),args.Clock,args.First,args.Second,
            new(StableNeuralIdentity.Create("native-feedback-second-reference-cell"),"isolated-native-feedback-afferent-2","reference-cell-2"));
        Assert.NotSame(first.Cell,second.Cell);Assert.NotSame(first.Cell.Kernel,second.Cell.Kernel);
        Assert.NotEqual(first.Cell.Capture().CellId,second.Cell.Capture().CellId);
        Assert.NotEqual(first.Source.Source.InstanceKey,second.Source.Source.InstanceKey);Assert.NotEqual(first.Source.Fingerprint,second.Source.Fingerprint);
        Assert.Equal(first.Cell.Capture().Values,second.Cell.Capture().Values);Assert.Equal(first.Cell.Capture().Settings,second.Cell.Capture().Settings);
        Assert.Equal(first.Source.Capture().Mechanical.LastReceipt!.Mechanics.Input.Skull,second.Source.Capture().Mechanical.LastReceipt!.Mechanics.Input.Skull);
        Assert.Equal(first.Field.Fingerprint,second.Field.Fingerprint);Assert.Equal(0,second.Source.Capture().CompletedSteps);
    }
}

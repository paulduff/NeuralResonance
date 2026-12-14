#nullable enable
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using static NativeActiveCanalSource;

// The closed loop selects this set explicitly. The original two canal cells,
// their projection IDs and delays remain identical when adding otoliths.
internal sealed class NativeActiveVestibularInputs
{
    internal const string OriginalProtocol="native-active-full-population-feedback-v1";
    internal const string MixedProtocol="native-active-mixed-vestibular-feedback-v1";
    internal sealed record Contact(GravityFibre Mount,[property:System.Text.Json.Serialization.JsonRequired] int TargetCell);
    internal sealed record Selection(string Version,string ParameterSource,Contact[] Otoliths);
    internal IReadOnlyList<Built> Canals {get;}
    internal IReadOnlyList<LoadedOtolith> Otoliths {get;}
    internal IReadOnlyList<VestibularConvergenceFibre> Fibres {get;}
    internal int Count=>Fibres.Count;
    internal static Selection ReadSelection(string json,Guid originalId)
    {
        // Missing orientation/offset/target fields may not silently become zero.
        var strict=new JsonSerializerOptions(JsonSerializerDefaults.Web){
            UnmappedMemberHandling=JsonUnmappedMemberHandling.Disallow,RespectRequiredConstructorParameters=true,
            AllowDuplicateProperties=false,PropertyNameCaseInsensitive=false,NumberHandling=JsonNumberHandling.Strict};
        strict.Converters.Add(new JsonStringEnumConverter());
        var selection=JsonSerializer.Deserialize<Selection>(json,strict)
            ??throw new ArgumentException("Missing explicit otolith selection.");
        Validate(selection,originalId);
        return selection;
    }
    internal static void Validate(Selection spec, Guid originalId)
    {
        ArgumentNullException.ThrowIfNull(spec);
        if(spec.Version!=MixedProtocol||string.IsNullOrWhiteSpace(spec.ParameterSource)||
            spec.Otoliths is not {Length:>=1 and <=16})
            throw new ArgumentException("Declare the mixed protocol, parameter source and one to sixteen distinct mounted fibres.");
        var ids=new HashSet<Guid>{originalId,SecondCanalId};
        var instances=new HashSet<string>(StringComparer.Ordinal){"isolated-native-canal-afferent","isolated-native-feedback-afferent-2"};
        foreach(var contact in spec.Otoliths)
        {
            var m=contact?.Mount??throw new ArgumentException("A receiving contact needs a mounted source.");
            ArgumentNullException.ThrowIfNull(m.Projection);m.Projection.Validate();
            if(m.SensorId is not ("left" or "right")||m.Identity is not { } id||!ids.Add(id.CellId)||
                string.IsNullOrWhiteSpace(id.Instance)||!id.Instance.StartsWith("isolated-",StringComparison.Ordinal)||
                !instances.Add(id.Instance)||string.IsNullOrWhiteSpace(id.Neuron)||
                m.Projection.Receptor!=AvatarVestibularBundleReceptor.Otolith||m.Projection.HairCellId!=id.CellId||
                contact.TargetCell is <0 or >=256)
                throw new ArgumentException("Each fibre requires its own isolated identity, named ear, explicit otolith projection and vestibular target.");
        }
    }
    private static Guid SecondCanalId=>StableNeuralIdentity.Create(OriginalProtocol,"second-colocated-reference-cell");
    internal static Guid OriginalId(JsonElement protocol)=>
        protocol.GetProperty("bundle").GetProperty("attachment").GetProperty("hairCellId").GetGuid();

    internal NativeActiveVestibularInputs(JsonElement protocol,AvatarCanalAfferentClock clock,
        ArticulatedHeadFrame baseline,ArticulatedHeadFrame endpoint,string instance,Selection? mixed)
    {
        var id=OriginalId(protocol);
        if(mixed is not null)Validate(mixed,id);
        if(baseline.PhysicsStep!=0||endpoint.PhysicsStep!=clock.FirstAngularStep||
            baseline.NeuralMs!=clock.PhysicalClock.NeuralEpochMs||endpoint.NeuralMs!=clock.SourceEpochMs||
            baseline.PhysicalMs!=clock.PhysicalClock.AtStep(0).PhysicalMs||
            endpoint.PhysicalMs!=clock.PhysicalClock.AtStep(clock.FirstAngularStep).PhysicalMs)
            throw new ArgumentException("Both head frames must be the original attachment endpoints.");
        ArticulatedHeadSample Head(ArticulatedHeadFrame frame,string side)
        {
            var sample=frame.Samples.Single(s=>s.SensorId==side);
            if(sample.Observation.SensorId!=side||sample.Observation.HeadBodyId!="head"||
                sample.Observation.PhysicsStep!=frame.PhysicsStep||
                sample.Observation.SampleId!=PhysicalSampleProtocol.Identity(clock.PhysicalClock,frame.PhysicsStep)||
                sample.Kinematics.RawObservationJson!=JsonSerializer.Serialize(sample.Observation))
                throw new ArgumentException("Changed material point or raw head observation.");
            return sample;
        }
        var right0=Head(baseline,"right");var right1=Head(endpoint,"right");
        var identities=new[]{new Identity(id,"isolated-native-canal-afferent",id.ToString("D")),
            new Identity(SecondCanalId,"isolated-native-feedback-afferent-2","reference-cell-2")};
        Canals=Array.AsReadOnly(identities.Select(i=>Create(protocol,clock,right0.Observation,right1.Observation,i)).ToArray());
        var fibres=new List<VestibularConvergenceFibre>();
        void Add(OwnedVestibularAfferentSource source,ArticulatedHeadSample first,ArticulatedHeadSample last,int target,string key)
        {
            var original=source.Capture().Skull;
            if(original!=last.Kinematics||original.PreviousObservationSha256!=first.Kinematics.RawObservationSha256)
                throw new ArgumentException("The sensory cell did not retain this material point's original two measurements.");
            var route=new ObservedAfferentRoute(StableNeuralIdentity.Create(key,"sensory-contact",source.Source.CellId),
                instance,target,.25,1,8);
            fibres.Add(new(source,Array.AsReadOnly(new[]{route})));
        }
        foreach(var c in Canals)Add(new(c.Source),right0,right1,17,OriginalProtocol);
        var added=new List<LoadedOtolith>();
        foreach(var contact in mixed?.Otoliths??Array.Empty<Contact>())
        {
            var first=Head(baseline,contact.Mount.SensorId);var last=Head(endpoint,contact.Mount.SensorId);
            var cell=CreateOtolith(protocol,clock,first.Observation,last.Observation,contact.Mount);
            Add(new(cell.Source),first,last,contact.TargetCell,MixedProtocol);added.Add(cell);
        }
        Otoliths=added.AsReadOnly();Fibres=fibres.AsReadOnly();
    }
}

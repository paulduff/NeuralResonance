#nullable enable
using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

// Declarations only. No prescribed population event is imported, and constructing
// this plan neither advances a neuron nor initializes/advances a muscle.
internal sealed class NativeFeedbackPopulation
{
    internal const string Version="native-feedback-complete-slow-population-v1";
    internal const string ParameterSha256="01123aec76d1acc18b306ae1bd9daabfd29fe9287b54212aef5db3f15f719ebd";
    internal sealed record Row(int RowIndex,int SourceRow,MotorUnitCalciumParameters Calcium,
        double LengthGainAboveOptimal,double LengthGainBelowOptimal);
    internal sealed record Initial(string MuscleId,DynamicMuscleGeometry Geometry,double PhysicalTimeMs,
        double MusculotendonLengthMeters,double FiberLengthMeters);
    internal sealed record Assumptions(string Provenance,MotoneuronReferenceParameters MotorParameters,
        double InitialVoltageMv,double SampleMs,double MaximumStepMs,int ReceptorCompartment,
        MotorReceptorKind ReceptorKind,double ReceptorConductanceNs,double ReceptorDelayMs,double AxonDelayMs);
    internal sealed record Binding(string MuscleId,int RowIndex,int SourceRow,int ReticularSourceIndex,
        ReceptorMotorIdentity Motor,MotorAxonContact Contact);
    internal IReadOnlyList<CausalMuscleDefinition> Muscles { get; }
    internal IReadOnlyList<Binding> Bindings { get; }
    internal ReticulospinalMotorBranch MotorBranch { get; }
    internal IsolatedDescendingProjection Descending { get; }
    internal string Fingerprint { get; }
    internal string CanonicalJson { get; }

    internal static NativeFeedbackPopulation FromPreservedInput(JsonElement input,Guid session,string instancePrefix,Assumptions assumptions)
    {
        if(input.GetProperty("version").GetString()!="named-ta-full-slow-population-dynamics-v1")
            throw new ArgumentException("Require the preserved complete slow-population input.");
        var json=new JsonSerializerOptions(JsonSerializerDefaults.Web);
        var rows=input.GetProperty("parameterRows").EnumerateArray().Select(r=>new Row(
            r.GetProperty("row").GetInt32(),r.GetProperty("sourceRow").GetInt32(),
            r.GetProperty("calcium").Deserialize<MotorUnitCalciumParameters>(json)!,
            r.GetProperty("lengthGainAboveOptimal").GetDouble(),r.GetProperty("lengthGainBelowOptimal").GetDouble())).ToArray();
        var cases=input.GetProperty("cases").EnumerateArray().ToArray();
        var initial=new[]{"left","right"}.Select((side,index)=>
        {
            var c=cases.Single(c=>c.GetProperty("key").GetString()==side+"-mixed");
            return new Initial(index==0?"tibant_l":"tibant_r",c.GetProperty("geometry").Deserialize<DynamicMuscleGeometry>(json)!,
                c.GetProperty("initialTimeMs").GetDouble(),c.GetProperty("initialMusculotendonLengthMeters").GetDouble(),
                c.GetProperty("initialFiberLengthMeters").GetDouble());
        }).ToArray();
        return new(session,instancePrefix,input.GetProperty("parameterSha256").GetString()!,rows,initial,assumptions);
    }

    internal NativeFeedbackPopulation(Guid session,string instancePrefix,string parameterSha256,
        IReadOnlyList<Row> rows,IReadOnlyList<Initial> initial,Assumptions assumptions)
    {
        ArgumentNullException.ThrowIfNull(rows);ArgumentNullException.ThrowIfNull(initial);ArgumentNullException.ThrowIfNull(assumptions);
        if(session==Guid.Empty||string.IsNullOrWhiteSpace(instancePrefix)||!instancePrefix.StartsWith("isolated-",StringComparison.Ordinal)||
            instancePrefix!=instancePrefix.Trim()||parameterSha256!=ParameterSha256||rows.Count!=147||
            rows.Any(r=>r is null||r.Calcium is null)||!rows.Select(r=>r.RowIndex).SequenceEqual(Enumerable.Range(0,147))||
            !rows.Select(r=>r.SourceRow).SequenceEqual(Enumerable.Range(1,147))||initial.Count!=2||
            initial.Any(i=>i is null||i.Geometry is null)||
            !initial.Select(i=>i.MuscleId).SequenceEqual(new[]{"tibant_l","tibant_r"})||
            initial[0].PhysicalTimeMs!=initial[1].PhysicalTimeMs||string.IsNullOrWhiteSpace(assumptions.Provenance)||
            !double.IsFinite(assumptions.AxonDelayMs)||assumptions.AxonDelayMs<0)
            throw new ArgumentException("Retain all 147 ordered source rows, both named TA initial states and explicit motor/contact assumptions.");
        foreach(var row in rows)
        {
            row.Calcium.Validate();
            if(!double.IsFinite(row.LengthGainAboveOptimal)||row.LengthGainAboveOptimal<=0||
                !double.IsFinite(row.LengthGainBelowOptimal)||row.LengthGainBelowOptimal<=0)
                throw new ArgumentException("Retain finite positive original length gains.");
        }
        foreach(var value in initial)
        {
            value.Geometry.Validate();
            if(!double.IsFinite(value.PhysicalTimeMs)||value.PhysicalTimeMs<0||
                !double.IsFinite(value.MusculotendonLengthMeters)||value.MusculotendonLengthMeters<=0||
                !double.IsFinite(value.FiberLengthMeters)||value.FiberLengthMeters<=0)
                throw new ArgumentException("Retain the saved passive fiber equilibrium and native path length/time.");
        }
        var cells=new List<ReticulospinalMotorCell>();var bindings=new List<Binding>();
        var units=new[]{new List<SlowMotorUnitDefinition>(),new List<SlowMotorUnitDefinition>()};
        // Bilateral row interleaving is an explicit diagnostic connection map,
        // not a claim that measured reticulospinal recruitment follows this map.
        foreach(var row in rows)for(int side=0;side<2;side++)
        {
            string muscle=initial[side].MuscleId,unit="slow-"+row.SourceRow.ToString("D3");
            int source=cells.Count%256;
            var identity=new ReceptorMotorIdentity(instancePrefix+"-"+muscle+"-"+unit,"alpha-"+muscle+"-"+unit,
                StableNeuralIdentity.Create(Version,instancePrefix,muscle,unit,"axon"),
                StableNeuralIdentity.Create(Version,instancePrefix,muscle,unit,"nmj"));
            var contact=MotorAxonContact.Create(identity.Instance,identity.Neuron,identity.Projection,muscle+"-"+unit,assumptions.AxonDelayMs);
            cells.Add(new(identity,assumptions.MotorParameters,Array.AsReadOnly(new[]{
                new ReticulospinalMotorContact(source,"reticular-"+source,assumptions.ReceptorCompartment,
                    assumptions.ReceptorKind,assumptions.ReceptorConductanceNs,assumptions.ReceptorDelayMs)}),
                assumptions.InitialVoltageMv,assumptions.SampleMs,assumptions.MaximumStepMs));
            bindings.Add(new(muscle,row.RowIndex,row.SourceRow,source,identity,contact));
            units[side].Add(new(contact,row.Calcium,row.LengthGainAboveOptimal,row.LengthGainBelowOptimal));
        }
        Descending=new(StructureId.ReticularFormation,
            bindings.Take(256).Select(b=>new DescendingPrimaryTarget(b.ReticularSourceIndex,b.Motor.Neuron)),
            bindings.Skip(256).Select(b=>new DescendingPrimaryTarget(b.ReticularSourceIndex,b.Motor.Neuron)));
        MotorBranch=new(session,instancePrefix+"-pool",Array.AsReadOnly(cells.ToArray()),maximumCells:294);
        Muscles=Array.AsReadOnly(initial.Select((value,side)=>new CausalMuscleDefinition(value.MuscleId,value.Geometry,
            Array.AsReadOnly(units[side].ToArray()),value.FiberLengthMeters)).ToArray());
        Bindings=Array.AsReadOnly(bindings.ToArray());
        _initial=Array.AsReadOnly(initial.ToArray());
        CanonicalJson=JsonSerializer.Serialize(new{Version,ParameterSha256,Rows=rows,Initial=_initial,Assumptions=assumptions,
            Mapping="row-major, left then right; source ordinal modulo 256; excess contacts are explicit original-source boutons",
            Bindings,Muscles,DescendingFingerprint=Descending.Fingerprint,MotorBranchFingerprint=MotorBranch.Fingerprint,
            PrescribedPopulationEventsImported=false,AnatomicalRecruitmentCalibrated=false});
        Fingerprint=VestibularProjectionOutbox.Hash(CanonicalJson);
    }
    private readonly IReadOnlyList<Initial> _initial;
    internal void ValidatePassiveEndpoint(MotorMechanicalFrame frame)
    {
        ArgumentNullException.ThrowIfNull(frame);
        if(frame.SessionId!=MotorBranch.Session||frame.Paths.Count!=2||
            frame.Paths.Select(p=>p.MuscleId).Distinct(StringComparer.Ordinal).Count()!=2||
            _initial.Any(i=>frame.PhysicalTimeMs!=i.PhysicalTimeMs||
                frame.Paths.SingleOrDefault(p=>p.MuscleId==i.MuscleId)?.LengthMeters!=i.MusculotendonLengthMeters))
            throw new ArgumentException("Actual native passive endpoint differs from the preserved population initial conditions.");
    }
}

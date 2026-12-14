#nullable enable
using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

internal sealed record NativeFootObservation(long CommandSequence,string StateHash,string ObservationsHash,
    string OriginalPointJson,PlantarStressReceipt Load);
internal sealed record NativeFibrePacket(ObservedAfferentPacket Packet,AfferentIngressReceipt Receipt);
internal sealed record NativeFootInterval(NativeFootObservation Held,NativeFootObservation Next,
    IReadOnlyList<MerkelFibreReceipt> Steps,IReadOnlyList<NativeFibrePacket> Admissions);

// A fixed, isolated eight-fibre sensitivity experiment. Step zero establishes
// identity, the passive endpoint starts the sensory epoch, and the measurement
// at the end of a step can only affect the NEXT interval.
internal sealed class NativePlantarFeedback
{
    internal const string Version="native-plantar-spinal-feedback-v1";
    private const double DelayMs=2.5;
    private static readonly JsonSerializerOptions Points=new(NativeArticulatedBody.Json)
    {
        AllowDuplicateProperties=false,PropertyNameCaseInsensitive=false,
        RespectRequiredConstructorParameters=true,NumberHandling=System.Text.Json.Serialization.JsonNumberHandling.Strict
    };
    private readonly int _owner=Environment.CurrentManagedThreadId,_divisions;
    private readonly NativeArticulatedBody _body;
    private readonly PhysicalSampleClock _clock;
    private readonly AvatarPlantarStressInput _stress;
    private readonly Func<long,string> _read;
    private readonly AvatarMerkelPacketSource[] _fibres;
    private readonly bool _cut;
    private readonly List<MerkelFibreReceipt> _steps=[];
    private readonly List<NativeFibrePacket> _admissions=[];
    private readonly string _inlet;
    private string? _attempted,_failure;
    private ObservedAfferentPacket? _sending;
    private NativeFootObservation? _next;
    private NativeFootObservation _held;
    private bool _bound;
    internal NativeFootObservation Baseline {get;}
    internal NativeFootObservation? Passive {get;private set;}
    internal IReadOnlyList<ConvergentAfferentInput> Inputs {get;}
    internal string Fingerprint {get;}
    internal long CompletedIntervals {get;private set;}
    internal long TotalFibreSteps=>_fibres.Sum(f=>f.CompletedSteps);

    internal NativePlantarFeedback(NativeArticulatedBody body,PhysicalSampleClock clock,string nucleus,
        PlantarStressGeometry geometry,int divisions,bool cut,Func<long,string> read)
    {
        ArgumentNullException.ThrowIfNull(body);ArgumentNullException.ThrowIfNull(clock);
        ArgumentNullException.ThrowIfNull(geometry);ArgumentNullException.ThrowIfNull(read);
        _body=body;_clock=clock;_read=read;_divisions=divisions;_cut=cut;
        _stress=new(clock,geometry);
        var reply=body.ReadAcknowledgedForSensory();
        if(body.Faulted||reply.operation!="hello"||reply.physicsStep!=0||clock.PhysicalEpochMs!=0||
            reply.sessionId!=clock.SessionId.ToString("N")||body.PhysicsStepMs!=clock.PhysicsStepMs||
            string.IsNullOrWhiteSpace(nucleus)||!nucleus.StartsWith("isolated-",StringComparison.Ordinal)||divisions is <1 or >256||
            (divisions&(divisions-1))!=0||clock.PhysicsStepMs/divisions>1)
            throw new ArgumentException("Select the original Unity clock, baseline and a bounded binary division of the physical interval.");
        Baseline=_held=Read(0);
        double start=clock.AtStep(1).NeuralMs,dt=clock.PhysicsStepMs/divisions;
        string target=ReticulospinalCircuit.PlantarRecipient(nucleus);
        _fibres=Baseline.Load.Fields.Select(f=>new AvatarMerkelPacketSource(clock.SessionId,
            StableNeuralIdentity.Create(Version,f.Field.Side,f.Field.Region),f.Field,start,dt,divisions)).ToArray();
        var routes=new ConvergentAfferentIngress(Baseline.Load.Fields.Select((f,i)=>new ConvergentAfferentInput(
            _fibres[i].Source,[new(ObservedPlantarOrigin.CutaneousProjection,target,
                8+2*(int)f.Field.Side+(int)f.Field.Region/2,DelayMs,1f,8f)])));
        _inlet=routes.Fingerprint;
        // Keep the anatomical order of the eight stress fields in the evidence.
        Inputs=Array.AsReadOnly(_fibres.Select(f=>routes.Inputs.Single(i=>i.Source.CellId==f.Source.CellId)).ToArray());
        Fingerprint=VestibularProjectionOutbox.Hash(JsonSerializer.Serialize(new{Version,Body=body.Fingerprint,
            Clock=clock.Fingerprint,Geometry=geometry,Divisions=divisions,Cut=cut,DelayMs,Inputs}));
    }

    private NativeFootObservation Read(long step)
    {
        var reply=_body.ReadAcknowledgedForSensory();
        if(_body.Faulted||reply.physicsStep!=step||reply.physicalTimeMs!=_clock.AtStep(step).PhysicalMs||
            reply.sessionId!=_clock.SessionId.ToString("N")||_body.ObservationSequence>reply.sequence)
            throw new InvalidDataException("Missing original acknowledged foot endpoint.");
        _attempted=_read(step);
        var point=JsonSerializer.Deserialize<PlantarPointEndpoint>(_attempted,Points)
            ??throw new InvalidDataException("Missing foot capture.");
        var load=_stress.PublishAcknowledged(point,step,reply.stateHash,reply.observationsHash,_body.ObservationSequence);
        var observed=new NativeFootObservation(_body.ObservationSequence,reply.stateHash,reply.observationsHash,_attempted,load);
        _attempted=null;
        return observed;
    }

    internal void AcceptPassive(CausalMotorAttachment attachment)
    {
        Healthy();
        if(Passive is not null||attachment.PhysicalClockFingerprint!=_clock.Fingerprint||
            attachment.Frame.BodyFingerprint!=_body.Fingerprint||_body.InitializationEvidenceJson is null||
            attachment.InitializationEvidenceSha256!=VestibularProjectionOutbox.Hash(_body.InitializationEvidenceJson)||
            attachment.NeuralEpochMs!=_fibres[0].Source.EpochMs)
            throw new ArgumentException("One original passive attachment required.");
        try{Passive=_held=Read(1);}
        catch(Exception error){_failure=error.ToString();throw;}
    }

    internal Func<CausalMotorPendingStep,NativeFootInterval> Bind(NativeArticulatedBody body,PhysicalSampleClock clock,
        CausalMotorAttachment attachment,ReticulospinalCircuit circuit)
    {
        Healthy();
        if(_bound||!ReferenceEquals(body,_body)||clock.Fingerprint!=_clock.Fingerprint||Passive is null||
            attachment.NeuralEpochMs!=Passive.Load.AvailableAtMs||_body.CompletedPhysicsStep!=1||
            Passive.StateHash!=body.Last.stateHash||Passive.ObservationsHash!=body.Last.observationsHash)
            throw new ArgumentException("Require these exact original feet at this body's first passive endpoint.");
        var admit=circuit.BindNativeFeet(_inlet);
        _bound=true;
        return actual=>Advance(actual,admit);
    }

    private NativeFootInterval Advance(CausalMotorPendingStep actual,Func<ObservedAfferentPacket,AfferentIngressReceipt> admit)
    {
        Healthy();
        try
        {
            long from=checked(CompletedIntervals+1),to=checked(from+1),first=checked(CompletedIntervals*_divisions);
            if(actual.Before.PhysicsStep!=from||actual.After.PhysicsStep!=to||
                actual.Before.SessionId!=_clock.SessionId||actual.After.SessionId!=_clock.SessionId||
                actual.Before.PhysicalTimeMs!=_clock.AtStep(from).PhysicalMs||actual.After.PhysicalTimeMs!=_clock.AtStep(to).PhysicalMs||
                actual.Before.BodyFingerprint!=_body.Fingerprint||actual.After.BodyFingerprint!=_body.Fingerprint||
                actual.After.LastAppliedEffortId.ToString("N")!=_body.Last.lastAppliedEffortId||
                _held.Load.Step!=from||_held.Load.AvailableAtMs!=_fibres[0].Source.TimeAt(first)||
                _held.Load.UntilMs!=_fibres[0].Source.TimeAt(checked(first+_divisions)))
                throw new InvalidOperationException("Body, effort or plantar clock disagrees with the retained foot interval.");
            // Validate the new measurement before evolving any fibre. The load
            // below still comes exclusively from the preceding endpoint.
            _next=Read(to);
            if(_next.Load.AvailableAtMs!=_held.Load.UntilMs||_next.CommandSequence<=_held.CommandSequence)
                throw new InvalidDataException("Discontinuous foot observations.");
            for(int k=0;k<_divisions;k++)
            for(int i=0;i<_fibres.Length;i++)
            {
                var field=_held.Load.Fields[i];
                var step=_fibres[i].Advance(first+k,_cut?default:field.Pascals);
                _steps.Add(step);
                if(step.StartMs<_held.Load.AvailableAtMs||step.EndMs>_held.Load.UntilMs)
                    throw new InvalidOperationException("Plantar input outlived its observed interval.");
            }
            foreach(var fibre in _fibres)
            {
                _sending=fibre.Seal();
                var receipt=admit(_sending);
                _admissions.Add(new(_sending,receipt));
                if(receipt.SourceCompletedStep!=first+_divisions||receipt.SourceCompletedMs!=_held.Load.UntilMs||
                    receipt.Deliveries.Count!=_sending.Events.Count)
                    throw new InvalidOperationException("Missing original afferent receipt or incorrect completion horizon.");
                fibre.Acknowledge(receipt.PacketFingerprint);
                _sending=null;
            }
            var result=new NativeFootInterval(_held,_next,Array.AsReadOnly(_steps.ToArray()),Array.AsReadOnly(_admissions.ToArray()));
            _held=_next;_next=null;_steps.Clear();_admissions.Clear();CompletedIntervals++;
            return result;
        }
        catch(Exception error){_failure=error.ToString();throw;}
    }

    internal object Capture()=>new{Version,Fingerprint,CompletedIntervals,TotalFibreSteps,Cut=_cut,Divisions=_divisions,
        HeldStep=_held.Load.Step,_held.Load.SourceDigest,Fibres=_fibres.Select(f=>new{f.Source.CellId,f.CompletedSteps,f.EventCount,f.Pending}).ToArray(),
        Failure=_failure,Attempted=_attempted,PartialNext=_next,PartialSteps=_steps.ToArray(),Sending=_sending,Accepted=_admissions.ToArray()};
    private void Healthy()
    {
        if(_owner!=Environment.CurrentManagedThreadId||_failure is not null)
            throw new InvalidOperationException("One owner per foot clock. Preserve failed evidence without replay.");
    }
}

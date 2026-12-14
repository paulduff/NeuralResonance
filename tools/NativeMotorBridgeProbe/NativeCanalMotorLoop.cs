#nullable enable
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

internal sealed record NativeCanalSensoryStep(Guid CellId,object Original,AvatarAfferentDynamicsState State);
internal sealed record NativeCanalMotorFrame(long Sequence,string CanonicalJson,string Sha256,bool IntervalComplete);
internal sealed record NativeCanalMotorStatus(bool Initialized,long CompletedIntervals,NativeCanalMotorFrame? Pending,
    string? Failure,string RetainedEvidenceJson);

// Composes real owners; no synthetic sensory event, motor spike or force. The
// supplied anatomical/physiological choices still require separate qualification.
// This is an isolated serial bridge, not a live host selection or restart journal.
internal sealed class NativeCanalMotorLoop
{
    internal const string Version="native-canal-recurrent-motor-loop-v1";
    internal const string MixedVersion="native-mixed-vestibular-recurrent-motor-loop-v1";
    internal const int MaximumSensoryStepsPerFrame=1024;
    private readonly bool _canalOnly;
    private string EvidenceVersion => _canalOnly ? Version : MixedVersion;
    private static readonly JsonSerializerOptions Json=new(){NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals};
    private readonly NativeArticulatedBody _native;
    private readonly NativeFeedbackKeepalive? _keepalive;
    private readonly NativeArticulatedHeadInput _head;
    private readonly NativePlantarFeedback? _feet;
    private readonly Func<CausalMotorPendingStep,NativeFootInterval>? _advanceFeet;
    private NativeFootInterval? _footInterval;
    private readonly VestibularConvergenceConnection _sensory;
    private readonly VestibularNucleusProjection _projection;
    private readonly RecurrentMotorBodyConnection _motor;
    private readonly PhysicalSampleClock _clock;
    private readonly OwnedVestibularAfferentSource[] _sources;
    private readonly Dictionary<Guid,string> _sensorIds;
    private readonly Dictionary<Guid,long> _targets=[];
    private readonly CausalMotorAttachment _attachment;
    private readonly int _owner=Environment.CurrentManagedThreadId,_stepsPerFibre;
    private readonly List<NativeCanalSensoryStep> _sensorySteps=[];
    private bool _initialized,_drainingMotor,_finalSensoryChunk;
    private long _sequence,_intervals;
    private CausalMotorPendingStep? _physical;
    private ArticulatedHeadFrame _observed;
    private IReadOnlyList<object>? _mechanics;
    private CanalConvergenceFrame? _originalNucleus;
    private VestibularProjectionFrame? _projected;
    private IReadOnlyList<VestibularProjectionReceipt>? _receipts;
    private RecurrentMotorBodyFrame? _motorFrame;
    private NativeCanalMotorFrame? _pending;
    private string? _failure,_lastReleased;
    internal string Fingerprint { get; }

    internal NativeCanalMotorLoop(NativeArticulatedBody body,NativeArticulatedHeadInput head,
        CausalMotorAttachment attachment,CanalConvergenceConnection sensory,ReticulospinalCircuit circuit,
        string hemisphere,IEnumerable<CausalMuscleDefinition> muscles,int muscleSubsteps,int sensoryStepsPerFibre=512,NativeFeedbackKeepalive? keepalive=null,
        NativePlantarFeedback? feet=null)
        : this(body,head,attachment,(sensory??throw new ArgumentNullException(nameof(sensory))).Connection,
            circuit,hemisphere,muscles,muscleSubsteps,sensoryStepsPerFibre,keepalive,feet) { }

    internal NativeCanalMotorLoop(NativeArticulatedBody body,NativeArticulatedHeadInput head,
        CausalMotorAttachment attachment,VestibularConvergenceConnection sensory,ReticulospinalCircuit circuit,
        string hemisphere,IEnumerable<CausalMuscleDefinition> muscles,int muscleSubsteps,int sensoryStepsPerFibre=512,NativeFeedbackKeepalive? keepalive=null,
        NativePlantarFeedback? feet=null)
    {
        ArgumentNullException.ThrowIfNull(body);ArgumentNullException.ThrowIfNull(head);ArgumentNullException.ThrowIfNull(attachment);
        ArgumentNullException.ThrowIfNull(sensory);ArgumentNullException.ThrowIfNull(circuit);ArgumentNullException.ThrowIfNull(muscles);
        _native=body;_head=head;_attachment=attachment;_sensory=sensory;_clock=sensory.PhysicalClock;
        _canalOnly=sensory.Version==CanalConvergenceConnection.Version;
        _keepalive=keepalive;
        if(keepalive is not null&&(!keepalive.Owns(body,head,_clock)||keepalive.Failure is not null))
            throw new ArgumentException("Keepalive must belong to the same original body/head/clock owners.");
        _sources=sensory.OwnedSources.ToArray();_observed=head.Last??throw new ArgumentException("Retain both original native baseline and passive endpoint.");
        var current=body.Last;var receiving=sensory.Capture();
        if(sensory.TimePolicy!=CanalReceiverTimePolicy.ObservedHeadEndpoint||!head.Owns(body,_clock)||head.Failure is not null||body.Faulted||
            attachment.PhysicalClockFingerprint!=_clock.Fingerprint||attachment.Frame.BodyFingerprint!=body.Fingerprint||
            attachment.Frame.PhysicsStep!=body.CompletedPhysicsStep||_observed.PhysicsStep!=body.CompletedPhysicsStep||
            _observed.BodyStateSha256!=current.stateHash||_observed.ObservationsSha256!=current.observationsHash||
            _observed.NeuralMs!=attachment.NeuralEpochMs||receiving.ReceiverThroughMs!=attachment.NeuralEpochMs||
            receiving.ReceiverTicks!=0||receiving.Pending is not null||receiving.Failure is not null||
            _sources.Length is <2 or >256||sensoryStepsPerFibre<=0||sensoryStepsPerFibre>MaximumSensoryStepsPerFrame)
            throw new ArgumentException("Join fresh original owners at the same actual passive body endpoint and observed-head policy.");
        _stepsPerFibre=Math.Min(sensoryStepsPerFibre,MaximumSensoryStepsPerFrame/_sources.Length);
        _sensorIds=[];
        foreach(var source in _sources)
        {
            var state=source.Capture();var original=state.Skull;
            if(source.Clock.PhysicalClock.Fingerprint!=_clock.Fingerprint||source.Clock.SourceEpochMs!=attachment.NeuralEpochMs||
                state.CompletedSteps!=0||state.AcknowledgedSteps!=0||state.PendingPacket is not null||state.Failed||state.HasPendingInterval||
                original is null||_stepsPerFibre>source.MaximumPacketSteps||
                !_observed.Samples.Any(s=>s.Kinematics==original))
                throw new ArgumentException("Every original peripheral cell must retain this body's actual first acceleration observation, clock and packet capacity.");
            _sensorIds.Add(source.Source.CellId,_observed.Samples.Single(s=>s.Kinematics==original).SensorId);
        }
        _projection=new(sensory,sensory.Instance,hemisphere,sensory.ReceiverStepMs,circuit.InputRoutes,circuit.InputRecipients);
        if(_projection.Fingerprint!=circuit.InputFingerprint)
            throw new ArgumentException("The actual sensory nucleus must be the declared original source of this recurrent circuit.");
        if(circuit.HasPlantarInputs!=(feet is not null))
            throw new ArgumentException("The actual foot stream and spinal anatomy must be selected together.");
        _feet=feet;
        _advanceFeet=feet?.Bind(body,_clock,attachment,circuit);
        _motor=new(circuit,_clock,body,muscles,muscleSubsteps,attachment);
        Fingerprint=VestibularProjectionOutbox.Hash(Serialize(new{Version=EvidenceVersion,Native=body.Fingerprint,Head=head.Fingerprint,
            Attachment=attachment.Fingerprint,Sensory=sensory.Fingerprint,Projection=_projection.Fingerprint,
            Motor=_motor.Fingerprint,StepsPerFibre=_stepsPerFibre,MaximumSensoryStepsPerFrame,
            Sensors=_sensorIds.OrderBy(p=>p.Key).ToArray()}));
        if(keepalive is not null)Fingerprint=VestibularProjectionOutbox.Hash(Serialize(new{OriginalLoop=Fingerprint,Keepalive=keepalive.Fingerprint}));
        if(feet is not null)Fingerprint=VestibularProjectionOutbox.Hash(Serialize(new{OriginalLoop=Fingerprint,Feet=feet.Fingerprint}));
    }

    internal void InitializePaused()
    {
        Healthy();if(_initialized)throw new InvalidOperationException("The original loop is already initialized; no reset.");
        try
        {
            _sensory.VerifyOwnership();
            _native.Bind(_motor.PlantFingerprint);var actual=_motor.CaptureInitial();
            var ordered=actual with{Paths=Array.AsReadOnly(actual.Paths.OrderBy(p=>p.MuscleId,StringComparer.Ordinal).ToArray())};
            if(Serialize(ordered)!=Serialize(_attachment.Frame)||!ReferenceEquals(_observed,_head.ReadAcknowledgedEndpoint()))
                throw new InvalidOperationException("Binding changed the original passive geometry or head observation.");
            _initialized=true;
        }
        catch(Exception error){Fault(error);throw;}
    }
    internal void Resume(){Healthy();if(!_initialized)throw new InvalidOperationException("Initialize the original paused loop first.");_motor.Resume();}
    internal void Pause(){Owner();_motor.Pause();}

    internal NativeCanalMotorFrame PublishNext()
    {
        Healthy();if(_pending is not null)return _pending;
        using(NativeFeedbackCost.Enter(FeedbackPhase.StatusRead))
            if(!_initialized||!_motor.Capture().Body.Running)throw new InvalidOperationException("The initialized world must be explicitly resumed.");
        try
        {
            _keepalive?.InspectIfDue();
            if(_physical is null)BeginPhysicalInterval();
            if(!_drainingMotor)
            {
                if(_sensory.Capture().Pending is not null||_projection.Capture().Outgoing.Pending is not null)
                    throw new InvalidOperationException("Another owner changed the source handoff.");
                foreach(var source in _sources)
                {
                    var state=source.Capture();long end=Math.Min(_targets[source.Source.CellId],checked(state.CompletedSteps+_stepsPerFibre));
                    if(state.CompletedSteps!=state.AcknowledgedSteps||state.CompletedSteps>_targets[source.Source.CellId])
                        throw new InvalidOperationException("Peripheral progress escaped the current original physical interval.");
                    for(long step=state.CompletedSteps;step<end;step++)
                    {
                        _keepalive?.InspectIfDue();
                        OwnedVestibularAfferentStep actual;
                        using(NativeFeedbackCost.Enter(FeedbackPhase.VestibularAdvance))
                            actual=_sensory.AdvanceNext(source.Source.CellId,step);
                        using(NativeFeedbackCost.Enter(FeedbackPhase.SensorySnapshot))
                            _sensorySteps.Add(new(source.Source.CellId,actual.Original,source.Capture().Neuronal));
                        _keepalive?.InspectIfDue();
                    }
                }
                _finalSensoryChunk=_sources.All(s=>s.Capture().CompletedSteps==_targets[s.Source.CellId]);
                using(NativeFeedbackCost.Enter(FeedbackPhase.NucleusAndRouting))
                    _projected=_projection.PublishCompleted();
                using(NativeFeedbackCost.Enter(FeedbackPhase.StatusRead))_originalNucleus=_sensory.Capture().Pending!;
                _keepalive?.InspectIfDue();
                using(NativeFeedbackCost.Enter(FeedbackPhase.DescendingAdmission))
                {
                    _receipts=_motor.AdmitSource(_projected);
                    foreach(var receipt in _receipts)_projection.Accept(receipt);
                    _projection.ReleaseSource(_projected.Sha256);_drainingMotor=true;
                }
            }
            _keepalive?.InspectIfDue();
            _motorFrame=_motor.PublishCompleted(closeBodyInterval:_finalSensoryChunk);
            _keepalive?.InspectIfDue();
            bool complete=!_motorFrame.MoreKnownWork&&_finalSensoryChunk;
            if(complete)
            {
                if(_motorFrame.Outcome!=CausalMotorAdvance.Advanced||_motorFrame.ClosedStep is null||
                    _motorFrame.ClosedStep.After.PhysicsStep!=_physical!.After.PhysicsStep||
                    _feet is not null&&_feet.CompletedIntervals!=_intervals+1||
                    _sources.Any(s=>s.Capture().AcknowledgedSteps!=_targets[s.Source.CellId]||s.Capture().HasPendingInterval))
                    throw new InvalidOperationException("Full original sensory progress did not close this body interval; do not invent missing motor completeness.");
            }
            else if(!_finalSensoryChunk&&_motorFrame.ClosedStep is not null)
                throw new InvalidOperationException("Body closure preceded completion of its original peripheral interval.");
            using(NativeFeedbackCost.Enter(FeedbackPhase.Evidence))
            {
                string json=EvidenceJson(complete);
                return _pending=new(checked(++_sequence),json,VestibularProjectionOutbox.Hash(json),complete);
            }
        }
        catch(Exception error){Fault(error);throw;}
    }
    private void BeginPhysicalInterval()
    {
        _sensory.VerifyOwnership();
        var prior=_sensory.Capture();
        if(prior.Pending is not null||prior.Sources.Any(s=>s.CompletedSteps!=s.AcknowledgedSteps||s.Actual.HasPendingInterval))
            throw new InvalidOperationException("Finish every original peripheral interval before another physical step.");
        using(NativeFeedbackCost.Enter(FeedbackPhase.BodyAdvance))
        {
            var advance=_motor.AdvanceBody();_physical=advance.Step;
            if(advance.Outcome!=CausalBodyAdvance.Advanced||_physical is null)
                throw new InvalidOperationException("Exactly one new actual physical interval is required.");
        }
        using(NativeFeedbackCost.Enter(FeedbackPhase.HeadInput))_observed=_head.ReadAcknowledgedEndpoint();
        if(_observed.PhysicsStep!=_physical.After.PhysicsStep||_observed.PhysicalMs!=_physical.After.PhysicalTimeMs)
            throw new InvalidOperationException("Head observation does not belong to the actual acknowledged physical endpoint.");
        // The current physical step has been acknowledged. Hand off the
        // previous foot load once, before admitting the first nucleus packet.
        if(_advanceFeet is not null)
            using(NativeFeedbackCost.Enter(FeedbackPhase.FootInput))_footInterval=_advanceFeet(_physical);
        using(NativeFeedbackCost.Enter(FeedbackPhase.VestibularMechanics))
            _mechanics=_sensory.ConsumeHeads(_sources.ToDictionary(s=>s.Source.CellId,
                s=>_observed.Samples.Single(h=>h.SensorId==_sensorIds[s.Source.CellId]).Observation));
        _targets.Clear();
        foreach(var source in _sources)_targets.Add(source.Source.CellId,checked(source.Capture().CompletedSteps+source.Clock.SourceStepsPerInterval));
        _finalSensoryChunk=false;
    }
    internal void Acknowledge(string sha256)
    {
        Healthy();if(_pending is null&&_lastReleased is not null&&sha256==_lastReleased)return;
        if(_pending is null||_pending.Sha256!=sha256||_motorFrame is null)
            throw new ArgumentException("Acknowledge the exact original retained feedback frame.");
        try{_motor.Acknowledge(_motorFrame.Sha256);}
        catch(Exception error){Fault(error);throw;}
        _drainingMotor=_motorFrame.MoreKnownWork;
        if(_pending.IntervalComplete){_intervals++;_physical=null;_targets.Clear();_mechanics=null;}
        // Original foot samples and admissions ship in the first retained
        // publication only. Subsequent chunks keep their digest and progress.
        _footInterval=null;
        _lastReleased=sha256;_pending=null;_sensorySteps.Clear();_originalNucleus=null;_projected=null;_receipts=null;_motorFrame=null;
    }
    internal IReadOnlyDictionary<string,DynamicMuscleSnapshot> CaptureMuscles()
    {Owner();return _motor.CaptureMuscles();}
    internal NativeCanalMotorStatus Capture()
    {Owner();return new(_initialized,_intervals,_pending,_failure,EvidenceJson(null));}
    private string EvidenceJson(bool? complete)
    {
        var original=new{Version=EvidenceVersion,Fingerprint,Initialized=_initialized,CompletedIntervals=_intervals,
        PhysicalStep=_physical,ObservedHead=_observed,MechanicalInputs=_mechanics,Targets=_targets,SensorySteps=_sensorySteps,
        OriginalNucleus=_originalNucleus,Projected=_projected,ActualSourceReceipts=_receipts,MotorFrame=_motorFrame,
        IntervalComplete=complete,NativeReplyJson=JsonSerializer.Serialize(_native.Last,NativeArticulatedBody.Json),
        SensoryState=SensoryEvidence(),ProjectionState=ProjectionEvidence(),MotorState=_motor.Capture(),Failure=_failure};
        if(_feet is null)return Serialize(original);
        return Serialize(new{Version=NativePlantarFeedback.Version,Fingerprint,Feedback=original,
            PlantarState=_feet.Capture(),PlantarInterval=_footInterval});
    }

    // Keep each original typed receipt. The legacy packet reader requires the
    // exact canal-only shape, while the mixed schema also identifies otoliths.
    private object SensoryEvidence()
    {
        var state=_sensory.Capture();
        return _canalOnly ? CanalConvergenceConnection.AsCanalStatus(state) : state;
    }
    private object ProjectionEvidence()
    {
        var state=_projection.Capture();
        return _canalOnly ? state.AsCanalStatus() : state;
    }
    private void Fault(Exception error){_failure=error.ToString();_motor.Pause();}
    private void Owner(){if(Environment.CurrentManagedThreadId!=_owner)throw new InvalidOperationException("One thread owns the original native feedback loop.");}
    private void Healthy(){Owner();if(_failure is not null)throw new InvalidOperationException("Preserve the failed native feedback prefix; no reset or replay.");}
    private static string Serialize(object value)=>JsonSerializer.Serialize(value,Json);
}

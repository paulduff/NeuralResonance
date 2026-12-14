#nullable enable
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

internal sealed record RecurrentMotorBodyReceipt(MotorAxonBatch Original,MotorAxonAcknowledgement Actual);
internal sealed record RecurrentMotorBodyFrame(long Sequence,string CanonicalJson,string Sha256,
    CausalMotorAdvance Outcome,CausalMotorStep? ClosedStep,bool MoreKnownWork,bool CloseBodyIntervalRequested);
internal sealed record RecurrentMotorBodyStatus(CausalMotorPlantState Body,CausalMotorPendingStep? PhysicalStep,
    RecurrentMotorBodyFrame? Pending,string? Failure,string RetainedEvidenceJson);

// Joins existing owners. This creates no spike, force, target angle or missing
// source interval. Actual body observations must still drive the upstream owner.
internal sealed class RecurrentMotorBodyConnection
{
    internal const string Version="owned-recurrent-motor-body-connection-v2";
    private const int MaximumFramesPerPublication=128;
    private static readonly JsonSerializerOptions Json=new(){NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals};
    private readonly ReticulospinalCircuit _circuit;
    private readonly DescendingMotorPool _motor;
    private readonly AvatarCausalMotorPlant _plant;
    private readonly MotorAxonClock _motorClock;
    private readonly List<ReticulospinalFrame> _neuronal=[];
    private readonly List<DescendingMotorFrame> _motorFrames=[];
    private readonly List<RecurrentMotorBodyReceipt> _bodyReceipts=[];
    private readonly int _owner=Environment.CurrentManagedThreadId;
    private VestibularProjectionFrame? _input,_lastInput;
    private IReadOnlyList<VestibularProjectionReceipt>? _sourceReceipts,_lastReceipts;
    private RecurrentMotorBodyFrame? _pending;
    private bool _circuitMore;
    private long _sequence;
    private string? _failure,_lastReleased;
    internal string Fingerprint { get; }
    internal string PlantFingerprint=>_plant.Fingerprint;

    internal RecurrentMotorBodyConnection(ReticulospinalCircuit circuit,PhysicalSampleClock clock,
        IAvatarMotorMechanicalBody body,IEnumerable<CausalMuscleDefinition> definitions,int muscleSubsteps,
        CausalMotorAttachment? attachment=null)
    {
        ArgumentNullException.ThrowIfNull(circuit);ArgumentNullException.ThrowIfNull(clock);
        ArgumentNullException.ThrowIfNull(body);ArgumentNullException.ThrowIfNull(definitions);
        _circuit=circuit;_motor=circuit.Motor??throw new ArgumentException("Declare actual detailed motor cells before connecting a body.");
        var copied=definitions.Select(d=>d is null||d.Units is null?throw new ArgumentException("Missing muscle definition."):
            d with{Units=Array.AsReadOnly(d.Units.ToArray())}).ToArray();
        _plant=new(clock,body,copied,muscleSubsteps,schedule:CausalMotorSchedule.BodyThenMotor,attachment:attachment);
        var anatomy=new MotorAxonAnatomy(copied.SelectMany(d=>d.Units).Select(u=>u.Contact));
        _motorClock=new(clock.SessionId,attachment?.NeuralEpochMs??clock.NeuralEpochMs,
            attachment?.Frame.PhysicalTimeMs??clock.PhysicalEpochMs);
        var prior=circuit.Capture();
        using var priorEvidence=JsonDocument.Parse(prior.RetainedEvidenceJson);
        if(priorEvidence.RootElement.GetProperty("Input").ValueKind!=JsonValueKind.Null||prior.Pending is not null||prior.Failure is not null||_motor.HasCompletedWork||
            prior.Reticular.CompletedThroughMs!=_motorClock.NeuralEpochMs||prior.Spinal.CompletedThroughMs!=_motorClock.NeuralEpochMs||
            !anatomy.Contacts.Select(c=>c.SourceInstanceKey).ToHashSet(StringComparer.Ordinal)
                .SetEquals(_motor.OutputIdentities.Select(c=>c.Instance)))
            throw new ArgumentException("Connect one fresh complete circuit and its actual motor units before any neuronal interval.");
        // Attach only to the original unevolved motor cells. The existing owner
        // rejects missing/renamed axons and changed epochs before binding lanes.
        _motor.AttachMotorOutput(anatomy,_motorClock);
        Fingerprint=Hash(Serialize(new{Version,Circuit=circuit.Fingerprint,Motor=_motor.Fingerprint,
            Plant=_plant.Fingerprint,Clock=_motorClock,Anatomy=anatomy.Fingerprint,MaximumFramesPerPublication}));
    }
    internal MotorMechanicalFrame CaptureInitial(){Healthy();return _plant.CaptureInitial();}
    internal IReadOnlyDictionary<string,DynamicMuscleSnapshot> CaptureMuscles(){Owner();return _plant.CaptureMuscles();}
    internal void Resume(){Healthy();_plant.Resume();}
    internal void Pause(){Owner();_plant.Pause();}

    internal (CausalBodyAdvance Outcome,CausalMotorPendingStep? Step) AdvanceBody()
    {
        Healthy();
        if(_pending is not null||_input is not null)throw new InvalidOperationException("Retain and acknowledge original neuronal/body evidence before another physical step.");
        try{return _plant.TryAdvanceBody();}
        catch(Exception error){Fault(error);throw;}
    }
    internal IReadOnlyList<VestibularProjectionReceipt> AdmitSource(VestibularProjectionFrame frame)
    {
        Healthy();ArgumentNullException.ThrowIfNull(frame);
        var copy=frame with{Packets=Array.AsReadOnly(frame.Packets.ToArray())};
        if(_lastInput is not null&&Serialize(copy)==Serialize(_lastInput))return _lastReceipts!;
        if(_pending is not null||_input is not null)throw new InvalidOperationException("Acknowledge retained output before new source input.");
        var observed=_plant.PendingStep??throw new InvalidOperationException("The actual physical endpoint must exist before its sensory interval.");
        if(!_plant.State.Running||!double.IsFinite(copy.CompletedThroughMs)||
            _motorClock.ToBodyMs(copy.CompletedThroughMs)>observed.After.PhysicalTimeMs)
            throw new ArgumentException("Upstream evidence cannot run ahead of the actual observed body or advance a paused world.");
        _input=copy;
        try
        {
            _sourceReceipts=_circuit.AdmitSource(copy);_circuitMore=true;
            _lastInput=copy;return _lastReceipts=_sourceReceipts;
        }
        catch(Exception error){Fault(error);throw;}
    }
    internal RecurrentMotorBodyFrame PublishCompleted(bool closeBodyInterval=true)
    {
        Healthy();if(_pending is not null)
        {
            if(_pending.CloseBodyIntervalRequested!=closeBodyInterval)
                throw new InvalidOperationException("Acknowledge the retained publication before changing its body-closure request.");
            return _pending;
        }
        if(_input is null||!_plant.State.Running||_plant.PendingStep is null)
            throw new InvalidOperationException("Require owned upstream evidence and one real pending physical interval.");
        try
        {
            int frames=0;
            while(frames<MaximumFramesPerPublication)
            {
                // Drain actual motor work before advancing a circuit whose
                // motor recipient could otherwise be blocked by its own output.
                if(_motor.HasCompletedWork)
                {
                    DescendingMotorFrame original;
                    using(NativeFeedbackCost.Enter(FeedbackPhase.MotorPool))original=_motor.PublishCompleted();
                    using var transfer=NativeFeedbackCost.Enter(FeedbackPhase.MotorTransport);
                    _motorFrames.Add(original);frames++;
                    foreach(var batch in original.MotorBatches)
                    {
                        var receipt=_plant.Accept(batch);
                        _bodyReceipts.Add(new(batch,receipt)); // retain a real accepted prefix on failure
                        _motor.AcceptBodyReceipt(receipt);
                    }
                    _motor.Acknowledge(original.Sha256);continue;
                }
                if(!_circuitMore)break;
                using var recurrent=NativeFeedbackCost.Enter(FeedbackPhase.RecurrentAndRouting);
                var neuronal=_circuit.PublishCompleted();_neuronal.Add(neuronal);frames++;
                _circuitMore=neuronal.MoreKnownWork;_circuit.Acknowledge(neuronal.Sha256);
            }
            bool more=_circuitMore||_motor.HasCompletedWork;
            var closed=(CausalMotorAdvance.WaitingForNeuronalCompleteness,(CausalMotorStep?)null);
            if(!more&&closeBodyInterval)
                using(NativeFeedbackCost.Enter(FeedbackPhase.MuscleClosure))closed=_plant.TryCompleteMotorInterval();
            using var archive=NativeFeedbackCost.Enter(FeedbackPhase.Evidence);
            string evidence=EvidenceJson(closed.Item1,closed.Item2,more,closeBodyInterval);
            return _pending=new(checked(++_sequence),evidence,Hash(evidence),closed.Item1,closed.Item2,more,closeBodyInterval);
        }
        catch(Exception error){Fault(error);throw;}
    }
    internal void Acknowledge(string frameSha256)
    {
        Healthy();if(_pending is null&&_lastReleased is not null&&frameSha256==_lastReleased)return;
        if(_pending is null||_pending.Sha256!=frameSha256)throw new ArgumentException("Acknowledge the exact retained brain/body frame.");
        bool more=_pending.MoreKnownWork;_lastReleased=frameSha256;_pending=null;
        _neuronal.Clear();_motorFrames.Clear();_bodyReceipts.Clear();
        if(!more){_input=null;_sourceReceipts=null;}
    }
    internal RecurrentMotorBodyStatus Capture()
    {Owner();return new(_plant.State,_plant.PendingStep,_pending,_failure,EvidenceJson(null,null,null));}
    private string EvidenceJson(CausalMotorAdvance? outcome,CausalMotorStep? closed,bool? more,bool? closeBodyInterval=null)=>Serialize(new{
        Version,Fingerprint,Input=_input,SourceReceipts=_sourceReceipts,NeuronalFrames=_neuronal,MotorFrames=_motorFrames,
        BodyReceipts=_bodyReceipts,Body=_plant.State,PhysicalStep=_plant.PendingStep,ClosedStep=closed,Outcome=outcome,
        MoreKnownWork=more,CloseBodyIntervalRequested=closeBodyInterval,MotorState=_motor.Capture(),CircuitState=_circuit.Capture(),Failure=_failure});
    private void Fault(Exception error){_failure=error.ToString();_plant.Pause();}
    private void Owner(){if(Environment.CurrentManagedThreadId!=_owner)throw new InvalidOperationException("The original brain/body connection has one thread owner.");}
    private void Healthy(){Owner();if(_failure is not null)throw new InvalidOperationException("Preserve the failed brain/body prefix; no reset or replay.");}
    private static string Serialize(object value)=>JsonSerializer.Serialize(value,Json);
    private static string Hash(string value)=>VestibularProjectionOutbox.Hash(value);
}

using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;

namespace NRE.SimAvatar;

public sealed record AvatarOtolithHeadReceipt(AvatarSkullKinematicReceipt Skull, AvatarVestibularBundleReceipt Bundle);
public sealed record AvatarOtolithAfferentReceipt(string MechanicalIntervalFingerprint,
    AvatarCanalAfferentTime Start, AvatarCanalAfferentTime End, double HeldDisplacementNanometers,
    AvatarAfferentObservationReceipt Observation);
public sealed record AvatarOtolithAfferentFailure(long StartingStep, long AcceptedNeuronalSteps, string Reason);
public sealed record AvatarOtolithAfferentState(string Fingerprint, string ClockFingerprint,
    long CompletedSteps, long AcknowledgedSteps, int UnacknowledgedEvents,
    ObservedAfferentPacket? PendingPacket, AvatarOtolithHeadReceipt Head, AvatarSkullKinematicReceipt ActualSkull,
    AvatarOtolithAfferentReceipt? LastReceipt, AvatarVestibularBundleState Mechanical,
    AvatarAfferentDynamicsState Neuronal, AvatarAfferentObserverState Observer,
    AvatarOtolithAfferentFailure? Failure);

// Composes the existing measured-head, reduced otolith and joint sensory-cell
// mechanisms. Projection coefficients must be supplied with their provenance;
// there is no default physiological gain, firing-rate encoder or injected event.
// The historical canal clock is reused only for its checked integer subdivision:
// its FirstAngularStep is also the first available head-acceleration endpoint.
public sealed class AvatarOtolithAfferentInput
{
    public const string Version = "measured-head-otolith-observed-afferent-v1";
    private readonly int _owner = Environment.CurrentManagedThreadId;
    private readonly AvatarSkullKinematics _skull;
    private readonly AvatarVestibularBundleInput _mechanics;
    private readonly AvatarVestibularAfferentDynamics _model;
    private readonly AvatarAfferentEventObserver _observer;
    private readonly AvatarAfferentPacketSource _packets;
    private readonly string _modelFingerprint;
    private AvatarOtolithHeadReceipt _head;
    private AvatarVestibularBundleInterval? _interval;
    private AvatarOtolithAfferentReceipt? _receipt;
    private AvatarOtolithAfferentFailure? _failure;
    private ObservedAfferentPacket? _sealed;
    private string? _lastAcknowledged;
    private long _step, _acknowledged;
    private int _events;
    public string Fingerprint { get; }
    public AvatarCanalAfferentClock Clock { get; }
    public int MaximumPacketSteps { get; }
    public ObservedAfferentSource Source => _packets.Source;

    public AvatarOtolithAfferentInput(AvatarCanalAfferentClock clock,
        AvatarVestibularBundleProjection projection, AvatarVestibularAfferentDynamics model,
        AvatarAfferentObservationSite site, AvatarSkullObservation baseline,
        AvatarSkullObservation firstEndpoint, int maximumPacketSteps)
    {
        ArgumentNullException.ThrowIfNull(clock); ArgumentNullException.ThrowIfNull(projection);
        ArgumentNullException.ThrowIfNull(model); ArgumentNullException.ThrowIfNull(site);
        ArgumentNullException.ThrowIfNull(baseline); ArgumentNullException.ThrowIfNull(firstEndpoint);
        projection.Validate();
        if (projection.Receptor != AvatarVestibularBundleReceptor.Otolith)
            throw new ArgumentException("Declare an otolith projection; canal coefficients are not gravity coefficients.");
        if (maximumPacketSteps < 1 || maximumPacketSteps > ObservedAfferentPacket.MaximumSteps)
            throw new ArgumentOutOfRangeException(nameof(maximumPacketSteps));
        var n = model.Capture();
        if (n.CompletedSteps != 0 || n.Failure is not null || n.CellId != projection.HairCellId ||
            n.SessionId != clock.PhysicalClock.SessionId || n.EpochMs != clock.SourceEpochMs ||
            n.Settings.StepMs != clock.SourceStepMs || baseline.PhysicsStep != clock.PhysicalClock.InitialPhysicsStep ||
            firstEndpoint.PhysicsStep != clock.FirstAngularStep)
            throw new ArgumentException("Retain the fresh sensory state and both original initial head endpoints on the declared clock.");
        Clock = clock; MaximumPacketSteps = maximumPacketSteps; _model = model; _modelFingerprint = n.Fingerprint;
        _skull = new(clock.PhysicalClock, baseline.HeadBodyId, baseline.SensorId, baseline.LocalPointMeters);
        _mechanics = new(clock.PhysicalClock, projection, clock.FirstAngularStep);
        _skull.Consume(baseline);
        var skull = _skull.Consume(firstEndpoint);
        _head = new(skull, _mechanics.Consume(skull.VestibularInput ??
            throw new ArgumentException("The first acceleration requires both measured head endpoints.")));
        _observer = new(model, site); _packets = new(_observer, maximumPacketSteps);
        clock.ValidateSource(_packets.Source);
        Fingerprint = CleftNumbers.Fingerprint(new { Version, Clock = clock.Fingerprint,
            Skull = _skull.Fingerprint, Mechanics = _mechanics.Fingerprint, Source = _packets.Source, maximumPacketSteps,
            Forcing = "previous completed endpoint projection held over the next physical interval and every contained sensory step",
            Initialization = "first observed gravito-inertial vector; supplied full sensory state unchanged; no settling or retrospective steps",
            Acknowledgement = "retain each physical interval until all original quiet/firing packets are acknowledged" });
    }

    public AvatarOtolithAfferentState Capture()
    {
        RequireOwner();
        return new(Fingerprint, Clock.Fingerprint, _step, _acknowledged, _events, _sealed,
            _head, _skull.Capture()!, _receipt, _mechanics.Capture(), _model.Capture(), _observer.Capture(), _failure);
    }

    public AvatarOtolithHeadReceipt ConsumeHead(AvatarSkullObservation observation)
    {
        Healthy(); EnsureOwnership(); ArgumentNullException.ThrowIfNull(observation);
        if ((_interval is not null || _sealed is not null) && observation.PhysicsStep != _head.Skull.PhysicsStep)
            throw new InvalidOperationException("Deliver and acknowledge the current sensory interval before another head endpoint.");
        var before = _skull.Capture();
        try
        {
            var skull = _skull.Consume(observation);
            if (ReferenceEquals(skull, before)) return _head;
            var bundle = _mechanics.Consume(skull.VestibularInput ??
                throw new InvalidOperationException("Accepted head endpoint has no acceleration observation."));
            _head = new(skull, bundle); _interval = bundle.CompletedInterval;
            if (_interval is null || _step % Clock.SourceStepsPerInterval != 0 ||
                _interval.StartSample.Input.PhysicsStep != checked(Clock.FirstAngularStep + _step / Clock.SourceStepsPerInterval) ||
                _interval.EndSample.Input.PhysicsStep != checked(_interval.StartSample.Input.PhysicsStep + 1))
                throw new InvalidOperationException("The observed physical interval does not continue the original sensory clock.");
            return _head;
        }
        catch (Exception error)
        {
            if (_skull.Faulted || !ReferenceEquals(before, _skull.Capture()) || _mechanics.Capture().Failure is not null)
                Fail(error);
            throw;
        }
    }

    public AvatarOtolithAfferentReceipt AdvanceNext(long expectedStartingStep)
    {
        Healthy(); EnsureOwnership();
        if (_sealed is not null) throw new InvalidOperationException("Acknowledge the sealed sensory packet before advancing.");
        if (_receipt is not null && expectedStartingStep == _receipt.Observation.StartingStep && _step > _acknowledged)
            return _receipt;
        if (expectedStartingStep != _step) throw new ArgumentException("Require contiguous original sensory steps.");
        if (_interval is null) throw new InvalidOperationException("No completed physical input interval is available.");
        if (_step - _acknowledged >= MaximumPacketSteps || _events >= ObservedAfferentPacket.MaximumEvents)
            throw new InvalidOperationException("Seal and acknowledge the full sensory outbox before advancing.");
        long first = checked((_interval.StartSample.Input.PhysicsStep - Clock.FirstAngularStep) * Clock.SourceStepsPerInterval);
        long last = checked(first + Clock.SourceStepsPerInterval);
        if (_step < first || _step >= last) throw new InvalidOperationException("Do not evolve beyond the available physical interval.");
        var start = Clock.At(_step); var end = Clock.At(checked(_step + 1));
        double displacement = _interval.HeldDisplacementNanometers;
        try
        {
            var observed = _packets.AdvanceNext(_step, displacement);
            if (observed.Interval.StartMs != start.SourceNeuralMs || observed.Interval.EndMs != end.SourceNeuralMs)
                throw new InvalidOperationException("Original sensory timestamps changed during advancement.");
            _step = observed.CompletedStep; if (observed.Event is not null) _events++;
            return _receipt = new(_interval.Fingerprint, start, end, displacement, observed);
        }
        catch (Exception error) { Fail(error); throw; }
    }

    public ObservedAfferentPacket Seal()
    {
        RequireOwner();
        if (_sealed is not null) return _sealed;
        if (_step == _acknowledged) throw new InvalidOperationException("No completed sensory prefix is available.");
        return _sealed = _packets.Seal();
    }

    public void AcknowledgePacket(string fingerprint)
    {
        RequireOwner();
        if (_sealed is null)
        {
            if (_lastAcknowledged is not null && fingerprint == _lastAcknowledged) return;
            throw new ArgumentException("No matching sensory packet awaits acknowledgement.");
        }
        if (_sealed.Fingerprint != fingerprint) throw new ArgumentException("Acknowledgement belongs to another packet.");
        if (_failure is null) EnsureOwnership();
        _packets.Acknowledge(fingerprint); _acknowledged = _sealed.CompletedStep;
        _lastAcknowledged = fingerprint; _sealed = null; _events = 0;
        if (_failure is null && _interval is not null && _step % Clock.SourceStepsPerInterval == 0)
        {
            try { _mechanics.AcknowledgeInterval(_interval.Fingerprint); _interval = null; }
            catch (Exception error) { Fail(error); throw; }
        }
    }

    private void EnsureOwnership()
    {
        var n = _model.Capture(); var m = _mechanics.Capture(); var o = _observer.Capture();
        if (_skull.Faulted || !ReferenceEquals(_skull.Capture(), _head.Skull) ||
            m.Failure is not null || m.Mechanics.Faulted || !ReferenceEquals(m.LastReceipt, _head.Bundle) ||
            !ReferenceEquals(m.PendingInterval, _interval) || n.Fingerprint != _modelFingerprint ||
            n.CompletedSteps != _step || n.Failure is not null || o.ObservedThroughStep != _step || o.Failure is not null)
            throw new InvalidOperationException("Measured head or sensory state advanced outside its composed owner.");
    }
    private void Fail(Exception error) => _failure = new(_step, _model.Capture().CompletedSteps, error.ToString());
    private void Healthy()
    { RequireOwner(); if (_failure is not null) throw new InvalidOperationException("Faulted otolith/sensory epoch cannot reset or resume."); }
    private void RequireOwner()
    { if (Environment.CurrentManagedThreadId != _owner) throw new InvalidOperationException("One owner thread must retain the original head and sensory sequence."); }
}

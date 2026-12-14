using NeuralResonanceEngine.Protocol;

namespace NRE.SimAvatar;

// Own the fibre rather than accepting a caller's list of inferred spikes.
// A pressure step, quiet or active, is retained until its packet is acknowledged.
public sealed class AvatarMerkelPacketSource
{
    private readonly int _owner = Environment.CurrentManagedThreadId;
    private readonly AvatarMerkelFibre _fibre;
    private readonly int _maximumSteps;
    private readonly List<ObservedAfferentEvent> _events = [];
    private long _acknowledged;
    private ObservedAfferentPacket? _pending;
    private string? _lastAcknowledged;
    public ObservedAfferentSource Source { get; }
    public long CompletedSteps => _fibre.CompletedSteps;
    public long EventCount => _fibre.EventCount;
    public bool Pending => _pending is not null;

    public AvatarMerkelPacketSource(Guid session, Guid cell, PlantarField field,
        double epochMs, double stepMs, int maximumSteps = 4096)
    {
        if (maximumSteps is < 1 or > ObservedAfferentPacket.MaximumSteps)
            throw new ArgumentOutOfRangeException(nameof(maximumSteps));
        _maximumSteps = maximumSteps;
        _fibre = new AvatarMerkelFibre(session,cell,field,epochMs,stepMs);
        Source = new ObservedPlantarOrigin(field.Side.ToString(),field.Region.ToString())
            .Source(session,cell,epochMs,stepMs);
    }

    public MerkelFibreReceipt Advance(long startingStep, MerkelStressPa stress)
    {
        RequireOwner();
        if (Pending) throw new InvalidOperationException("Acknowledge the sealed packet before advancing.");
        bool retry = CompletedSteps > _acknowledged && startingStep == CompletedSteps - 1;
        if (!retry && startingStep != CompletedSteps)
            throw new ArgumentException("A contiguous unacknowledged sensory interval is required.");
        if (!retry && (CompletedSteps - _acknowledged >= _maximumSteps ||
            _events.Count == ObservedAfferentPacket.MaximumEvents))
            throw new InvalidOperationException("Send the retained prefix before advancing.");
        var receipt = _fibre.Advance(startingStep,stress);
        if (!retry && receipt.Spike is { } spike)
        {
            // Do not mint a replacement ID, quantize event time or regenerate
            // one event per active ending. The fibre has a single axon.
            _events.Add(new(spike.EventId,spike.Ordinal,spike.CompletedStep,spike.TimeMs)
                { InitiatingClusterSize = spike.InitiatingClusterSize });
        }
        return receipt;
    }

    public ObservedAfferentPacket Seal()
    {
        RequireOwner();
        if (CompletedSteps == _acknowledged) throw new InvalidOperationException("No completed sensory interval.");
        return _pending ??= new(Source,_acknowledged,CompletedSteps,_events);
    }

    public void Acknowledge(string fingerprint)
    {
        RequireOwner();
        if (_pending is null)
        {
            if (_lastAcknowledged is not null && fingerprint == _lastAcknowledged) return;
            throw new ArgumentException("No matching sealed plantar packet.");
        }
        if (_pending.Fingerprint != fingerprint) throw new ArgumentException("Foreign acknowledgement.");
        _lastAcknowledged = fingerprint;
        _acknowledged = _pending.CompletedStep;
        _pending = null;
        _events.Clear();
    }

    private void RequireOwner()
    {
        if (Environment.CurrentManagedThreadId != _owner)
            throw new InvalidOperationException("A single clock owner must advance the fibre and retain its packets.");
    }
}

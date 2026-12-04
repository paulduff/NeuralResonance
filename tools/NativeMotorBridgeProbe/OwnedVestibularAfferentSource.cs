#nullable enable
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

internal sealed record OwnedVestibularAfferentState(long CompletedSteps,long AcknowledgedSteps,
    ObservedAfferentPacket? PendingPacket,object Original,object Head,AvatarSkullKinematicReceipt Skull,
    bool HasPendingInterval,bool Failed,AvatarAfferentDynamicsState Neuronal,AvatarAfferentObserverState Observer);
internal sealed record OwnedVestibularAfferentStep(AvatarAfferentObservationReceipt Observation,object Original);

// A closed choice of two real source owners, never a callback which can manufacture
// events or substitute rates. It only exposes ownership metadata; original receipt
// and complete source-state objects are retained without conversion or serialization.
internal sealed class OwnedVestibularAfferentSource
{
    private readonly AvatarCanalAfferentInput? _canal;
    private readonly AvatarOtolithAfferentInput? _otolith;
    internal OwnedVestibularAfferentSource(AvatarCanalAfferentInput source)
    { ArgumentNullException.ThrowIfNull(source); _canal=source; }
    internal OwnedVestibularAfferentSource(AvatarOtolithAfferentInput source)
    { ArgumentNullException.ThrowIfNull(source); _otolith=source; }
    internal bool IsCanal => _canal is not null;
    internal AvatarCanalAfferentInput Canal => _canal ?? throw new InvalidOperationException("This original owner is an otolith, not a canal.");
    internal string Fingerprint => _canal?.Fingerprint ?? _otolith!.Fingerprint;
    internal AvatarCanalAfferentClock Clock => _canal?.Clock ?? _otolith!.Clock;
    internal ObservedAfferentSource Source => _canal?.Source ?? _otolith!.Source;
    internal int MaximumPacketSteps => _canal?.MaximumPacketSteps ?? _otolith!.MaximumPacketSteps;

    internal OwnedVestibularAfferentState Capture()
    {
        if(_canal is not null)
        {
            var s=_canal.Capture();var h=s.Mechanical.LastReceipt ?? throw new InvalidOperationException("Original canal head receipt missing.");
            return new(s.CompletedSteps,s.AcknowledgedSteps,s.PendingPacket,s,h,h.Mechanics.Input.Skull,
                s.Mechanical.PendingTrace is not null,s.Failure is not null || s.Neuronal.Failure is not null ||
                s.Observer.Failure is not null || s.Mechanical.Failure is not null || s.Mechanical.Mechanics.Faulted,s.Neuronal,s.Observer);
        }
        var o=_otolith!.Capture();
        return new(o.CompletedSteps,o.AcknowledgedSteps,o.PendingPacket,o,o.Head,o.ActualSkull,
            o.Mechanical.PendingInterval is not null,o.Failure is not null || o.Neuronal.Failure is not null ||
            o.Observer.Failure is not null || o.Mechanical.Failure is not null || o.Mechanical.Mechanics.Faulted ||
            !ReferenceEquals(o.ActualSkull,o.Head.Skull),o.Neuronal,o.Observer);
    }
    internal object ConsumeHead(AvatarSkullObservation observation) =>
        _canal is not null ? _canal.ConsumeHead(observation) : _otolith!.ConsumeHead(observation);
    internal OwnedVestibularAfferentStep AdvanceNext(long startingStep)
    {
        if(_canal is not null){var r=_canal.AdvanceNext(startingStep);return new(r.Observation,r);}
        var o=_otolith!.AdvanceNext(startingStep);return new(o.Observation,o);
    }
    internal ObservedAfferentPacket Seal() => _canal is not null ? _canal.Seal() : _otolith!.Seal();
    internal void AcknowledgePacket(string fingerprint)
    { if(_canal is not null)_canal.AcknowledgePacket(fingerprint);else _otolith!.AcknowledgePacket(fingerprint); }
}

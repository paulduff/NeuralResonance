using System.Security.Cryptography;
using System.Text.Json;

namespace NeuralResonanceEngine.Protocol;

// An anatomical origin on the named sole. The contact position relative to
// the pelvis does not change which fibre fired. This is an isolated route.
public sealed record ObservedPlantarOrigin
{
    public const string Model = "gerling-2018-held-internal-stress-v1";
    public const string CableSite = "shared-merkel-heminodes";
    public const string SpinalInstancePrefix = "isolated-plantar-spinal-";
    public static readonly Guid CutaneousProjection = Guid.Parse("7f8f58cb-ef95-4f17-89ec-74b49f4f1093");
    public string Side { get; }
    public string Region { get; }
    private readonly string _fingerprint;

    public ObservedPlantarOrigin(string side, string region)
    {
        if (side is not ("Left" or "Right") ||
            region is not ("HeelMedial" or "HeelLateral" or "ForefootMedial" or "ForefootLateral"))
            throw new ArgumentException("Require a named plantar side and region.");
        Side = side;
        Region = region;
        _fingerprint = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(
            new { Model, CableSite, Side, Region })));
    }

    private string Instance => "isolated-plantar-" + Side;
    private string Neuron(Guid cell) => Side + ":" + Region + ":merkel_sa1:" + cell.ToString("N");

    public ObservedAfferentSource Source(Guid session, Guid cell, double epochMs, double stepMs)
    {
        var source = new ObservedAfferentSource(session, cell, Instance, Neuron(cell), CableSite,
            _fingerprint, epochMs, stepMs) { Plantar = this };
        source.Validate();
        return source;
    }

    internal void Validate(ObservedAfferentSource source)
    {
        if (source.InstanceKey != Instance || source.NeuronId != Neuron(source.CellId) ||
            source.CableNodeId != CableSite || source.ObservationFingerprint != _fingerprint || source.StepMs > 1)
            throw new ArgumentException("Measured plantar fibre identity, observation site or sensory clock changed.");
    }

    internal Guid EventId(Guid session, Guid cell, long ordinal) =>
        StableNeuralIdentity.Create(Model, session, cell, Side, Region, ordinal);

    public static void ValidateRoute(ObservedAfferentRoute route)
    {
        ArgumentNullException.ThrowIfNull(route);
        route.Validate(int.MaxValue);
        if (route.ProjectionId != CutaneousProjection || route.RemainingDelayMs <= 0 ||
            !route.TargetInstanceKey.StartsWith(SpinalInstancePrefix, StringComparison.Ordinal) ||
            route.TargetInstanceKey.Length == SpinalInstancePrefix.Length)
            throw new ArgumentException("Require the declared cutaneous projection, isolated spinal recipient and positive delay.");
    }
}

#nullable enable
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

internal enum CanalReceiverTimePolicy { KnownAfferentHorizon, ObservedHeadEndpoint }

internal sealed record CanalConvergenceFibre(AvatarCanalAfferentInput Source,IReadOnlyList<ObservedAfferentRoute> Routes);
internal sealed record CanalConvergenceFrame(long Sequence,string CanonicalJson,string Sha256);
internal sealed record CanalConvergenceSourceStatus(Guid CellId,long CompletedSteps,long AcknowledgedSteps,AvatarCanalAfferentState Actual);
internal sealed record CanalConvergenceStatus(long ReceiverTicks,double ReceiverThroughMs,
    IReadOnlyList<CanalConvergenceSourceStatus> Sources,CanalConvergenceFrame? Pending,string? Failure,string AttemptJson);

// Keeps the existing canal API, original typed receipts, state schema and frame
// identity while sharing one receiving/scheduling implementation with otoliths.
internal sealed class CanalConvergenceConnection : IDisposable
{
    internal const string Version="owned-convergent-canal-nucleus-v1";
    internal const double RigidVelocityToleranceMetersPerSecond=VestibularConvergenceConnection.RigidVelocityToleranceMetersPerSecond;
    private readonly VestibularConvergenceConnection _connection;
    // Retained for the existing independent recipient-state diagnostic controls.
    private readonly StructureEngine _receiver;
    internal VestibularConvergenceConnection Connection => _connection;
    internal string Fingerprint => _connection.Fingerprint;
    internal string Instance => _connection.Instance;
    internal PhysicalSampleClock PhysicalClock => _connection.PhysicalClock;
    internal double ReceiverStepMs => _connection.ReceiverStepMs;
    internal CanalReceiverTimePolicy TimePolicy => _connection.TimePolicy;
    internal IReadOnlyList<AvatarCanalAfferentInput> OwnedSources =>
        Array.AsReadOnly(_connection.OwnedSources.Select(s=>s.Canal).ToArray());
    internal CanalConvergenceConnection(IEnumerable<CanalConvergenceFibre> fibres,string instance,string stateDirectory,
        double receiverStepMs,NeuralSubstrateSupply supply,int queueCapacity=4096,
        CanalReceiverTimePolicy timePolicy=CanalReceiverTimePolicy.KnownAfferentHorizon)
    {
        ArgumentNullException.ThrowIfNull(fibres);
        var sources=fibres.Select(f=>f is null || f.Source is null ? throw new ArgumentException("Declare actual canal owners.") :
            new VestibularConvergenceFibre(new(f.Source),f.Routes)).ToArray();
        _connection=new(sources,instance,stateDirectory,receiverStepMs,supply,queueCapacity,timePolicy);
        _receiver=_connection.ReceiverForDiagnostics;
    }
    internal IReadOnlyList<AvatarCanalBundleReceipt> ConsumeHeads(IReadOnlyDictionary<Guid,AvatarSkullObservation> observations) =>
        Array.AsReadOnly(_connection.ConsumeHeads(observations).Cast<AvatarCanalBundleReceipt>().ToArray());
    internal AvatarCanalAfferentReceipt AdvanceNext(Guid cellId,long startingStep) =>
        (AvatarCanalAfferentReceipt)_connection.AdvanceNext(cellId,startingStep).Original;
    internal CanalConvergenceFrame PublishCompleted() => _connection.PublishCompleted();
    internal void Acknowledge(string sha256) => _connection.Acknowledge(sha256);
    internal CanalConvergenceStatus Capture() => AsCanalStatus(_connection.Capture());
    internal static CanalConvergenceStatus AsCanalStatus(VestibularConvergenceStatus s)
    {
        return new(s.ReceiverTicks,s.ReceiverThroughMs,Array.AsReadOnly(s.Sources.Select(f=>
            new CanalConvergenceSourceStatus(f.CellId,f.CompletedSteps,f.AcknowledgedSteps,(AvatarCanalAfferentState)f.Actual.Original)).ToArray()),
            s.Pending,s.Failure,s.AttemptJson);
    }
    public void Dispose() => _connection.Dispose();
}

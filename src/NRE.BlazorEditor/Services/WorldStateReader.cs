using System.Text.Json;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.WorldSim;

namespace NRE.BlazorEditor.Services;

public sealed class WorldStateReader(HeadlessWorldRuntime runtime)
{
    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web);

    public Task<WorldStateEnvelope> ReadAsync(CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        var snapshot = runtime.GetSnapshot();
        var ageSeconds = Math.Max(0.0, (DateTimeOffset.UtcNow - snapshot.GeneratedUtc).TotalSeconds);
        var status = snapshot.ExternalWorldActive ? "external" : snapshot.Running ? "live" : "stopped";
        var message = snapshot.ExternalWorldActive
            ? "Unity owns the body. WorldSim is paused."
            : snapshot.Running
                ? "Authoritative headless WorldSim is live."
                : "Authoritative headless WorldSim is paused.";
        var state = JsonSerializer.SerializeToElement(snapshot, JsonOptions);
        return Task.FromResult(new WorldStateEnvelope(true, ageSeconds, status, message, state,
            WorldSupport.From(snapshot)));
    }
}

public sealed record WorldStateEnvelope(
    bool Available,
    double AgeSeconds,
    string Status,
    string Message,
    JsonElement? State,
    WorldSupport? Support = null);

// Metadata for the same snapshot. Keep the original forces in State and
// use the somatic wire's float tolerances before displaying a regional split.
public sealed record WorldSupport(long Tick, string Source, bool LeftRegionsValid, bool RightRegionsValid)
{
    public static WorldSupport? From(WorldSimulationSnapshot snapshot)
    {
        if (!snapshot.WorldReady || snapshot.ExternalWorldActive || snapshot.WorldTick <= 0 ||
            snapshot.BodySampleTick != snapshot.WorldTick || snapshot.Articulation is not { } frame)
            return null;

        return new(snapshot.WorldTick, "worldsim-ankle-estimate",
            PhysicalContactLimits.MatchesPlantarLoad(frame.LeftFootLoadNewtons, frame.LeftFootPressure),
            PhysicalContactLimits.MatchesPlantarLoad(frame.RightFootLoadNewtons, frame.RightFootPressure));
    }
}

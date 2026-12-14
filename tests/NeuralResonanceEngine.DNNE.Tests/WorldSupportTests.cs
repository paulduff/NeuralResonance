using System.Reflection;
using System.Text.Json;
using NRE.BlazorEditor.Services;
using NRE.WorldSim;
using NeuralResonanceEngine.Shared.Contracts;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class WorldSupportTests
{
    // No service loops, HTTP clients in use, wall clock world or Unity player.
    private static HeadlessWorldRuntime Create() => new(new HeadlessWorldOptions(
        new Uri("http://127.0.0.1:1"), StartPaused: true,
        ReportDirectory: Path.Combine(Path.GetTempPath(), "DNNE-WorldSupport", Guid.NewGuid().ToString("N"))));

    private static void Invoke(HeadlessWorldRuntime runtime, string method, params object[] args) =>
        typeof(HeadlessWorldRuntime).GetMethod(method, BindingFlags.Instance | BindingFlags.NonPublic)!
            .Invoke(runtime, args);

    [Fact]
    public async Task ResetAndRespawnPosesCannotSupplyContactEvidence()
    {
        await using var runtime = Create();
        var reader = new WorldStateReader(runtime);
        Assert.False(runtime.GetSnapshot().Running);
        Assert.Null((await reader.ReadAsync(default)).Support);
        runtime.Resume();
        Assert.Null((await reader.ReadAsync(default)).Support);
        Invoke(runtime, "AdvanceWorld", 0.025);
        runtime.Pause();
        var frame = await reader.ReadAsync(default);
        Assert.Equal("stopped", frame.Status);
        Assert.Equal(1L, frame.Support!.Tick);
        Assert.True(frame.Support.LeftRegionsValid && frame.Support.RightRegionsValid);
        var output = JsonSerializer.SerializeToElement(frame, new JsonSerializerOptions(JsonSerializerDefaults.Web));
        Assert.Equal("worldsim-ankle-estimate", output.GetProperty("support").GetProperty("source").GetString());
        Assert.Equal(frame.Support.Tick, output.GetProperty("state").GetProperty("bodySampleTick").GetInt64());
        Invoke(runtime, "ResetBodyCore");
        Assert.Equal(1L, runtime.GetSnapshot().WorldTick);
        Assert.Null((await reader.ReadAsync(default)).Support);
        runtime.Resume();
        Invoke(runtime, "AdvanceWorld", 0.025);
        Assert.Equal(2L, (await reader.ReadAsync(default)).Support!.Tick);
        var reset = runtime.Reset();
        Assert.False(reset.Running);
        Assert.Null(reset.BodySampleTick);
        Assert.Null((await reader.ReadAsync(default)).Support);
    }

    [Fact]
    public async Task UnityHandoffInvalidatesTheLastHeadlessLoadUntilTheNextPhysicalStep()
    {
        await using var runtime = Create();
        var reader = new WorldStateReader(runtime);
        runtime.Resume();
        Invoke(runtime, "AdvanceWorld", 0.025);
        Assert.NotNull((await reader.ReadAsync(default)).Support);
        var token = runtime.AcquireExternalWorld("fixture")!;
        Assert.NotNull(token);
        var external = await reader.ReadAsync(default);
        Assert.Equal("external", external.Status);
        Assert.Null(external.Support);
        Assert.True(runtime.ReleaseExternalWorld(token));
        var paused = await reader.ReadAsync(default);
        Assert.Equal("stopped", paused.Status);
        Assert.Null(paused.Support);
        runtime.Resume();
        Invoke(runtime, "AdvanceWorld", 0.025);
        Assert.Equal(2L, (await reader.ReadAsync(default)).Support!.Tick);
    }

    [Fact]
    public async Task MissingAndContradictoryRegionsAreIndependentOfARealUnloadedFoot()
    {
        await using var runtime = Create();
        var frame = PhysicalArticulationFrame.Neutral with
        {
            LeftFootLoadNewtons = 100,
            LeftFootPressure = null,
            RightFootLoadNewtons = 0,
            RightFootPressure = PhysicalFootPressureFrame.Unloaded
        };
        var raw = runtime.GetSnapshot() with { WorldTick = 7, BodySampleTick = 7, Articulation = frame };
        Assert.Null(WorldSupport.From(raw with { BodySampleTick = 6 }));
        Assert.Null(WorldSupport.From(raw with { WorldReady = false }));
        Assert.Null(WorldSupport.From(raw with { ExternalWorldActive = true }));
        Assert.Equal(new WorldSupport(7, "worldsim-ankle-estimate", false, true), WorldSupport.From(raw));
        Assert.False(WorldSupport.From(raw with { Articulation = frame with { LeftFootPressure = new(10,20,30,39) } })!.LeftRegionsValid);
        Assert.True(WorldSupport.From(raw with { Articulation = frame with { LeftFootPressure = new(10,20,30,40) } })!.LeftRegionsValid);
        Assert.False(WorldSupport.From(raw with { Articulation = frame with { RightFootPressure = new(0,0,0,float.Epsilon) } })!.RightRegionsValid);
    }
}

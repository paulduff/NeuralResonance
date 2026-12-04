using System.Text.Json;
using NRE.SimAvatar;
using NeuralResonanceEngine.Shared.Contracts;

namespace NeuralResonanceEngine.DNNE.Tests;

[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class DeferredMotorBodyTests
{
    static string Json(object value)=>JsonSerializer.Serialize(value);

    [Fact]
    public void DeferredOutputDrainsActualMotorWorkButLeavesThePhysicalIntervalOpen()
    {
        using var rig=new RecurrentMotorBodyConnectionTests.Rig();rig.Start();rig.Connection.AdvanceBody();rig.Admit(1);
        var frame=rig.Connection.PublishCompleted(closeBodyInterval:false);
        Assert.False(frame.CloseBodyIntervalRequested);Assert.False(frame.MoreKnownWork);Assert.Null(frame.ClosedStep);
        Assert.Equal(CausalMotorAdvance.WaitingForNeuronalCompleteness,frame.Outcome);
        Assert.Equal(1,rig.Body.CompletedPhysicsStep);Assert.Equal(0,rig.Connection.Capture().Body.CompletedPhysicsStep);
        Assert.NotNull(rig.Connection.Capture().PhysicalStep);Assert.All(rig.Source.Circuit.Motor!.Capture().Cells,c=>Assert.True(c.CompletedSamples>0));
        rig.Connection.Acknowledge(frame.Sha256);string cells=Json(rig.Source.Circuit.Motor.Capture().Cells);
        Assert.Equal(CausalBodyAdvance.AlreadyPending,rig.Connection.AdvanceBody().Outcome);
        // This is a new, original zero-duration upstream publication, not a
        // fabricated future watermark. Motor progress was already received.
        rig.Admit(1);var closed=rig.Connection.PublishCompleted();
        Assert.True(closed.CloseBodyIntervalRequested);Assert.Equal(CausalMotorAdvance.Advanced,closed.Outcome);
        Assert.Equal(cells,Json(rig.Source.Circuit.Motor.Capture().Cells));Assert.Equal(1,rig.Body.CompletedPhysicsStep);
        Assert.All(closed.ClosedStep!.Muscles.Values,m=>Assert.Equal(.125,m.TimeMs));
        rig.Connection.Acknowledge(closed.Sha256);Assert.Null(rig.Connection.Capture().PhysicalStep);
    }

    [Fact]
    public void PendingClosurePolicyCannotBeRewrittenByRetry()
    {
        using var rig=new RecurrentMotorBodyConnectionTests.Rig();rig.Start();rig.Connection.AdvanceBody();rig.Admit(1);
        var deferred=rig.Connection.PublishCompleted(false);string before=Json(rig.Connection.Capture());
        Assert.Same(deferred,rig.Connection.PublishCompleted(false));
        Assert.Throws<InvalidOperationException>(()=>rig.Connection.PublishCompleted(true));
        Assert.Equal(before,Json(rig.Connection.Capture()));Assert.Equal(1,rig.Body.CompletedPhysicsStep);
        rig.Connection.Acknowledge(deferred.Sha256);rig.Connection.Acknowledge(deferred.Sha256);
    }

    [Fact]
    public void PausingBetweenSensoryPacketsPreservesTheOriginalPendingBody()
    {
        using var rig=new RecurrentMotorBodyConnectionTests.Rig();rig.Start();rig.Connection.AdvanceBody();rig.Admit(1);
        var deferred=rig.Connection.PublishCompleted(false);rig.Connection.Acknowledge(deferred.Sha256);rig.Connection.Pause();
        string before=Json(Assert.IsType<CausalMotorPendingStep>(rig.Connection.Capture().PhysicalStep));
        Assert.Throws<InvalidOperationException>(()=>rig.Connection.PublishCompleted(false));
        Assert.Equal(before,Json(Assert.IsType<CausalMotorPendingStep>(rig.Connection.Capture().PhysicalStep)));Assert.Equal(1,rig.Body.CompletedPhysicsStep);
        rig.Connection.Resume();rig.Admit(1);var closed=rig.Connection.PublishCompleted();
        Assert.Equal(CausalMotorAdvance.Advanced,closed.Outcome);Assert.Equal(1,rig.Body.CompletedPhysicsStep);
        rig.Connection.Acknowledge(closed.Sha256);
    }

    [Fact]
    public void APreviouslyAdmittedSourceCannotBeRelabelledAsAFreshBodyCircuit()
    {
        using var source=new ReticulospinalMotorBranchTests.Fixture();source.Send(0);string before=Json(source.Circuit.Motor!.Capture());
        var clock=new PhysicalSampleClock(ReticulospinalMotorBranchTests.Branch().Session,"recurrent-body","analytic-paths",0,.125,0,1000);
        Assert.Throws<ArgumentException>(()=>new RecurrentMotorBodyConnection(source.Circuit,clock,
            new RecurrentMotorBodyConnectionTests.Body(clock),RecurrentMotorBodyConnectionTests.Definitions(),1));
        Assert.Equal(before,Json(source.Circuit.Motor.Capture()));
    }
}

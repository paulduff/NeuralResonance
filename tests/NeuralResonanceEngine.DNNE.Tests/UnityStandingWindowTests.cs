using Nre.UnityWorld;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class UnityStandingWindowTests
{
    static StandingObservation Sample(long tick,bool drive=true,double torque=1) => new() {
        finite=true, authorizedMotor=true, motorTick=tick, legCommanded=drive,
        legActuationApplied=true, legTorqueNewtonMeters=torque, standDrive=drive ? .2 : 0,
        uprightFraction=1, pelvisHeight=1, initialPelvisHeight=1,
        leftFootLoad=360, rightFootLoad=360, bodyWeight=720, supportMargin=.01 };

    [Fact]
    public void EarlierActivityBeforeAFallCannotQualifyAnInertSupportedBody()
    {
        var m=new StandingTrialMetrics();
        m.Observe(1,Sample(1));
        var fall=Sample(2);fall.pelvisHeight=.1;m.Observe(1,fall);
        for(int i=0;i<10;i++)
        {
            var quiet=Sample(0,false,0);quiet.authorizedMotor=false;
            m.Observe(1,quiet);
        }
        Assert.True(m.LegacyStandingCriterionMet);
        Assert.Equal(10,m.currentStandingSeconds);
        Assert.False(m.NeuralStandingWindow);
        Assert.False(m.StandingCriterionMet);
        Assert.False(m.RecoveryObserved);
    }

    [Fact]
    public void SupportContinuingBeyondTheLastFreshTicksDoesNotRefreshThem()
    {
        var m=new StandingTrialMetrics();
        m.Observe(1,Sample(0));
        for(int i=0;i<9;i++)m.Observe(1,Sample(1));
        Assert.True(m.StandingCriterionMet);
        m.Observe(1,Sample(1));
        Assert.True(m.LegacyStandingCriterionMet);
        Assert.False(m.StandingCriterionMet);
        Assert.Equal(2,m.advancingTicksUnderSupport);
        Assert.Equal(1,m.latestLoadedCommandSeconds);
        m.Observe(1,Sample(2));
        Assert.False(m.StandingCriterionMet);
        m.Observe(1,Sample(3));
        Assert.True(m.StandingCriterionMet);
    }

    [Fact]
    public void FreshButUnloadedTicksCannotProlongAnEarlierRecovery()
    {
        var m=new StandingTrialMetrics();
        var fall=Sample(0);fall.uprightFraction=.1;m.Observe(1,fall);
        m.Observe(1,Sample(1));
        for(int i=2;i<=10;i++)m.Observe(1,Sample(i,true,0));
        Assert.True(m.RecoveryCriterionMet);
        m.Observe(1,Sample(11,true,0));
        Assert.True(m.RecoveryObserved);
        Assert.False(m.RecoveryCriterionMet);
        Assert.False(m.StandingCriterionMet);
        m.Observe(1,Sample(12));
        Assert.True(m.RecoveryCriterionMet);
        Assert.Equal(1,m.recoveries);
    }

    [Theory]
    [InlineData(true,0)]
    [InlineData(true,.000001)]
    [InlineData(false,10)]
    public void StiffnessOrTorqueAloneCannotQualifyAWindow(bool drive,double torque)
    {
        var m=new StandingTrialMetrics();
        for(int i=1;i<=10;i++)m.Observe(1,Sample(i,drive,torque));
        Assert.True(m.LegacyStandingCriterionMet);
        Assert.Equal(0,m.stepsWithCommandAndLegTorque);
        Assert.False(m.StandingCriterionMet);
    }

    [Theory]
    [InlineData(double.NaN)]
    [InlineData(double.PositiveInfinity)]
    [InlineData(-1)]
    public void InvalidTorqueInvalidatesTheTrial(double value)
    {
        var m=new StandingTrialMetrics();
        m.Observe(.1,Sample(0,true,value));
        for(int i=1;i<=12;i++)m.Observe(1,Sample(i));
        Assert.False(m.finite);
        Assert.False(m.StandingCriterionMet);
        Assert.False(m.RecoveryCriterionMet);
    }

    [Fact]
    public void RestoredSupportCannotRecountATickFromHandSupport()
    {
        var m=new StandingTrialMetrics();
        var hand=Sample(1);hand.otherSupportLoad=200;m.Observe(1,hand);
        m.Observe(1,Sample(1));
        for(int i=0;i<9;i++)m.Observe(1,Sample(2));
        Assert.Equal(1,m.advancingTicksUnderSupport);
        Assert.False(m.StandingCriterionMet);
        m.Observe(1,Sample(3));
        Assert.True(m.StandingCriterionMet);
    }

    [Fact]
    public void DelayedTorqueBelongsToItsOriginalCommandAndAReplayedTickDoesNotCount()
    {
        var m=new StandingTrialMetrics();
        m.Observe(.5,Sample(4,true,0));
        m.Observe(.5,Sample(4));
        m.Observe(9,Sample(5,true,0));
        Assert.True(m.StandingCriterionMet);
        Assert.Equal(0,m.latestLoadedCommandSeconds);
        m.Observe(.25,Sample(4));
        Assert.Equal(0,m.latestLoadedCommandSeconds);
        Assert.False(m.StandingCriterionMet);
        m.Observe(.25,Sample(6));
        Assert.True(m.StandingCriterionMet);
    }

    [Fact]
    public void AChangedPayloadCannotTurnAnOldArmCommandIntoALegRequest()
    {
        var m=new StandingTrialMetrics();
        m.Observe(1,Sample(0,false));
        m.Observe(1,Sample(0,true));
        m.Observe(8,Sample(1,true,0));
        Assert.False(m.NeuralStandingWindow);
        Assert.Equal(0,m.stepsWithCommandAndLegTorque);
    }

    [Fact]
    public void CountsTimeRatherThanCountingFixedFrames()
    {
        var m=new StandingTrialMetrics();
        m.Observe(2,Sample(1));
        m.Observe(7.999,Sample(2));
        Assert.False(m.NeuralStandingWindow);
        m.Observe(.002,Sample(3));
        Assert.True(m.NeuralStandingWindow);
        m.Observe(2,Sample(3));
        Assert.False(m.NeuralStandingWindow);
    }

    [Fact]
    public void LegIntentExcludesArmOnlyActivityAndRecognizesBothSidesAndPosturalDrive()
    {
        Assert.False(new MotorFrame {leftShoulderCoronalDrive=.7f,headPitchDrive=.5f,trunkYawDrive=-.2f}.RequestsLegActuation());
        Assert.True(new MotorFrame {standDrive=.2f}.RequestsLegActuation());
        Assert.True(new MotorFrame {leftDrive=-.2f}.RequestsLegActuation());
        Assert.True(new MotorFrame {rightHipCoronalDrive=.2f}.RequestsLegActuation());
        Assert.True(new MotorFrame {leftAnkleCoronalDrive=.2f}.RequestsLegActuation());
        Assert.True(new MotorFrame {rightAnkleSagittalDrive=-.2f}.RequestsLegActuation());
    }
}

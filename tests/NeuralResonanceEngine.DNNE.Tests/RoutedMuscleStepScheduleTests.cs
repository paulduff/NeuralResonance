using Nre.UnityWorld;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class RoutedMuscleStepScheduleTests
{
    [Theory]
    [InlineData(null,1,false)]
    [InlineData("1",1,true)]
    [InlineData("2",2,true)]
    [InlineData("4",4,true)]
    [InlineData("8",8,true)]
    [InlineData("16",16,true)]
    public void EverySubdivisionPreservesElapsedTimeAndOriginalForceSwitches(string? selection,int subdivisions,bool observations)
    {
        var baseline=new RoutedMuscleStepSchedule(null);var candidate=new RoutedMuscleStepSchedule(selection);
        Assert.Equal(subdivisions,candidate.Substeps);Assert.Equal(observations,candidate.RecordsKinematics);
        Assert.Equal(baseline.ElapsedSeconds(1),candidate.ElapsedSeconds(candidate.PassiveSteps));
        for(int interval=0;interval<7;interval++)
        {
            int start=candidate.PassiveSteps+interval*subdivisions,end=start+subdivisions;
            Assert.Equal(baseline.ElapsedSeconds(interval+1),candidate.ElapsedSeconds(start));
            Assert.Equal(baseline.ElapsedSeconds(interval+2),candidate.ElapsedSeconds(end));
            for(int sub=0;sub<subdivisions;sub++)Assert.Equal(interval,candidate.PulseInterval(interval*subdivisions+sub));
        }
        Assert.Equal(baseline.ElapsedSeconds(baseline.TotalSteps),candidate.ElapsedSeconds(candidate.TotalSteps));
        Assert.Equal(8*subdivisions,candidate.TotalSteps);Assert.Equal(7*subdivisions,candidate.LoadedSteps);
    }
    [Theory]
    [InlineData("0")]
    [InlineData("3")]
    [InlineData("32")]
    [InlineData("2.0")]
    [InlineData(" 2")]
    public void UnsupportedOrAmbiguousSelectionsCannotChangeThePhysicsSchedule(string value)
    {Assert.Throws<ArgumentException>(()=>new RoutedMuscleStepSchedule(value));}
    [Fact]
    public void PhysicalAndLoadedIndicesCannotExtendTheDeclaredExperiment()
    {
        foreach(string value in new[]{"1","2","4","8","16"})
        {
            var schedule=new RoutedMuscleStepSchedule(value);
            Assert.Throws<ArgumentOutOfRangeException>(()=>schedule.PulseInterval(-1));
            Assert.Throws<ArgumentOutOfRangeException>(()=>schedule.PulseInterval(schedule.LoadedSteps));
            Assert.Throws<ArgumentOutOfRangeException>(()=>schedule.ElapsedSeconds(-1));
            Assert.Throws<ArgumentOutOfRangeException>(()=>schedule.ElapsedSeconds(schedule.TotalSteps+1));
        }
    }
}

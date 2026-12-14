using Nre.UnityWorld;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class SoleInitialPlacementTests
{
    [Theory]
    [InlineData(0,.025,.025527)]
    [InlineData(0,.025527,.025)]
    [InlineData(1.1,1.125,1.125)]
    [InlineData(-2,-1.975,-1.96)]
    public void OnlyTheLowerSoleIsBroughtToTheFloor(double floor,double left,double right)
    {
        double other=floor+.1;
        double d=SoleInitialPlacement.Offset(floor,left,right,other);
        Assert.Equal(-.024999,d,11);
        SoleInitialPlacement.Verify(floor,left,right,other,d,left+d,right+d,other+d);
    }

    [Theory]
    [InlineData(0)]
    [InlineData(.0000004)]
    [InlineData(.000001)]
    public void NeverLiftAPlacedBody(double gap)
    {
        Assert.Equal(0,SoleInitialPlacement.Offset(0,gap,.01,.2));
        SoleInitialPlacement.Verify(0,gap,.01,.2,0,gap,.01,.2);
    }

    [Theory]
    [InlineData(.011,.01,.02,.1)]
    [InlineData(0,.01,.02,.005)]
    [InlineData(0,.01,.02,.01)]
    [InlineData(double.NaN,.01,.02,.1)]
    [InlineData(0,.01,double.PositiveInfinity,.1)]
    public void RejectInvalidOrIntersectingInitialGeometry(double floor,double left,double right,double other) =>
        Assert.Throws<ArgumentException>(()=>SoleInitialPlacement.Offset(floor,left,right,other));

    [Theory]
    [InlineData(.000001,.000001,.075001)]
    [InlineData(.000001,.005001,.1)]
    [InlineData(-.000001,.005001,.075001)]
    [InlineData(.000001,double.NaN,.075001)]
    public void RejectPenetrationOrIndependentSegmentMotion(double left,double right,double other) =>
        Assert.Throws<InvalidOperationException>(()=>SoleInitialPlacement.Verify(0,.025,.030,.1,
            SoleInitialPlacement.Offset(0,.025,.030,.1),left,right,other));
}

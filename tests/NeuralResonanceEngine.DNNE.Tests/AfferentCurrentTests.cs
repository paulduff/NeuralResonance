using NRE.SimAvatar;
using static NeuralResonanceEngine.DNNE.Tests.VestibularAfferentDynamicsTests;
using Pulse=NRE.SimAvatar.AvatarVestibularAfferentDynamics.TestPulse;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class AfferentCurrentTests
{
    private static readonly Guid Session=Guid.Parse("fda18dfe-44bc-4a06-afae-20ccdad100d7");
    private static readonly Guid Cell=Guid.Parse("cd37c5d8-0a8b-4202-bcb8-7cd78c99b074");
    private static AvatarVestibularAfferentDynamics Model(Pulse pulse) =>
        new(pulse,Session,Cell,Kernel(true,0),new(.00025),0,0,States(1,true),Gates(1),Axon(0,0),0);

    [Theory]
    [InlineData("missing",0,1,1)]
    [InlineData("a",-1,4,1)]
    [InlineData("a",2,2,1)]
    [InlineData("a",3,2,1)]
    [InlineData("a",0,1,double.NaN)]
    [InlineData("a",0,2,double.PositiveInfinity)]
    public void RejectUnmappedOrInvalidPulse(string node,long from,long to,double pa) =>
        Assert.Throws<ArgumentException>(()=>Model(new(node,from,to,pa)));

    [Theory]
    [InlineData(2)]
    [InlineData(-2)]
    [InlineData(0)]
    public void IntegratedChargeIsExactlyOneWindowAndFlowsToRemoteNode(double pa)
    {
        var model=Model(new("a",2,6,pa));
        model.AdvanceHeld(2,0);
        Assert.Equal(0,model.Capture().Ledgers[^1]);
        model.AdvanceHeld(4,0);
        var first=model.Capture();
        model.AdvanceHeld(8,0);
        var last=model.Capture();
        Assert.Equal("test-electrode/a/inwardChargeFc",last.LedgerLabels[^1]);
        Assert.Equal(.001*pa,first.Ledgers[^1],13);
        Assert.Equal(first.Ledgers[^1],last.Ledgers[^1]);
        double V(string id)=>last.Values[Array.IndexOf(last.StateLabels,"axon/"+id+"/potentialMv")];
        Assert.Equal(Math.Sign(pa),Math.Sign(V("b")));
        Assert.Equal(.001*pa,(V("a")+V("b"))*2*Math.PI*.01,10);
        Assert.InRange(last.MaximumCableChargeResidualFc,0,1e-10);
    }

    [Fact]
    public void ElectrodeIdentityAndPartitionAreIndependentOfCallBoundaries()
    {
        var a=Model(new("b",2,6,2));var b=Model(new("b",2,6,2));
        a.AdvanceHeld(10,0);
        for(int i=0;i<10;i++) b.AdvanceHeld(1,0);
        Assert.Equal(a.Fingerprint,b.Fingerprint);
        Assert.NotEqual(a.Fingerprint,Model(new("a",2,6,2)).Fingerprint);
        Assert.NotEqual(a.Fingerprint,Model(new("b",2,7,2)).Fingerprint);
        Assert.NotEqual(a.Fingerprint,Model(new("b",2,6,1)).Fingerprint);
        Assert.Equal(a.Capture().Values,b.Capture().Values);
        Assert.Equal(a.Capture().Ledgers,b.Capture().Ledgers);
    }

    [Fact]
    public void CannotCountDirectlyDrivenSiteAsOutput()
    {
        var model=Model(new("b",0,6,2));
        Assert.Throws<ArgumentException>(()=>new AvatarAfferentEventObserver(model,new("isolated-test","f","b",0)));
        Assert.Equal(0,model.Capture().CompletedSteps);
    }

    [Fact]
    public void InstrumentedZeroPreservesTheOriginalElectricalStateAndAccounting()
    {
        var a=Model(new("a",0,6,0));
        var b=new AvatarVestibularAfferentDynamics(Session,Cell,Kernel(true,0),new(.00025),0,0,States(1,true),Gates(1),Axon(0,0));
        Assert.NotEqual(a.Fingerprint,b.Fingerprint);
        a.AdvanceHeld(10,0);b.AdvanceHeld(10,0);
        Assert.Equal(b.Capture().Values,a.Capture().Values);
        Assert.Equal(b.Capture().Ledgers,a.Capture().Ledgers[..^1]);
        Assert.Equal(b.Capture().LedgerLabels,a.Capture().LedgerLabels[..^1]);
    }
}

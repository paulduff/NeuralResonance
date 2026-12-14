using System.Text.Json;
using NeuralResonanceEngine.Shared.Contracts;
using static NeuralResonanceEngine.DNNE.Tests.ArticulatedTendonBridgeTests;
using Wire = Nre.UnityWorld.ArticulatedTendonWire;

namespace NeuralResonanceEngine.DNNE.Tests;

public sealed class HeadReceiptReplayTests
{
    [Theory]
    [InlineData("complete")]
    [InlineData("session")]
    [InlineData("baseline")]
    [InlineData("wrong-neural-epoch")]
    [InlineData("changed-native")]
    [InlineData("changed-derived")]
    [InlineData("duplicate")]
    [InlineData("wrong-order")]
    public void OnlyOriginalContiguousHeadReceiptsAreAccepted(string condition)
    {
        var peer=NativeArticulatedHeadInputTests.Prepared();
        var body=peer.Host();
        var clock=new PhysicalSampleClock(Session,"full-body-peer","avatar_unity_body",0,body.PhysicsStepMs,0,1000);
        var input=new NativeArticulatedHeadInput(body,clock);
        var before=body.Last;var first=input.ReadAcknowledgedEndpoint();
        body.InitializePassiveInterval(clock);
        var second=input.ReadAcknowledgedEndpoint();var after=body.Last;
        var options=NativeArticulatedBody.Json;
        var replies=JsonSerializer.Deserialize<Wire.Reply[]>(JsonSerializer.Serialize(new[]{before,after},options),options)!;
        var recorded=JsonSerializer.Deserialize<ArticulatedHeadFrame[]>(JsonSerializer.Serialize(new[]{first,second},options),options)!;
        switch(condition)
        {
            case "session":clock=clock with{SessionId=Guid.NewGuid()};break;
            case "baseline":recorded=[second];break;
            case "wrong-neural-epoch":clock=clock with{NeuralEpochMs=1001};break;
            case "changed-native":replies[1].observationsJson+=" ";break;
            case "changed-derived":
                var samples=recorded[1].Samples.ToArray();
                samples[2]=samples[2] with{Kinematics=samples[2].Kinematics with{AccelerationFromStep=7}};
                recorded[1]=recorded[1] with{Samples=samples};break;
            case "duplicate":replies[1]=replies[0];break;
            case "wrong-order":Array.Reverse(recorded);break;
        }
        ArticulatedHeadFrame[] Read()=>NativeArticulatedHeadInput.Reconstruct(clock,peer.ConfigurationJson,replies,recorded);
        if(condition=="complete")Assert.Equal(JsonSerializer.Serialize(recorded),JsonSerializer.Serialize(Read()));
        else
        {
            var error=Record.Exception(()=>{Read();});
            Assert.True(error is ArgumentException or InvalidOperationException,error?.ToString()??"Corruption went undetected.");
        }
        Assert.Single(peer.Commands);
        Assert.Same(second,input.ReadAcknowledgedEndpoint());
    }
}

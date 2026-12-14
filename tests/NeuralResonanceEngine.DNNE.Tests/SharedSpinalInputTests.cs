using System.IO.Compression;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using Rig=NeuralResonanceEngine.DNNE.Tests.ReticulospinalMotorBranchTests;

namespace NeuralResonanceEngine.DNNE.Tests;

// This is a causal wiring test. Both the nucleus drive and the internal
// stress histories are prescribed. No body, balance policy or live service.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class SharedSpinalInputTests
{
    private static readonly string Target=ReticulospinalCircuit.PlantarRecipient(Rig.Source);
    private static readonly JsonSerializerOptions Json=new(){NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals};
    private static T Field<T>(object obj,string name)=>(T)obj.GetType()
        .GetField(name,BindingFlags.Instance|BindingFlags.NonPublic)!.GetValue(obj)!;

    private static AvatarMerkelPacketSource[] Fibres(double epoch=1000,Guid? session=null)=>
        Enumerable.Range(0,2).Select(i=>new AvatarMerkelPacketSource(session??Rig.Session,
            StableNeuralIdentity.Create("shared-heel",i),new((PlantarSide)i,PlantarRegion.HeelMedial),epoch,.25)).ToArray();
    private static ConvergentAfferentInput[] Inputs(AvatarMerkelPacketSource[] fibres,double delay=2.5)=>
        fibres.Select((f,i)=>new ConvergentAfferentInput(f.Source,
            [new(ObservedPlantarOrigin.CutaneousProjection,Target,8+2*i,delay,1,8)])).ToArray();

    private static ObservedAfferentPacket Advance(AvatarMerkelPacketSource f,int end,bool pressure)
    {
        for(long i=f.CompletedSteps;i<end;i++)
            f.Advance(i,pressure && i==0 ? MerkelStressPa.Uniform(1200) : default);
        return f.Seal();
    }

    [Theory]
    [InlineData("foreign-epoch")]
    [InlineData("foreign-session")]
    [InlineData("unknown-recipient")]
    [InlineData("wrong-projection")]
    [InlineData("no-lookahead")]
    [InlineData("duplicate-source")]
    public void RejectsIncompatibleAnatomyBeforeTheFirstSample(string change)
    {
        var fibres=Fibres(change=="foreign-epoch"?999:1000,change=="foreign-session"?Guid.NewGuid():null);
        var input=Inputs(fibres,change=="no-lookahead"?.125:2.5);
        if(change=="duplicate-source")input[1]=input[0];
        if(change=="wrong-projection")input[1]=new(input[1].Source,[input[1].Routes[0] with{ProjectionId=Guid.NewGuid()}]);
        if(change=="unknown-recipient")input[1]=new(input[1].Source,[input[1].Routes[0] with{TargetInstanceKey=Target+"-other"}]);
        Assert.ThrowsAny<ArgumentException>(()=>new Rig.Fixture(plantar:input));
        Assert.All(fibres,f=>Assert.Equal(0,f.CompletedSteps));
    }

    [Fact]
    public void NeitherAnArbitraryBatchNorASecondOwnerCanEnterThePairedReceiver()
    {
        var fibres=Fibres();var inputs=Inputs(fibres);
        using var f=new Rig.Fixture(plantar:inputs);
        var spinal=Field<VestibularProjectionReceiver>(f.Circuit,"_spinal");
        var engine=Field<StructureEngine>(spinal,"_engine");
        var port=Field<IsolatedSpinalProjections>(spinal,"_paired");
        var packet=Advance(fibres[0],1,true);
        var m=inputs[0].Routes[0].Message(packet.Source,Assert.Single(packet.Events));
        Assert.Throws<InvalidOperationException>(()=>{engine.EnqueueSpikeBatchAsync([m]).GetAwaiter().GetResult();});
        Assert.Throws<ArgumentException>(()=>{engine.EnqueuePairedSpinalBatch(port,[m]).GetAwaiter().GetResult();});
        var other=Fibres();
        using var g=new Rig.Fixture(plantar:Inputs(other));
        var another=Field<IsolatedSpinalProjections>(Field<VestibularProjectionReceiver>(g.Circuit,"_spinal"),"_paired");
        Assert.Throws<InvalidOperationException>(()=>{engine.EnqueuePairedSpinalBatch(another,[m]).GetAwaiter().GetResult();});
        Assert.Equal(0,spinal.Capture().Actual.QueuedEvents);
        Assert.Single(f.Circuit.AdmitPlantar(packet).Deliveries);
        Assert.Equal(1,spinal.Capture().Actual.QueuedEvents);
    }

    [Fact]
    public void OriginalUnpairedCircuitDoesNotAdmitPlantarPackets()
    {
        using var f=new Rig.Fixture();
        var before=f.Circuit.Capture().RetainedEvidenceJson;
        Assert.Throws<InvalidOperationException>(()=>f.Circuit.AdmitPlantar(Advance(Fibres()[0],1,true)));
        Assert.Equal(before,f.Circuit.Capture().RetainedEvidenceJson);
    }

    [Fact]
    public void SlowestFibreStopsSpinalTimeBeforeAnUnknownArrivalAndResumesWithoutBackdating()
    {
        var fibres=Fibres();
        using var f=new Rig.Fixture(branch:false,plantar:Inputs(fibres));
        var packet=Advance(fibres[0],48,true);
        var receipt=f.Circuit.AdmitPlantar(packet);
        var arrival=Assert.Single(receipt.Deliveries);
        f.Send(64);
        var retained=f.Circuit.PublishCompleted();
        var state=f.Circuit.Capture().Spinal;
        Assert.Equal(1002.375,state.CompletedThroughMs);
        Assert.Equal(1,state.Actual.QueuedEvents);
        Assert.Equal(0,state.Actual.ReceivingContacts);
        Assert.Same(receipt,f.Circuit.AdmitPlantar(packet));
        var next=Advance(fibres[1],48,false);
        Assert.Throws<InvalidOperationException>(()=>f.Circuit.AdmitPlantar(next));
        Assert.Same(retained,f.Circuit.PublishCompleted());
        f.Circuit.Acknowledge(retained.Sha256);
        Assert.Empty(f.Circuit.AdmitPlantar(next).Deliveries);
        var resumed=f.Circuit.PublishCompleted();
        var actual=Assert.Single(Collect(resumed,StructureId.SpinalCordMotor).SelectMany(d=>
            d.GetProperty("ActualDeliveries").Deserialize<RubralInputDelivery[]>()!),d=>d.OriginalMessageId==arrival.DeliveryId);
        Assert.Equal(arrival.ScheduledArrivalMs,actual.AppliedAtMs);
        Assert.Equal(arrival.ContactId,actual.ReceivingContactId);
        Assert.Equal(0,f.Circuit.Capture().Spinal.Actual.QueuedEvents);
        f.Circuit.Acknowledge(resumed.Sha256);
    }

    private static JsonElement[] Collect(ReticulospinalFrame frame,StructureId structure)
    {
        using var doc=JsonDocument.Parse(frame.CanonicalJson);
        return doc.RootElement.GetProperty("Transfers").EnumerateArray()
            .Where(t=>t.GetProperty("Source").GetInt32()==(int)structure).Select(t=>
            JsonSerializer.Deserialize<JsonElement>(t.GetProperty("Original").GetProperty("CanonicalJson").GetString()!)).ToArray();
    }

    private static void Save(string name,object record)
    {
        string? folder=Environment.GetEnvironmentVariable("NRE_SHARED_SPINAL_EVIDENCE");
        if(string.IsNullOrEmpty(folder))return;
        if(!Path.IsPathFullyQualified(folder))throw new InvalidOperationException("Absolute study folder required.");
        Directory.CreateDirectory(folder);
        using var file=new GZipStream(new FileStream(Path.Combine(folder,name+".json.gz"),FileMode.CreateNew),
            CompressionLevel.Fastest);
        JsonSerializer.Serialize(file,record,Json);
    }

    private static object Trial(string name,bool touch,bool driven,int group)
    {
        var fibres=Fibres();var inputs=Inputs(fibres);
        using var f=new Rig.Fixture(plantar:inputs);
        var admitted=new List<AfferentDeliveryEvidence>();
        var packets=new List<ObservedAfferentPacket>();
        for(int k=0;k<200;k+=group)
        foreach(var source in group==1 ? fibres : fibres.Reverse())
        {
            var packet=Advance(source,Math.Min(k+group,200),touch);
            var receipt=f.Circuit.AdmitPlantar(packet);
            Assert.Same(receipt,f.Circuit.AdmitPlantar(packet));
            source.Acknowledge(receipt.PacketFingerprint);
            packets.Add(packet);admitted.AddRange(receipt.Deliveries);
        }
        var vn=f.Send(320,driven);
        var recurrent=f.Circuit.PublishCompleted();
        var status=f.Circuit.Capture();
        Assert.False(recurrent.MoreKnownWork);
        f.Circuit.Acknowledge(recurrent.Sha256);
        var output=f.DrainMotor();
        var motor=f.Circuit.Motor!.Capture();
        Save(name+"-raw",new{touch,driven,group,packets,admitted,vn,recurrent,output,motor,BodyCommands=0});
        var spinal=Collect(recurrent,StructureId.SpinalCordMotor);
        var reticular=Collect(recurrent,StructureId.ReticularFormation);
        var deliveries=spinal.SelectMany(e=>e.GetProperty("ActualDeliveries").Deserialize<RubralInputDelivery[]>()!).ToArray();
        var learned=spinal.SelectMany(e=>e.GetProperty("Plantar").GetProperty("Learning").Deserialize<ContactLearningObservation[]>()!).ToArray();
        var traces=spinal.SelectMany(e=>e.GetProperty("Plantar").GetProperty("Targets").Deserialize<ConvergentTickReading[]>()!).ToArray();
        Assert.Equal(status.Spinal.CompletedTicks,traces.LongLength);
        Assert.Equal(touch?2:0,admitted.Count);
        Assert.Equal(admitted.Count,learned.Length);
        Assert.Equal(admitted.Count,deliveries.Count(d=>JsonSerializer.Deserialize<SpikeMessage>(d.OriginalJson)!.SourceStructure==StructureId.SomaticAfferents));
        foreach(var a in admitted)
        {
            var d=Assert.Single(deliveries,d=>d.OriginalMessageId==a.DeliveryId);
            var l=Assert.Single(learned,l=>l.MessageId==a.DeliveryId);
            Assert.Equal(a.TargetCell,d.ActualTargetIndex);
            Assert.Equal(a.ContactId,d.ReceivingContactId);
            Assert.Equal(a.ContactId,l.ContactId);
            Assert.Equal(a.SourceTimeMs+2.5,d.AppliedAtMs);
            Assert.Equal(d.ArrivalAtMs,d.AppliedAtMs);
            Assert.Equal(d.AppliedAtMs,l.ProcessedMs);
            Assert.Equal(l.Before.Where(c=>c.ContactId!=l.ContactId),l.After.Where(c=>c.ContactId!=l.ContactId));
        }
        if(driven)
        {
            var ids=deliveries.Select(d=>JsonSerializer.Deserialize<SpikeMessage>(d.OriginalJson)!.SourceStructure).ToArray();
            Assert.Contains(StructureId.VestibularNuclei,ids);
            Assert.Contains(StructureId.ReticularFormation,ids);
            Assert.True(motor.Cells.Sum(c=>c.Cell.AdmittedEvents)>0);
        }
        Assert.Null(motor.Failure);
        Assert.All(motor.Cells,c=>Assert.False(c.Faulted));
        var result=new{deliveries,learned,traces,Spinal=status.Spinal.Actual.CellStateJson,
            Reticular=status.Reticular.Actual.CellStateJson,Motor=motor.Cells,
            SpinalSteps=spinal.SelectMany(e=>e.GetProperty("ReceiverStepJson").EnumerateArray()).ToArray(),
            ReticularSteps=reticular.SelectMany(e=>e.GetProperty("ReceiverStepJson").EnumerateArray()).ToArray()};
        Save(name,new{touch,driven,group,packets,admitted,result,BodyCommands=0});
        // The two executions mint fresh GUIDs for recurrent messages.
        // Validate them in their own capture. Keep contact and source IDs,
        // timing, chemistry and every neuronal value in the comparison.
        string CanonicalStep(JsonElement element)
        {
            var step=JsonSerializer.Deserialize<StructureStepResult>(element.GetString()!,Json)!;
            foreach(var spike in step.OutboundSpikes)
            {
                Assert.NotEqual(Guid.Empty,spike.MessageId);
                spike.MessageId=Guid.Empty;
            }
            return JsonSerializer.Serialize(step,Json);
        }
        RubralInputDelivery CanonicalContact(RubralInputDelivery d)
        {
            var spike=JsonSerializer.Deserialize<SpikeMessage>(d.OriginalJson)!;
            Assert.NotEqual(Guid.Empty,spike.MessageId);
            Assert.Equal(d.OriginalMessageId,spike.MessageId);
            if(spike.SourceStructure==StructureId.SomaticAfferents)return d;
            spike.MessageId=Guid.Empty;
            return d with{OriginalMessageId=Guid.Empty,OriginalJson=JsonSerializer.Serialize(spike)};
        }
        return new{deliveries=deliveries.Select(CanonicalContact).ToArray(),learned,traces,
            result.Spinal,result.Reticular,result.Motor,SpinalSteps=result.SpinalSteps.Select(CanonicalStep).ToArray(),
            ReticularSteps=result.ReticularSteps.Select(CanonicalStep).ToArray()};
    }

    [Theory]
    [InlineData(false,false)]
    [InlineData(false,true)]
    [InlineData(true,false)]
    [InlineData(true,true)]
    public void BothInputsReachOnePopulationWithTheDetailedMotorBranch(bool touch,bool driven)
    {
        string name=(touch?"touch":"cut")+(driven?"-driven":"-quiet");
        var result=Trial(name,touch,driven,17);
        if(touch&&driven)
        {
            var split=Trial("touch-driven-split",touch,driven,1);
            Assert.Equal(JsonSerializer.Serialize(result,Json),JsonSerializer.Serialize(split,Json));
        }
    }
}

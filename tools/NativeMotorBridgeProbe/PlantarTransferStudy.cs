#nullable enable
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using Wire=Nre.UnityWorld.ArticulatedTendonWire;

internal static class PlantarTransferStudy
{
    private const string Instance="isolated-plantar-spinal-landing";
    private const double Delay=2.5;
    private static readonly JsonSerializerOptions Json=new(NativeArticulatedBody.Json)
        { AllowDuplicateProperties=false,Converters={new JsonStringEnumConverter()} };
    private static readonly JsonSerializerOptions Points=new(Json)
        { RespectRequiredConstructorParameters=true,PropertyNameCaseInsensitive=false };

    private static void Require(bool ok,string reason)
    {
        if(!ok)throw new InvalidDataException(reason);
    }
    private static StreamWriter Writer(string path)=>new(new FileStream(path,FileMode.CreateNew),new UTF8Encoding(false,true));


    internal static void Run(string input,string output)
    {
        Require(Path.IsPathFullyQualified(input)&&Path.IsPathFullyQualified(output)&&Directory.Exists(input)&&
            !File.Exists(output)&&!Directory.Exists(output),"Frozen drops and new output required.");
        Directory.CreateDirectory(output);
        foreach(string name in new[]{"drop","half-step","repeat"})
        {
            string path=Path.Combine(input,"native",name);
            var clock=JsonSerializer.Deserialize<PhysicalSampleClock>(File.ReadAllText(Path.Combine(path,"clock.json")),Json)!;
            var raw=File.ReadAllBytes(Path.Combine(path,"input.json"));
            var config=JsonSerializer.Deserialize<Wire.Configuration>(raw,Json)!;
            string hash=Convert.ToHexString(SHA256.HashData(raw));
            int steps=name=="half-step" ? 100 : 50;
            int divisions=name=="half-step" ? 16 : 32;
            Require(clock.SessionId.ToString("N")==config.sessionId && clock.PhysicsStepMs==Wire.StepMs(config) &&
                clock.PhysicalEpochMs==0 && clock.NeuralEpochMs==1000,"Body clock changed.");
            var frames=File.ReadLines(Path.Combine(path,"acknowledged.jsonl")).Select((line,k)=>
            {
                var reply=JsonSerializer.Deserialize<Wire.Reply>(line,Json)!;
                Wire.Validate(reply,config,hash);
                Require(reply.physicsStep==k && reply.sequence==(k<=1?k:2*k) &&
                    reply.operation==(k==0?"hello":k==1?"prelude":"inspect"),"Missing or reordered endpoint.");
                string file=Path.Combine(path,"tendon-bridge",$"plantar-{k:D6}.json");
                var sample=JsonSerializer.Deserialize<PlantarPointEndpoint>(File.ReadAllText(file),Points)!;
                return (sample,reply.stateHash,reply.observationsHash);
            }).ToArray();
            Require(frames.Length==steps+1,"Missing original observations.");
            foreach(var (depth,inset,cut) in new[]{(1,15,false),(2,15,false),(1,30,false),(2,30,false),(2,15,true)})
            {
                string label=$"{name}-d{depth}-i{inset}"+(cut?"-cut":"");
                string folder=Path.Combine(output,label);
                Directory.CreateDirectory(folder);
                Console.WriteLine("Saved plantar loads to spinal cells "+label);
                var inputOwner=new AvatarPlantarStressInput(clock,new(depth*.001,inset*.001));
                var receipts=frames.Select((f,k)=>
                {
                    var receipt=inputOwner.Publish(f.sample,k,f.stateHash,f.observationsHash);
                    Require(ReferenceEquals(receipt,inputOwner.Publish(f.sample,k,f.stateHash,f.observationsHash)),
                        "Exact retry consumed a second physical observation.");
                    return receipt;
                }).ToArray();
                File.WriteAllLines(Path.Combine(folder,"loads.jsonl"),receipts.Select(r=>JsonSerializer.Serialize(r)));
                // Two sensory resolutions share the same held physical inputs.
                // The last observation is retained without predicting a future interval.
                var session=StableNeuralIdentity.Create("plantar-landing",clock.SessionId,depth,inset,cut);
                var cells=receipts[0].Fields.Select(s=>StableNeuralIdentity.Create("sole-field-v1",
                    s.Field.Side,s.Field.Region,depth,inset)).ToArray();
                Relay(folder,receipts,clock,cells,session,divisions,cut);
                Refine(folder,receipts,clock,cells,session,divisions*2,cut);
            }
        }
    }

    private static void Refine(string folder,PlantarStressReceipt[] data,PhysicalSampleClock clock,Guid[] cells,
        Guid session,int divisions,bool cut)
    {
        using var writer=Writer(Path.Combine(folder,"refined.jsonl"));
        var fibres=data[0].Fields.Select((f,i)=>new AvatarMerkelFibre(session,cells[i],f.Field,clock.NeuralEpochMs,
            clock.PhysicsStepMs/divisions)).ToArray();
        for(int k=0;k<data.Length-1;k++)
        {
            for(int step=k*divisions;step<(k+1)*divisions;step++)
            for(int i=0;i<fibres.Length;i++)
            {
                var r=fibres[i].Advance(step,cut ? default : data[k].Fields[i].Pascals);
                if (r.Spike is not null || step+1==(k+1)*divisions)
                    writer.WriteLine(JsonSerializer.Serialize(new {k,i,r}));
            }
        }
    }

    private static void Relay(string folder,PlantarStressReceipt[] data,PhysicalSampleClock clock,Guid[] cells,
        Guid session,int divisions,bool cut)
    {
        double dt=clock.PhysicsStepMs/divisions;
        var fibres=data[0].Fields.Select((f,i)=>new AvatarMerkelPacketSource(session,cells[i],f.Field,
            clock.NeuralEpochMs,dt,divisions)).ToArray();
        var ingress=new ConvergentAfferentIngress(data[0].Fields.Select((f,i)=>new ConvergentAfferentInput(fibres[i].Source,
            [new(ObservedPlantarOrigin.CutaneousProjection,Instance,8+2*(int)f.Field.Side+(int)f.Field.Region/2,Delay,1f,8f)])));
        File.WriteAllText(Path.Combine(folder,"sources.json"),JsonSerializer.Serialize(new
        {
            Session=session,ingress.Fingerprint,ingress.Inputs,clock,dt,Delay,divisions,cut,cells
        }));
        string? prior=Environment.GetEnvironmentVariable("SERVICE_INSTANCE");
        string? state=Environment.GetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR");
        try
        {
            Environment.SetEnvironmentVariable("SERVICE_INSTANCE",Instance);
            Environment.SetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR",Path.Combine(folder,"fresh"));
            using var receiver=new StructureEngine(new(StructureId.SpinalCordMotor,"Izhikevich","STDP",
                "Isolated spinal contact test with no effector connection.",new(1,4)),null,diagnosticAfferentConvergence:ingress);
            using var packets=Writer(Path.Combine(folder,"packets.jsonl"));
            using var deliveries=Writer(Path.Combine(folder,"deliveries.jsonl"));
            using var contacts=Writer(Path.Combine(folder,"contacts.jsonl"));
            using var targets=Writer(Path.Combine(folder,"targets.jsonl"));
            using var events=Writer(Path.Combine(folder,"events.jsonl"));
            using var outgoing=Writer(Path.Combine(folder,"outgoing.jsonl"));
            using var traces=Writer(Path.Combine(folder,"endpoints.jsonl"));
            int spikes=0,actual=0,learned=0,admitted=0,ticks=0,packetCount=0,outCount=0;
            receiver.RubralInputObserver=d=>
            {
                deliveries.WriteLine(JsonSerializer.Serialize(d));actual++;
                var m=JsonSerializer.Deserialize<SpikeMessage>(d.OriginalJson)!;
                Require(d.AppliedAtMs==d.ArrivalAtMs&&m.SourceStructure==StructureId.SomaticAfferents&&
                    m.TargetStructure==StructureId.SpinalCordMotor&&m.ProjectionId==ObservedPlantarOrigin.CutaneousProjection&&
                    m.SpikeType==SpikeTypeEnum.ACTION_POTENTIAL&&m.Neurotransmitter==NTEnum.GLUTAMATE&&
                    !m.IsFeedback&&!m.IsSyntheticBackground&&!WithdrawalReflexTopology.IsEvokedWithdrawalInput(m)&&
                    !RightingReflexTopology.IsEvokedRightingInput(m),"Late, synthetic or mislabeled touch input.");
            };
            receiver.ContactLearningObserver=d=>{contacts.WriteLine(JsonSerializer.Serialize(d));learned++;};

            for(int k=0;k<data.Length-1;k++)
            {
                var held=data[k];
                Require(held.AvailableAtMs==clock.NeuralEpochMs+ticks*dt && held.UntilMs==data[k+1].AvailableAtMs,
                    "Cannot backdate a measured reaction or skip an unobserved interval.");
                for(int step=k*divisions;step<(k+1)*divisions;step++)
                for(int i=0;i<fibres.Length;i++)
                {
                    var r=fibres[i].Advance(step,cut ? default : held.Fields[i].Pascals);
                    Require(r.StartMs>=held.AvailableAtMs && r.EndMs<=held.UntilMs,"Source exceeded held interval.");
                    if(r.Spike is { } spike)
                    {
                        events.WriteLine(JsonSerializer.Serialize(new{k,i,spike}));
                        spikes++;
                    }
                    traces.WriteLine(JsonSerializer.Serialize(new{k,i,r}));
                }
                // Silence also advances every input horizon. Packets cannot
                // depend on a later measurement at the end of this interval.
                for(int j=0;j<fibres.Length;j++)
                {
                    var f=fibres[k%2==0?j:fibres.Length-1-j];
                    var packet=f.Seal();
                    var wire=JsonSerializer.Deserialize<ObservedAfferentPacket>(JsonSerializer.Serialize(packet))!;
                    Require(wire.Fingerprint==packet.Fingerprint,"Packet identity changed in transit.");
                    var receipt=receiver.EnqueueConvergentAfferentPacketAsync(wire).GetAwaiter().GetResult();
                    Require(ReferenceEquals(receipt,receiver.EnqueueConvergentAfferentPacketAsync(packet).GetAwaiter().GetResult())&&
                        receipt.TargetSafeThroughMs==ingress.SafeThroughMs,"Retry or arrival horizon changed.");
                    packets.WriteLine(JsonSerializer.Serialize(new{Cell=packet.Source.CellId,packet.StartingStep,
                        packet.CompletedStep,packet.Events,packet.Fingerprint,Receipt=receipt}));
                    admitted+=receipt.Deliveries.Count;
                    f.Acknowledge(receipt.PacketFingerprint);packetCount++;
                }
                while(ticks<(k+1)*divisions)
                {
                    double time=clock.NeuralEpochMs+(ticks+1)*dt;
                    Require(time<ingress.SafeThroughMs,"Tick beyond any source's completed horizon.");
                    var result=receiver.ProcessStepAsync(new(++ticks,time,dt,new(),new Dictionary<BrainRhythm,double>(),0,
                        NeuralSubstrates:NeuralSubstrateSupply.ReferenceBath),0).GetAwaiter().GetResult();
                    targets.WriteLine(JsonSerializer.Serialize(receiver.ReadConvergentTargets(ticks,time)));
                    foreach(var message in result.OutboundSpikes)
                    {
                        outgoing.WriteLine(JsonSerializer.Serialize(message));outCount++;
                    }
                }

            }
            var end=receiver.ObserveIsolatedProjectionRecipient();
            File.WriteAllText(Path.Combine(folder,"summary.json"),JsonSerializer.Serialize(new
            {
                spikes,admitted,actual,learned,ticks,packetCount,outCount,end.QueuedEvents,end.ReceivingContacts,
                end.CompletedTick,Progress=ingress.Capture(),LiveBody=false,Commands=0
            }));
            Require(spikes==admitted && actual==learned && actual+end.QueuedEvents==admitted &&
                ticks==(data.Length-1)*divisions && ticks==end.CompletedTick && (!cut || spikes==0),
                "Incomplete plantar event or clock accounting.");
            Console.WriteLine($"Events {spikes}, applied {actual}, retained beyond observation {end.QueuedEvents}.");
        }
        finally
        {
            Environment.SetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR",state);
            Environment.SetEnvironmentVariable("SERVICE_INSTANCE",prior);
        }
    }
}

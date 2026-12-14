#nullable enable
using System.Text;
using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;

internal static class PlantarIngressStudy
{
    private const string Instance="isolated-plantar-spinal-replay";
    private const double Epoch=1000, Dt=.25, Delay=2.5;
    private const int Steps=1824*4;
    private sealed record History(string Name, PlantarField Field, Guid Cell, int Target, string[] Lines);
    private static readonly Guid Session=StableNeuralIdentity.Create("prescribed-internal-stress",AvatarMerkelFibre.Version);
    private static void Require(bool ok,string reason)
    {
        if(!ok)throw new InvalidDataException(reason);
    }
    private static StreamWriter Writer(string path)=>new(new FileStream(path,FileMode.CreateNew),new UTF8Encoding(false,true));

    internal static void Run(string input,string output)
    {
        Require(Path.IsPathFullyQualified(input)&&Path.IsPathFullyQualified(output)&&Directory.Exists(input)&&
            !File.Exists(output)&&!Directory.Exists(output),"Frozen fibre input and new directory required.");
        using var trials=JsonDocument.Parse(File.ReadAllText(Path.Combine(input,"stimuli.json")));
        var histories=trials.RootElement.EnumerateArray().Select(t=>
        {
            string name=t.GetProperty("Name").GetString()!;
            Require(name.Length>0&&name.All(c=>char.IsAsciiLetterOrDigit(c)||c=='-'),"Invalid trial name.");
            var field=new PlantarField((PlantarSide)t.GetProperty("Side").GetInt32(),(PlantarRegion)t.GetProperty("Region").GetInt32());
            var cell=StableNeuralIdentity.Create("merkel-fixture",name,field.Side,field.Region);
            var lines=File.ReadAllLines(Path.Combine(input,"fibre",name+"-4.jsonl"));
            // Two declared heel/forefoot test recipients per side. No motor mapping.
            int target=8+2*(int)field.Side+(int)field.Region/2;
            return new History(name,field,cell,target,lines);
        }).ToArray();
        Require(histories.Length==7&&histories.Select(h=>h.Cell).Distinct().Count()==7&&
            histories.Sum(h=>h.Lines.Length)==11192&&histories.Max(h=>h.Lines.Length)==7280,"Incomplete source histories.");
        Directory.CreateDirectory(output);
        foreach(int partition in new[]{1,17})
            Replay(histories,Path.Combine(output,"batch-"+partition),partition);
    }

    private static void Replay(History[] histories,string folder,int partition)
    {
        Directory.CreateDirectory(folder);
        var fibres=histories.Select(h=>new AvatarMerkelPacketSource(Session,h.Cell,h.Field,Epoch,Dt,partition)).ToArray();
        var ingress=new ConvergentAfferentIngress(histories.Select((h,i)=>new ConvergentAfferentInput(fibres[i].Source,
            [new(ObservedPlantarOrigin.CutaneousProjection,Instance,h.Target,Delay,1f,8f)])));
        File.WriteAllText(Path.Combine(folder,"sources.json"),JsonSerializer.Serialize(new
        {
            ingress.Fingerprint,ingress.Inputs,Epoch,Dt,Delay,Steps,partition,
            Trials=histories.Select(h=>new{h.Name,h.Cell,h.Target,SavedRows=h.Lines.Length})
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
            int saved=0,spikes=0,actual=0,learned=0,admitted=0,ticks=0,packetCount=0,outCount=0;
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
            // The original episodes are independent prescribed stimuli. Align their
            // starts for this convergence experiment. Continue each completed release
            // at explicitly zero stress to test for after-discharge. Never pad events.
            for(int step=0;step<Steps;step++)
            {
                for(int i=0;i<fibres.Length;i++)
                {
                    var history=histories[i];bool original=step<history.Lines.Length;
                    var stress=original?JsonSerializer.Deserialize<MerkelFibreReceipt>(history.Lines[step])!.Input:default;
                    var row=fibres[i].Advance(step,stress);
                    if(original)
                    {
                        Require(JsonSerializer.Serialize(row)==history.Lines[step],$"Original fibre diverged: {history.Name} step {step}");
                        saved++;
                    }
                    if(row.Spike is { } spike)
                    {
                        events.WriteLine(JsonSerializer.Serialize(new{history.Name,original,spike}));
                        spikes++;
                    }
                }
                if((step+1)%partition!=0&&step+1!=Steps)continue;
                // Reverse admission order in the larger partition. Do not advance
                // the target until every input, including silence, is represented.
                for(int j=0;j<fibres.Length;j++)
                {
                    var f=fibres[partition==1?j:fibres.Length-1-j];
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
                while(ticks<step+1)
                {
                    double time=Epoch+(ticks+1)*Dt;
                    Require(time<ingress.SafeThroughMs,"Tick beyond any source's completed horizon.");
                    var result=receiver.ProcessStepAsync(new(++ticks,time,Dt,new(),new Dictionary<BrainRhythm,double>(),0,
                        NeuralSubstrates:NeuralSubstrateSupply.ReferenceBath),0).GetAwaiter().GetResult();
                    targets.WriteLine(JsonSerializer.Serialize(receiver.ReadConvergentTargets(ticks,time)));
                    foreach(var message in result.OutboundSpikes)
                    {
                        outgoing.WriteLine(JsonSerializer.Serialize(message));outCount++;
                    }
                }
                if(ticks%1024==0)Console.WriteLine($"Batch {partition}, {ticks} / {Steps} spinal ticks.");
            }
            var end=receiver.ObserveIsolatedProjectionRecipient();
            File.WriteAllText(Path.Combine(folder,"summary.json"),JsonSerializer.Serialize(new
            {
                saved,spikes,admitted,actual,learned,ticks,packetCount,outCount,end.QueuedEvents,end.ReceivingContacts,
                end.CompletedTick,Progress=ingress.Capture(),LiveBody=false,Commands=0
            }));
            Require(saved==11192&&spikes==64&&spikes==admitted&&admitted==actual&&learned==actual&&
                ticks==Steps&&end.QueuedEvents==0&&end.ReceivingContacts==5&&end.CompletedTick==ticks,
                "Incomplete original event, receiving contact or queue accounting.");
            Console.WriteLine($"Batch {partition}: {saved} original steps, {actual} applied events, {end.ReceivingContacts} contacts.");
        }
        finally
        {
            Environment.SetEnvironmentVariable("NRE_SYNAPSE_STATE_DIR",state);
            Environment.SetEnvironmentVariable("SERVICE_INSTANCE",prior);
        }
    }
}

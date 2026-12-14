#nullable enable
using System.IO.Compression;
using System.Text;
using System.Text.Json;
using NRE.SimAvatar;

// Read only the complete saved displacements. The original clock, identities,
// state, membrane equations and event observer must reproduce the retained trace.
internal static partial class NativeActiveCanalSource
{
    private sealed class TransferTrace
    {
        internal readonly AvatarVestibularAfferentDynamics Cell;
        internal readonly AvatarAfferentEventObserver Observer;
        internal readonly Guid Id;
        private readonly Dictionary<string,int> index;
        private readonly int met;
        internal long Steps { get; private set; }

        internal TransferTrace(JsonElement source,Fixture fixture)
        {
            var original=source.GetProperty("Neuronal").Deserialize<AvatarAfferentDynamicsState>()!;
            Id=original.CellId;
            var site=source.GetProperty("Site").Deserialize<AvatarAfferentObservationSite>()!;
            var f=fixture.Sensory;
            var t=f.Topology;
            var spatial=new AvatarCleftSpatialCoupling(t.HairCellId,t.HairApicalPf,t.HairPerilymphPf,
                t.Material,t.Compartments,t.Connections);
            var membranes=new AvatarVestibularCleftMembranes(new(spatial,t.Reservoir,t.Faces),f.HairParameters,f.CalyxParameters);
            var c=fixture.CableTopology;
            var cable=new AvatarAfferentCable(c.Nodes,c.Edges,c.Terminals,AvatarSodiumActivationContinuation.EndpointHold);
            var joint=new AvatarVestibularCleftAfferent(membranes,cable,fixture.Attachments);
            Cell=new(original.SessionId,Id,joint,original.Settings,f.HairMv,f.PerilymphMv,
                f.States,f.Inputs.Select(s=>new AvatarCleftGateState(s.Id,s.HairGates,s.CalyxGates)).ToArray(),
                fixture.CableStates,original.EpochMs);
            Observer=new(Cell,site);
            if (original.CompletedSteps!=0 || f.Inputs.Any(s=>s.AxonOutgoingPa!=0) ||
                JsonSerializer.Serialize(original)!=JsonSerializer.Serialize(Cell.Capture()) ||
                site.CableNodeId!="node2-000" || site.ThresholdMv!=0 ||
                Observer.Source!=source.GetProperty("Source").Deserialize<NeuralResonanceEngine.Protocol.ObservedAfferentSource>())
                throw new InvalidDataException("Loaded state, physical identity or observation changed.");
            index=original.StateLabels.Select((key,i)=>(key,i)).ToDictionary(p=>p.key,p=>p.i);
            met=Array.IndexOf(original.LedgerLabels,"metOutwardChargeFc");
            if (met<0) throw new InvalidDataException("Missing transduction ledger.");
        }

        internal void Step(JsonElement row,StreamWriter writer)
        {
            if (row.GetArrayLength()!=9 || row[1].GetInt64()!=Steps+1 || row[0].GetGuid()!=Id)
                throw new InvalidDataException("Reordered saved input.");
            var receipt=Observer.AdvanceNext(Steps,row[3].GetDouble());
            var state=Cell.Capture();
            double V(string key)=>state.Values[index[key]];
            var sample=Cell.ObserveEndpointCurrents();
            var port=sample.Transfers.Single();
            if (sample.Sensory.Membranes.Count!=2 || port.TerminalId!="calyx" || port.CleftCompartmentId!="p00" ||
                port.CalyxToCablePa!=-port.CableToCalyxPa || sample.InterfaceChargeResidualPa!=0 ||
                state.CompletedSteps!=Steps+1 || state.TimeMs!=row[2].GetDouble() ||
                V("hairMv")-state.PerilymphMv!=row[4].GetDouble() ||
                receipt.Interval.EndMv!=row[5].GetDouble() || (receipt.Event is not null)!=row[6].GetBoolean() ||
                V("p00/calyxMv")-state.PerilymphMv!=row[7].GetDouble() || state.Ledgers[met]!=row[8].GetDouble())
                throw new InvalidDataException($"Trace or cable port mismatch for {Id} at {Steps+1}.");
            object Patch(AvatarCleftLocalMembraneEvaluation m)
            {
                string id=m.Id;
                return new {m.Id,CleftMv=V(id+"/cleftMv"),CalyxMv=V(id+"/calyxMv"),
                    m.HairMembraneVoltageMv,Gate=V(id+"/hairCalcium"),m.HairGateDerivatives.CalciumPerMs,
                    m.HairCurrents.CalciumPa,PotassiumMm=V(id+"/potassiumMm")};
            }
            writer.WriteLine(JsonSerializer.Serialize(new {Id,state.CompletedSteps,state.TimeMs,
                receipt.BundleDisplacementNanometers,HairMv=V("hairMv"),AxonMv=receipt.Interval.EndMv,
                CableEntryMv=V("axon/unmyelinated-000/potentialMv"),port.CalyxToCablePa,
                sample.Sensory.MetCurrentPa,MetChargeFc=state.Ledgers[met],Event=receipt.Event is not null,
                Patches=sample.Sensory.Membranes.Select(Patch).ToArray()}));
            Steps++;
        }
    }

    internal static void RunTransfer(string input,string output)
    {
        if (!Path.IsPathFullyQualified(input)||!Path.IsPathFullyQualified(output)||!Directory.Exists(input)||Directory.Exists(output))
            throw new ArgumentException("Require the preserved input folder and a fresh absolute output folder.");
        using var protocol=JsonDocument.Parse(File.ReadAllText(Path.Combine(input,"protocol/inputs/sensory.json")));
        var fixture=protocol.RootElement.GetProperty("fixture").Deserialize<Fixture>(Json)!;
        string original=Path.Combine(input,"replay/half-step");
        using var initial=JsonDocument.Parse(File.ReadAllText(Path.Combine(original,"initial.json")));
        var traces=initial.RootElement.GetProperty("Sources").EnumerateArray().Select(s=>new TransferTrace(s,fixture))
            .ToDictionary(s=>s.Id);
        if(traces.Count!=4) throw new InvalidDataException("Incomplete sensory population.");
        Directory.CreateDirectory(output);
        using var stream=new StreamReader(new GZipStream(File.OpenRead(Path.Combine(original,"sensory.jsonl.gz")),CompressionMode.Decompress));
        using var writer=new StreamWriter(new GZipStream(new FileStream(Path.Combine(output,"transfer.jsonl.gz"),FileMode.CreateNew),
            CompressionLevel.Fastest),new UTF8Encoding(false,true));
        int count=0;
        try
        {
            while(stream.ReadLine() is string line)
            {
                using var doc=JsonDocument.Parse(line);
                var row=doc.RootElement;
                traces[row[0].GetGuid()].Step(row,writer);
                if(++count%16384==0)
                {
                    writer.Flush();
                    Console.WriteLine($"Recorded sensory replay {count} / 540672");
                }
            }
            if(count!=540672 || traces.Values.Any(t=>t.Steps!=135168))
                throw new InvalidDataException("Incomplete saved source coverage.");
        }
        finally
        {
            writer.Flush();
            using var file=new FileStream(Path.Combine(output,"final.json"),FileMode.CreateNew);
            JsonSerializer.Serialize(file,new {Rows=count,Sources=traces.Values.Select(t=>new {t.Id,t.Steps,
                Neuronal=t.Cell.Capture(),Observer=t.Observer.Capture()}).ToArray(),PacketsSent=0,MotorCommands=0});
        }
    }
}

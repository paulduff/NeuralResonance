#nullable enable
using System.Text;
using System.Text.Json;
using NRE.SimAvatar;

// Reuse the recorded fixture parser. Only this probe constructs a test pulse.
// Nothing here publishes a packet or supplies an event to DNNE.
internal static partial class NativeActiveCanalSource
{
    private sealed record CurrentCase(string Name,Guid Session,Guid Cell,int Scale,int Pa,bool Block);
    private sealed record CurrentSchedule(double EpochMs,double ReferenceStepMs,CurrentCase[] Cases);

    internal static void RunCurrentStudy(string original,string schedule,string output)
    {
        if(!Path.IsPathFullyQualified(output)||Directory.Exists(output)) throw new IOException("Use a new absolute output folder.");
        using var doc=JsonDocument.Parse(File.ReadAllText(original));
        var p=doc.RootElement;
        if(p.GetProperty("observationNode").GetString()!="node2-000"||p.GetProperty("thresholdMv").GetDouble()!=0||
            p.GetProperty("activationPolicy").GetString()!="EndpointHold") throw new InvalidDataException("Observer or gate policy changed.");
        var f=p.GetProperty("fixture").Deserialize<Fixture>(Json)!;
        var settings=p.GetProperty("nonlinearSettings").Deserialize<Settings>(Json)!;
        var protocol=JsonSerializer.Deserialize<CurrentSchedule>(File.ReadAllText(schedule),Json)!;
        if(protocol.Cases.Length!=16||protocol.Cases.Select(x=>x.Name).Distinct().Count()!=16||
           protocol.Cases.Select(x=>x.Session).Distinct().Count()!=16||
           protocol.Cases.Any(x=>x.Pa is not (0 or 100 or 400 or 1600)||x.Scale is not (1 or 2)||
             x.Name!=$"i{x.Pa}-s{x.Scale}-"+(x.Block?"blocked":"active"))) throw new InvalidDataException("Unexpected pulse conditions.");
        Directory.CreateDirectory(output);
        var failures=new List<Exception>();
        foreach(var c in protocol.Cases)
        {
            var dest=Path.Combine(output,c.Name); Directory.CreateDirectory(dest);
            Console.WriteLine("ISOLATED AFFERENT CURRENT "+c.Name);
            try { CurrentTrace(dest,c,protocol,f,settings); }
            catch(Exception e)
            {
                File.WriteAllText(Path.Combine(dest,"failure.txt"),e.ToString());
                Console.WriteLine(c.Name+" failed. Preserving evidence and continuing the independent conditions.");
                failures.Add(e);
            }
        }
        if(failures.Count>0) throw new AggregateException(failures);
    }

    private static void CurrentTrace(string dest,CurrentCase c,CurrentSchedule plan,Fixture fixture,Settings s)
    {
        var f=fixture.Sensory;var t=f.Topology;
        if(f.Inputs.Any(x=>x.AxonOutgoingPa!=0)) throw new InvalidDataException("Unaccounted calyx input.");
        var spatial=new AvatarCleftSpatialCoupling(t.HairCellId,t.HairApicalPf,t.HairPerilymphPf,t.Material,t.Compartments,t.Connections);
        var membranes=new AvatarVestibularCleftMembranes(new(spatial,t.Reservoir,t.Faces),f.HairParameters,f.CalyxParameters);
        var nodes=fixture.CableTopology.Nodes.Select(n=>c.Block
            ? n with {Membrane=n.Membrane with {SodiumMaximumNsPerSquareMicrometer=0}} : n).ToArray();
        var cable=new AvatarAfferentCable(nodes,fixture.CableTopology.Edges,fixture.CableTopology.Terminals,AvatarSodiumActivationContinuation.EndpointHold);
        var kernel=new AvatarVestibularCleftAfferent(membranes,cable,fixture.Attachments);
        var pulse=new AvatarVestibularAfferentDynamics.TestPulse("heminode-000",512*c.Scale,1536*c.Scale,c.Pa);
        var model=new AvatarVestibularAfferentDynamics(pulse,c.Session,c.Cell,kernel,
            new(plan.ReferenceStepMs/c.Scale,s.VoltageAbsoluteToleranceMv,s.IonAbsoluteToleranceMm,s.GateAbsoluteTolerance,
                s.RelativeTolerance,s.MaximumNewtonIterations,s.MaximumLineSearchHalvings),f.HairMv,f.PerilymphMv,
            f.States,f.Inputs.Select(x=>new AvatarCleftGateState(x.Id,x.HairGates,x.CalyxGates)).ToArray(),fixture.CableStates,plan.EpochMs);
        var observer=new AvatarAfferentEventObserver(model,new("isolated-current-probe","electrical-control","node2-000",0));
        var first=model.Capture();
        var ids=cable.Nodes.Select(n=>n.Id).ToArray();
        var indices=ids.Select(id=>Array.IndexOf(first.StateLabels,"axon/"+id+"/potentialMv")).ToArray();
        void Save(string name,object data)
        {
            using var stream=new FileStream(Path.Combine(dest,name),FileMode.CreateNew);
            JsonSerializer.Serialize(stream,data);
        }
        Save("initial.json",new {Case=c,Pulse=pulse,Nodes=cable.Nodes,Initial=first,Site=observer.Capture().Site});
        using var trace=new StreamWriter(new FileStream(Path.Combine(dest,"samples.jsonl"),FileMode.CreateNew),new UTF8Encoding(false));
        try
        {
            for(int i=0;i<5120*c.Scale;i++)
            {
                var receipt=observer.AdvanceNext(i,0);
                var state=model.Capture();
                trace.WriteLine(JsonSerializer.Serialize(new {state.CompletedSteps,state.TimeMs,ChargeFc=state.Ledgers[^1],
                    VoltageMv=indices.Select(index=>state.Values[index]-state.PerilymphMv).ToArray(),
                    receipt.Interval,receipt.Event}));
                if((i+1)%(1024*c.Scale)==0) { trace.Flush(); Console.WriteLine($"  {i+1} / {5120*c.Scale} steps"); }
            }
        }
        finally
        {
            trace.Flush();
            Save("final.json",new {Final=model.Capture(),Observer=observer.Capture(),PacketsSent=0,MotorCommands=0});
        }
    }
}

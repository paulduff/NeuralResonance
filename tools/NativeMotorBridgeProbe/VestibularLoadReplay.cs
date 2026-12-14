#nullable enable
using System.Diagnostics;
using System.IO.Compression;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using Wire=Nre.UnityWorld.ArticulatedTendonWire;

// Open-loop playback of measured motion only. The original sensory and VN
// owners run forwards from the baseline. No command path back to the player.
internal static class VestibularLoadReplay
{
    private const string Instance="isolated-native-feedback-nucleus";
    private const int PacketSteps=512;
    private static readonly JsonSerializerOptions Saved=new(NativeArticulatedBody.Json)
    {AllowDuplicateProperties=false,Converters={new JsonStringEnumConverter()}};
    private static T[] ReadRows<T>(string file)=>File.ReadLines(file).Select(s=>
        JsonSerializer.Deserialize<T>(s,Saved)??throw new InvalidDataException("Invalid recorded head input.")).ToArray();
    private static void Write(string path,object value)
    { using var stream=new FileStream(path,FileMode.CreateNew);JsonSerializer.Serialize(stream,value); }
    private static StreamWriter StreamRows(string path)=>new(new GZipStream(
        new FileStream(path,FileMode.CreateNew),CompressionLevel.Fastest),new UTF8Encoding(false,true));
    private static void Require(bool condition,string reason)
    { if(!condition)throw new InvalidOperationException(reason); }

    private sealed class Trace
    {
        internal readonly Guid Id;
        internal readonly string Sensor;
        internal readonly bool IsCanal;
        private readonly string _fingerprint;
        private readonly double _threshold;
        private readonly int _hair,_calyx,_node,_met;
        private long _step;
        private double _time,_voltage;
        internal long Events{get;private set;}

        internal Trace(OwnedVestibularAfferentSource source)
        {
            Id=source.Source.CellId;IsCanal=source.IsCanal;
            var capture=source.Capture();var state=capture.Neuronal;
            Sensor=JsonSerializer.Deserialize<AvatarSkullObservation>(capture.Skull.RawObservationJson)!.SensorId;
            _fingerprint=state.Fingerprint;_threshold=capture.Observer.Site.ThresholdMv;
            _hair=Array.IndexOf(state.StateLabels,"hairMv");_calyx=Array.IndexOf(state.StateLabels,"p00/calyxMv");
            _node=Array.IndexOf(state.StateLabels,"axon/"+capture.Observer.Site.CableNodeId+"/potentialMv");
            _met=Array.IndexOf(state.LedgerLabels,"metOutwardChargeFc");
            Require(_hair>=0&&_calyx>=0&&_node>=0&&_met>=0&&Id==state.CellId&&_threshold==0&&state.CompletedSteps==0,
                "Missing or changed loaded sensory observation channels.");
            _time=state.TimeMs;_voltage=state.Values[_node]-state.PerilymphMv;
        }

        internal void Append(StreamWriter writer,AvatarAfferentObservationReceipt receipt,AvatarAfferentDynamicsState state)
        {
            var v=receipt.Interval;
            Require(state.CellId==Id&&state.Fingerprint==_fingerprint&&state.Failure is null&&
                receipt.StartingStep==_step&&receipt.CompletedStep==_step+1&&receipt.CompletedStep==state.CompletedSteps&&
                _time==v.StartMs&&_voltage==v.StartMv&&v.EndMs>_time&&state.TimeMs==v.EndMs&&
                state.Values[_node]-state.PerilymphMv==v.EndMv&&
                receipt.BundleDisplacementNanometers==state.MostRecentHeldInput?.BundleDisplacementNanometers,
                "Source, held input, completed clock or axon continuity changed.");
            bool bracket=v.StartMv<_threshold&&_threshold<=v.EndMv;
            Require(bracket==(receipt.Event is not null),"Original event observer disagrees with its voltage interval.");
            if(receipt.Event is { } e)
            {
                Require(e.CellId==Id&&e.CompletedStep==receipt.CompletedStep&&e.Ordinal==Events+1&&
                    e.Crossing.TimeMs>=v.StartMs&&e.Crossing.TimeMs<=v.EndMs,"Unexpected sensory event.");
                Events++;
            }
            _time=v.EndMs;_voltage=v.EndMv;_step=receipt.CompletedStep;
            // First seven entries follow the compact saved-canal trace exactly.
            writer.WriteLine(JsonSerializer.Serialize(new object[]{Id,_step,_time,receipt.BundleDisplacementNanometers,
                state.Values[_hair]-state.PerilymphMv,_voltage,bracket,state.Values[_calyx]-state.PerilymphMv,state.Ledgers[_met]}));
        }
    }

    internal static void Run(string inputs,string name,string output)
    {
        var (steps,through,available)=name switch{
            "drop"=>(8192,17,50),"half-step"=>(4096,34,100),
            "sensory-8192"=>(8192,9,9),"sensory-16384"=>(16384,9,9),
            _=>throw new ArgumentException("Unknown head recording.")};
        Require(Path.IsPathFullyQualified(inputs)&&Path.IsPathFullyQualified(output)&&Directory.Exists(inputs)&&
            !Directory.Exists(output)&&!File.Exists(output),"Require immutable inputs and a fresh replay directory.");
        string folder=Path.Combine(inputs,name);
        bool original=name.StartsWith("sensory-",StringComparison.Ordinal);
        using var clockDoc=JsonDocument.Parse(File.ReadAllText(Path.Combine(folder,original?"initial.json":"clock.json")));
        var raw=original?clockDoc.RootElement.GetProperty("clock"):clockDoc.RootElement;
        var clock=raw.Deserialize<PhysicalSampleClock>(Saved)!;
        var replies=ReadRows<Wire.Reply>(Path.Combine(folder,"acknowledged.jsonl"));
        var saved=ReadRows<ArticulatedHeadFrame>(Path.Combine(folder,"heads.jsonl"));
        Require(clock.Fingerprint==raw.GetProperty("fingerprint").GetString()&&clock.SourceId=="avatar_unity_body"&&
            clock.BodyId==(original?"native-active-feedback":"native-foot-load")&&clock.NeuralEpochMs==1000&&
            clock.PhysicsStepMs==(double).005f*1000/(name=="half-step"?2:1)&&saved.Length==available+1,
            "Wrong archived body, epoch or physical extent.");
        var heads=NativeArticulatedHeadInput.Reconstruct(clock,File.ReadAllText(Path.Combine(folder,"input.json")),replies,saved);
        using var doc=JsonDocument.Parse(File.ReadAllText(Path.Combine(inputs,"sensory.json")));
        var protocol=doc.RootElement;
        var mounts=NativeActiveVestibularInputs.ReadSelection(File.ReadAllText(Path.Combine(inputs,"otoliths.json")),
            NativeActiveVestibularInputs.OriginalId(protocol));
        var sensory=new AvatarCanalAfferentClock(clock,262144,steps);
        var inputsOwner=new NativeActiveVestibularInputs(protocol,sensory,heads[0],heads[1],Instance,mounts);
        Directory.CreateDirectory(output);
        using var connection=new VestibularConvergenceConnection(inputsOwner.Fibres,Instance,Path.Combine(output,"fresh-nucleus"),
            .125,NeuralSubstrateSupply.ReferenceBath,timePolicy:CanalReceiverTimePolicy.ObservedHeadEndpoint,observeTargets:true);
        var sources=connection.OwnedSources;
        var traces=sources.ToDictionary(s=>s.Source.CellId,s=>new Trace(s));
        object[] States()=>sources.Select(s=>{
            var a=s.Capture();var channel=traces[s.Source.CellId];
            return (object)new{s.Source,s.Fingerprint,channel.Sensor,channel.IsCanal,a.Neuronal,a.Observer.Site,
                a.CompletedSteps,a.AcknowledgedSteps,channel.Events,Contacts=inputsOwner.Fibres.Single(f=>f.Source==s).Routes};}).ToArray();
        Write(Path.Combine(output,"initial.json"),new{Name=name,Clock=clock,Steps=steps,Through=through,
            sensory.SourceEpochMs,sensory.SourceStepMs,connection.ReceiverStepMs,connection.Fingerprint,Sources=States()});
        long frames=0,ticks=0;var mechanical=new Stopwatch();var peripheral=new Stopwatch();var receiver=new Stopwatch();
        using var samples=StreamRows(Path.Combine(output,"sensory.jsonl.gz"));
        using var packets=StreamRows(Path.Combine(output,"receiver.jsonl.gz"));
        try
        {
            for(int i=2;i<=through;i++)
            {
                var head=heads[i];
                ArticulatedHeadSample Sample(Guid id)=>head.Samples.Single(h=>h.SensorId==traces[id].Sensor);
                mechanical.Start();
                connection.ConsumeHeads(traces.Keys.ToDictionary(id=>id,id=>Sample(id).Observation));
                foreach(var source in sources)Require(source.Capture().Skull==Sample(source.Source.CellId).Kinematics,
                    "Actual sensory input changed from measured physical endpoint.");
                mechanical.Stop();
                for(int p=0;p<steps;p+=PacketSteps)
                {
                    peripheral.Start();
                    foreach(var source in sources)
                    {
                        Guid id=source.Source.CellId;long start=(long)(i-2)*steps+p;
                        for(int j=0;j<PacketSteps;j++)
                        {
                            var receipt=connection.AdvanceNext(id,start+j);
                            traces[id].Append(samples,receipt.Observation,source.Capture().Neuronal);
                        }
                    }
                    peripheral.Stop();receiver.Start();
                    var frame=connection.PublishCompleted();
                    var readings=connection.ReadPendingTargets(frame);
                    Require(frame.Sequence==++frames&&ReferenceEquals(frame,connection.PublishCompleted()),"Changed receiving frame.");
                    foreach(var row in readings)Require(row.Tick==++ticks&&row.TimeMs==sensory.SourceEpochMs+ticks*.125&&
                        row.TimeMs<=head.NeuralMs,"Receiver skipped a tick or passed its physical boundary.");
                    receiver.Stop();
                    packets.WriteLine(JsonSerializer.Serialize(new{PhysicalStep=i,Frame=frame,Targets=readings}));
                    samples.Flush();packets.Flush();connection.Acknowledge(frame.Sha256);
                    if(frames%8==0)Console.WriteLine(name+" packet "+frames+"/"+((through-1)*steps/PacketSteps)+" physical endpoint "+i+"/"+through);
                }
            }
            var status=connection.Capture();
            Require(status.Failure is null&&status.Pending is null&&status.ReceiverTicks==ticks&&status.Sources.All(s=>
                s.CompletedSteps==steps*(through-1)&&s.AcknowledgedSteps==s.CompletedSteps&&!s.Actual.HasPendingInterval&&!s.Actual.Failed),
                "Incomplete final source or receiver state.");
            Write(Path.Combine(output,"final.json"),new{Name=name,Sources=States(),Frames=frames,Ticks=ticks,status.ReceiverThroughMs,
                MechanicalMs=mechanical.Elapsed.TotalMilliseconds,PeripheralIncludingTraceMs=peripheral.Elapsed.TotalMilliseconds,
                ReceiverIncludingObservationMs=receiver.Elapsed.TotalMilliseconds,PrescribedFromSavedMotion=true,
                LiveBrainAccessed=false,MotorCommandsIssued=false,PhysiologicalFiringQualified=false,StandingQualified=false});
        }
        catch(Exception error)
        {
            Write(Path.Combine(output,"failure.json"),new{Error=error.ToString(),Frames=frames,Ticks=ticks,Status=connection.Capture()});
            throw;
        }
    }
}

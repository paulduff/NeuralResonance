#nullable enable
using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using Wire=Nre.UnityWorld.ArticulatedTendonWire;

// A passive drop to measure when the feet actually take load. Retain the
// authorised body, floor, starting pose and named tendon routes. This study
// has no bridge to a live nervous system and cannot introduce a postural aid.
internal static class FootLoadStudy
{
    private static readonly JsonSerializerOptions Json=new(NativeArticulatedBody.Json)
    { AllowDuplicateProperties=false, Converters={new JsonStringEnumConverter()} };
    private static void Require(bool condition,string message)
    { if(!condition)throw new InvalidOperationException(message); }
    private static void Write(string path,object value)
    { using var file=new FileStream(path,FileMode.CreateNew);JsonSerializer.Serialize(file,value,Json); }
    private static StreamWriter Rows(string path)=>new(new FileStream(path,FileMode.CreateNew),new UTF8Encoding(false,true)){AutoFlush=true};
    private static T[] ReadRows<T>(string path)=>File.ReadLines(path).Select(row=>
        JsonSerializer.Deserialize<T>(row,Json)??throw new InvalidDataException("Missing "+typeof(T).Name)).ToArray();

    private static Wire.Reply[] Decode(string folder,PhysicalSampleClock clock,int steps)
    {
        var replies=ReadRows<Wire.Reply>(Path.Combine(folder,"acknowledged.jsonl"));
        var heads=ReadRows<ArticulatedHeadFrame>(Path.Combine(folder,"heads.jsonl"));
        Require(replies.Length==steps+1,"Missing physical endpoint.");
        NativeArticulatedHeadInput.Reconstruct(clock,File.ReadAllText(Path.Combine(folder,"input.json")),replies,heads);
        return replies;
    }

    internal static void Run(string player,string inputs,string output,bool capturePoints=false,bool placementStudy=false)
    {
        Require(new[]{player,inputs,output}.All(Path.IsPathFullyQualified)&&File.Exists(player)&&Directory.Exists(inputs)
            &&!Directory.Exists(output)&&!File.Exists(output),"Use immutable original inputs, a qualified player and new output.");
        Directory.CreateDirectory(output);
        Wire.Reply[]? original=null;
        foreach(string key in new[]{"sensory-8192","sensory-16384"})
        {
            string root=Path.Combine(inputs,key);
            using var doc=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"initial.json")));
            var saved=doc.RootElement.GetProperty("clock");
            var clock=saved.Deserialize<PhysicalSampleClock>(Json)!;
            Require(clock.Fingerprint==saved.GetProperty("fingerprint").GetString()&&clock.BodyId=="native-active-feedback"
                &&clock.SourceId=="avatar_unity_body"&&clock.NeuralEpochMs==1000,"Original sensory clock changed.");
            var restored=Decode(root,clock,9);
            if(original is not null)Require(original.Take(2).Select(x=>x.stateJson).SequenceEqual(restored.Take(2).Select(x=>x.stateJson)),
                "Original initial/prelude conditions differ.");
            original=restored;
            Console.WriteLine("Recovered all 10 original native head endpoints for "+key);
        }
        var template=File.ReadAllText(Path.Combine(inputs,"sensory-16384","input.json"));
        if(placementStudy)
        {
            Require(capturePoints,"Placement study needs individual foot observations.");
            var cases=new[]{("drop",50,1,false),("half-step",100,2,false),
                ("floor",50,1,true),("floor-half",100,2,true),("floor-repeat",50,1,true)};
            foreach(var (name,steps,divisor,place) in cases)
                Capture(player,template,original!,Path.Combine(output,name),steps,divisor,true,place);
            foreach(var (name,_,_,_) in cases) ReducePoints(Path.Combine(output,name));
            Write(Path.Combine(output,"result.json"),new{Completed=true,ReconstructedOriginalEndpoints=20,
                NewPhysicalSteps=350,NewEndpoints=355,ActiveTensions=false,StandingQualified=false});
            return;
        }
        foreach(var (name,steps,divisor) in new[]{("drop",50,1),("half-step",100,2),("repeat",50,1)})
            Capture(player,template,original!,Path.Combine(output,name),steps,divisor,capturePoints);
        Write(Path.Combine(output,"result.json"),new{Completed=true,ReconstructedOriginalEndpoints=20,
            NewPhysicalSteps=200,NewEndpoints=203,ActiveTensions=false,StandingQualified=false});
        // Keep all three native recordings even if the subsequent point audit fails.
        if(capturePoints)foreach(string name in new[]{"drop","half-step","repeat"})
            ReducePoints(Path.Combine(output,name));
    }

    private static void ReducePoints(string folder)
    {
        var clock=JsonSerializer.Deserialize<PhysicalSampleClock>(File.ReadAllText(Path.Combine(folder,"clock.json")),Json)!;
        var required=new JsonSerializerOptions(Json){RespectRequiredConstructorParameters=true,PropertyNameCaseInsensitive=false};
        using var rows=Rows(Path.Combine(folder,"point-loads.jsonl"));
        foreach(var reply in ReadRows<Wire.Reply>(Path.Combine(folder,"acknowledged.jsonl")))
        {
            var path=Path.Combine(folder,"tendon-bridge",$"plantar-{reply.physicsStep:D6}.json");
            var sample=JsonSerializer.Deserialize<PlantarPointEndpoint>(File.ReadAllText(path),required)!;
            var endpoint=AvatarPlantarImpulse.Resolve(sample,reply.sessionId,reply.physicsStep,
                reply.stateHash,reply.observationsHash,clock.PhysicsStepMs);
            rows.WriteLine(JsonSerializer.Serialize(endpoint,Json));
        }
    }

    private static void Capture(string player,string template,Wire.Reply[] original,string folder,int steps,int divisor,bool capturePoints,bool place=false)
    {
        Directory.CreateDirectory(folder);
        var session=Guid.NewGuid();
        var config=JsonSerializer.Deserialize<Wire.Configuration>(template,Json)!;
        Require(config.mechanicsMode=="no-joint-friction"&&config.passivePreludeSteps==1&&
            config.declarations.Select(d=>d.muscleId).SequenceEqual(new[]{"tibant_l","tibant_r"})&&
            (double)config.stepSeconds==(double).005f,"Require the original named passive setup.");
        config.sessionId=session.ToString("N");config.stepSeconds=(double)config.stepSeconds/divisor;
        Wire.Validate(config);
        var path=Path.Combine(folder,"input.json");Write(path,config);
        var start=new ProcessStartInfo(player){UseShellExecute=false,WindowStyle=ProcessWindowStyle.Normal,
            WorkingDirectory=Path.GetDirectoryName(player)};
        foreach(string arg in new[]{"-logFile",Path.Combine(folder,"player.log"),"--neuronal-muscle-qualify","1",
            "--tendon-bridge",config.sessionId,"--tendon-config",path,"--output",folder})start.ArgumentList.Add(arg);
        if(capturePoints){start.ArgumentList.Add("--plantar-points");start.ArgumentList.Add("1");}
        if(place){start.ArgumentList.Add("--sole-start");start.ArgumentList.Add("floor");}
        Console.WriteLine("PASSIVE AVATAR "+Path.GetFileName(folder)+"  "+steps+" steps. Zero tendon tensions.");
        using var process=Process.Start(start)??throw new InvalidOperationException("Native player did not start.");
        NativeArticulatedBody? body=null; NativeArticulatedHeadInput? head=null;
        try
        {
            body=new(File.ReadAllText(path),new FileArticulatedTendonExchange(Path.Combine(folder,"tendon-bridge"),process));
            var clock=new PhysicalSampleClock(session,"native-foot-load","avatar_unity_body",0,body.PhysicsStepMs,0,1000);
            head=new(body,clock);Write(Path.Combine(folder,"clock.json"),clock);
            using(var native=Rows(Path.Combine(folder,"acknowledged.jsonl")))
            using(var heads=Rows(Path.Combine(folder,"heads.jsonl")))
            {
                void Record(long step)
                {
                    var reply=body.Last;
                    native.WriteLine(JsonSerializer.Serialize(reply,NativeArticulatedBody.Json));
                    var sample=head.ReadAcknowledgedEndpoint();heads.WriteLine(JsonSerializer.Serialize(sample,Json));
                    Require(sample.PhysicsStep==step&&sample.Samples.Count==3&&reply.paused&&reply.isolated&&!reply.connected,
                        "Expected a complete paused native endpoint.");
                    if(place&&step==0)
                    {
                        var bridge=Path.Combine(folder,"tendon-bridge");
                        Require(File.Exists(Path.Combine(bridge,"start-before.json"))&&
                            File.Exists(Path.Combine(bridge,"start-after.json"))&&reply.stateJson!=original[0].stateJson,
                            "Initial sole placement was not recorded.");
                    }
                    if(!place&&(step==0||step==1&&divisor==1))
                        Require(reply.stateJson==original[step].stateJson,"Original physical starting condition changed.");
                }
                Record(0);
                var attachment=body.InitializePassiveInterval(clock);Record(1);
                var plant=Wire.Digest("unforced-foot-load-v1/"+clock.Fingerprint+"/"+attachment.InitializationEvidenceSha256);
                body.Bind(plant);
                var zero=Array.AsReadOnly(config.declarations.Select(d=>new TendonTension(d.muscleId,0)).ToArray());
                for(int i=1;i<steps;i++)
                {
                    body.AdvanceOneStep(new MotorMechanicalEffort(Guid.NewGuid(),session,body.Fingerprint,plant,i,
                        clock.AtStep(i).PhysicalMs,clock.AtStep(i+1).PhysicalMs,zero));
                    // As in the archived active trial, retain the acknowledged
                    // non-moving inspection. It must match the step it follows.
                    var moved=body.Last;body.CaptureGeometry();
                    Require(moved.stateJson==body.Last.stateJson&&moved.observationsJson==body.Last.observationsJson,
                        "Inspection changed the physical endpoint.");
                    Record(i+1);
                    if((i+1)%10==0)Console.WriteLine("Physical step "+(i+1)+" / "+steps);
                }
                body.Stop();
                Require(process.WaitForExit(30000)&&process.ExitCode==0,"Player did not stop cleanly.");
            }
            Decode(folder,clock,steps);
        }
        catch(Exception error)
        {
            Write(Path.Combine(folder,"failure.json"),new{Error=error.ToString(),Last=body?.Last,head?.Failure,CommandResent=false});
            throw;
        }
        finally{if(!process.HasExited){process.Kill(entireProcessTree:true);process.WaitForExit();}}
    }
}

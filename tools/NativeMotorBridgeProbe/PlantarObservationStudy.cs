#nullable enable
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using UnityPhysicalSampleProbe;
using Wire=Nre.UnityWorld.ArticulatedTendonWire;

// Read the actual acknowledged raw endpoint, including every link contact.
// This adapter never issues a command or fills a missing measurement.
internal static class PlantarObservationStudy
{
    private static readonly JsonSerializerOptions Json=new(NativeArticulatedBody.Json)
        {AllowDuplicateProperties=false,Converters={new JsonStringEnumConverter()}};
    private static void Require(bool condition,string message)
    { if(!condition)throw new InvalidDataException(message); }

    internal static PhysicalObservationFrame Read(Wire.Reply reply,PhysicalSampleClock clock)
    {
        var time=clock.AtStep(reply.physicsStep);
        Require(reply.sessionId==clock.SessionId.ToString("N")&&reply.physicalTimeMs==time.PhysicalMs&&
            reply.physicsStepMs==clock.PhysicsStepMs&&Wire.Digest(reply.observationsJson)==reply.observationsHash,
            "Native foot observations belong to another session, clock or receipt.");
        var observation=JsonSerializer.Deserialize<Wire.Observations>(reply.observationsJson,Json)!;
        Require(observation.physicsStep==reply.physicsStep,"Wrong native observation step.");
        return UnityObservationEncoding.Capture(observation.bodyJson,observation.contactsJson);
    }

    internal static void Run(string input,string output)
    {
        Require(Path.IsPathFullyQualified(input)&&Path.IsPathFullyQualified(output)&&Directory.Exists(input)&&
            !Directory.Exists(output)&&!File.Exists(output),"Require saved inputs and a new output path.");
        Directory.CreateDirectory(output);
        foreach(string name in new[]{"sensory-8192","sensory-16384","drop","half-step","repeat"})
        {
            bool original=name.StartsWith("sensory-",StringComparison.Ordinal);
            string root=Path.Combine(input,name);
            using var info=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,original?"initial.json":"clock.json")));
            var raw=original?info.RootElement.GetProperty("clock"):info.RootElement;
            var clock=raw.Deserialize<PhysicalSampleClock>(Json)!;
            Require(clock.Fingerprint==raw.GetProperty("fingerprint").GetString()&&
                clock.BodyId==(original?"native-active-feedback":"native-foot-load")&&
                clock.PhysicsStepMs==(double).005f*1000/(name=="half-step"?2:1)&&
                clock.InitialPhysicsStep==0&&clock.PhysicalEpochMs==0&&clock.NeuralEpochMs==1000,
                "Changed physical clock or body.");
            T[] Load<T>(string file)=>File.ReadLines(Path.Combine(root,file)).Select(line=>
                JsonSerializer.Deserialize<T>(line,Json)??throw new InvalidDataException(file)).ToArray();
            var replies=Load<Wire.Reply>("acknowledged.jsonl");
            var heads=NativeArticulatedHeadInput.Reconstruct(clock,File.ReadAllText(Path.Combine(root,"input.json")),
                replies,Load<ArticulatedHeadFrame>("heads.jsonl"));
            Require(replies.Length==(original?10:name=="half-step"?101:51),"Incomplete physical sequence.");
            foreach(int batch in new[]{1,17})
            {
                var layout=UnityObservationEncoding.CreateLayout(clock);
                var outbox=new AvatarPhysicalObservationOutbox(layout);
                var receiver=new AvatarPhysicalObservationReceiver(layout);
                var feet=new AvatarPlantarInput(layout);
                string target=Path.Combine(output,name+"-"+batch+".jsonl");
                using var writer=new StreamWriter(new FileStream(target,FileMode.CreateNew),new UTF8Encoding(false,true)){AutoFlush=true};
                foreach(var reply in replies)
                {
                    var sample=outbox.Capture(reply.physicsStep,Read(reply,clock));
                    if(outbox.UnsentSamples<batch&&sample.PhysicsStep!=replies.Length-1)continue;
                    var packet=outbox.Publish(batch);
                    var wire=JsonSerializer.Deserialize<PhysicalObservationBatch>(JsonSerializer.Serialize(packet))!;
                    var receipt=receiver.Accept(wire);
                    foreach(var accepted in receiver.ConsumeThroughStep(packet.CompleteThroughStep))
                    {
                        long i=accepted.PhysicsStep;
                        var decoded=PhysicalObservationProtocol.Decode(layout,accepted);
                        var observed=feet.Publish(accepted);
                        Require(ReferenceEquals(observed,feet.Publish(accepted)),"Duplicate delivery advanced the foot input.");
                        var reading=observed.Reading;
                        Require(reading.AvailableAtNeuralMs==heads[i].NeuralMs&&reading.PhysicalTimeMs==heads[i].PhysicalMs&&
                            heads[i].ObservationsSha256==replies[i].observationsHash,"Head and foot sampling diverged.");
                        bool valid=PhysicalBodyFrameDescriptor.TryCreate(decoded.Body,out var body,out var error);
                        var issues=new List<string>();
                        foreach(var contact in decoded.Contacts)
                            if(!SomaticContactDescriptor.TryCreate(contact.Observation,out _,out var problem))
                                issues.Add(contact.SiteId+" "+problem);
                        var a=decoded.Body.Articulation!;
                        writer.WriteLine(JsonSerializer.Serialize(new{Receipt=observed,NativeHash=replies[i].observationsHash,
                            HeadSampleId=heads[i].Samples[0].Observation.SampleId,HeadMs=heads[i].NeuralMs,
                            Contacts=decoded.Contacts.Count,BodyAccepted=valid,BodyError=error,ContactErrors=issues,
                            AboveOldLimit=a.LeftFootLoadNewtons>5000||a.RightFootLoadNewtons>5000,
                            LoadsPreserved=valid&&body!.Articulation.LeftFootLoadNewtons==reading.Left.Contact.ForceNewtons&&
                                body.Articulation.RightFootLoadNewtons==reading.Right.Contact.ForceNewtons&&
                                body.Articulation.LeftFootPressure==reading.Left.RegionalLoads&&
                                body.Articulation.RightFootPressure==reading.Right.RegionalLoads}));
                        feet.Acknowledge(observed.Sha256);
                    }
                    Require(receiver.Accept(wire)==receipt&&receiver.ConsumeThroughStep(packet.CompleteThroughStep).Count==0,
                        "A packet retry changed the accepted physical sequence.");
                    outbox.Acknowledge(receipt);
                }
                Require(outbox.RetainedSamples==0&&receiver.PendingSamples==0&&receiver.ConsumedSamples==replies.Length&&
                    receiver.AcceptedSamples==replies.Length&&!feet.Pending,"Undrained physical or plantar input.");
                Console.WriteLine(name+" batch "+batch+" retained "+replies.Length+" paired endpoints.");
            }
        }
    }
}

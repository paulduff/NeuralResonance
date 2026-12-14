#nullable enable
using System.Diagnostics;
using System.IO.Compression;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;
using NRE.SimAvatar;
using Wire=Nre.UnityWorld.ArticulatedTendonWire;

// Actual isolated Unity body -> original active sensory cells -> VN/RF/spinal
// -> distinct detailed motor cells -> original muscle units -> the same body.
// No prescribed afferent/motor events or replacement tendon forces are supplied.
internal static class NativeActiveFeedbackStudy
{
    internal const string Version=NativeActiveVestibularInputs.OriginalProtocol;
    internal sealed record Condition(string Name,int SensorySteps,int MuscleSubsteps);
    internal sealed record Protocol(string Version,int BodyIntervals,Condition[] Cases);
    internal static readonly Condition[] Cases=[new("sensory-8192",8192,160),new("sensory-16384",16384,160)];
    internal static readonly Condition[] FootCases=[new("cut-8192",8192,160),new("touch-8192",8192,160),
        new("cut-16384",16384,160),new("touch-16384",16384,160)];
    private static readonly JsonSerializerOptions Json=Options();
    private static JsonSerializerOptions Options()
    {
        var options=new JsonSerializerOptions(JsonSerializerDefaults.Web){IncludeFields=true,NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals};
        options.Converters.Add(new JsonStringEnumConverter());return options;
    }
    private static string Serialize(object value)=>JsonSerializer.Serialize(value,Json);
    internal static void Run(string player,string inputs,string output,bool visible,bool mixed=false,bool plantar=false,bool profile=false,bool floor=false)
    {
        Require(new[]{player,inputs,output}.All(Path.IsPathFullyQualified)&&File.Exists(player)&&Directory.Exists(inputs)&&
            !Directory.Exists(output)&&!File.Exists(output),"Use a frozen native player/input and a NEW absolute result directory.");
        var protocol=JsonSerializer.Deserialize<Protocol>(File.ReadAllText(Path.Combine(inputs,"protocol.json")),Json)!;
        Require(!plantar||mixed,"Plantar feedback requires both canal and otolith input.");
        Require(!profile||plantar,"The cost observation is specific to the full plantar protocol.");
        var selectedVersion=plantar?NativePlantarFeedback.Version:mixed?NativeActiveVestibularInputs.MixedProtocol:Version;
        var cases=plantar?FootCases:Cases;
        // The original-height drop first loaded a foot at about 70 ms.
        // Retain the existing vestibular control and carry the new plantar
        // cases through the prelude plus sixteen intervals (about 85 ms).
        int expectedIntervals=plantar?16:8;
        Require(protocol.Version==selectedVersion&&protocol.BodyIntervals==expectedIntervals&&protocol.Cases.SequenceEqual(cases),
            "Preserve the declared resolution and duration for this protocol.");
        var floorFile=Path.Combine(inputs,"floor-reference.json");
        Require(floor==File.Exists(floorFile)&&(!floor||plantar&&visible),
            "Use the explicit visible floor protocol with a measured floor reference.");
        var populationBytes=File.ReadAllBytes(Path.Combine(inputs,"population.json"));
        using var population=JsonDocument.Parse(populationBytes.AsSpan().StartsWith(Encoding.UTF8.Preamble)
            ? populationBytes.AsMemory(Encoding.UTF8.Preamble.Length) : populationBytes.AsMemory());
        var measured=floor?NativeFloorAttachment.Read(File.ReadAllText(floorFile),populationBytes):null;
        using var sensory=JsonDocument.Parse(File.ReadAllText(Path.Combine(inputs,"sensory.json")));
        NativeActiveVestibularInputs.Selection? selection=null;
        if(mixed)selection=NativeActiveVestibularInputs.ReadSelection(
            File.ReadAllText(Path.Combine(inputs,"otoliths.json")),NativeActiveVestibularInputs.OriginalId(sensory.RootElement));
        using var mapping=JsonDocument.Parse(File.ReadAllText(Path.Combine(inputs,"mapping.json")));
        using var binding=JsonDocument.Parse(File.ReadAllText(Path.Combine(inputs,"binding.json")));
        using var native=JsonDocument.Parse(binding.RootElement.GetProperty("originalNativeEndpointJson").GetString()!);
        using var originalGeometry=JsonDocument.Parse(native.RootElement.GetProperty("geometryJson").GetString()!);
        using var catalog=JsonDocument.Parse(File.ReadAllText(Path.Combine(inputs,"connectivity.json")));
        var quiet=File.ReadLines(Path.Combine(inputs,"quiet.jsonl")).Take(2).Select(line=>JsonDocument.Parse(line)).ToArray();
        Require(quiet.Length==2,"Preserve the original native initial and passive endpoints.");
        var paths=mapping.RootElement.GetProperty("paths").EnumerateArray().Select(r=>r.GetProperty("path"))
            .Where(p=>p.GetProperty("MuscleId").GetString() is "tibant_l" or "tibant_r")
            .OrderBy(p=>p.GetProperty("MuscleId").GetString(),StringComparer.Ordinal).ToArray();
        Require(paths.Length==2&&paths.Sum(p=>p.GetProperty("Anchors").GetArrayLength())==8,"Retain both complete named TA paths.");
        Directory.CreateDirectory(output);Write(Path.Combine(output,"protocol.json"),new{Protocol=protocol,Visible=visible,
            MechanicalTicksPerBodyInterval=262144,SourcePacketSteps=Math.Min(512,NativeCanalMotorLoop.MaximumSensoryStepsPerFrame/(2+(selection?.Otoliths.Length??0))),
            KeepaliveWallSeconds=30,ReceiverStepMs=.125,
            SourceGeometry=plantar?"Two right canal cells, declared mounted otoliths and eight uncalibrated sole fibres at 2 mm depth and 15 mm inset.":
                mixed?"Original two right canal cells plus the explicit mounted otoliths in otoliths.json. Diagnostic parameters only.":
                "two separately owned reference cells at the same right-canal attachment; not bilateral calibration",
            MotorAnatomy="294 distinct cells; explicit row-interleaved primary/collateral map, recruitment uncalibrated",
            PrescribedNeuronalEvents=false,PrescribedTendonForces=false,StandingQualified=false});
        if(selection is not null)Write(Path.Combine(output,"otoliths.json"),selection);
        int complete=0;
        try
        {
            foreach(var condition in cases)
            {
                try{RunCase(player,output,protocol.BodyIntervals,condition,paths,population.RootElement,sensory.RootElement,
                    originalGeometry.RootElement,quiet,catalog.RootElement,visible,selection,plantar,profile,measured);complete++;}
                catch(Exception error){Console.WriteLine("NATIVE FEEDBACK CASE FAILED "+condition.Name+": "+error);}
            }
            Write(Path.Combine(output,"result.json"),new{Version=selectedVersion,CompletedCases=complete,ExpectedCases=cases.Length,Completed=complete==cases.Length,
                ActualUnityExecuted=complete>0?(bool?)true:null,OriginalActiveSensoryCellsPerCase=2+(selection?.Otoliths.Length??0)+(plantar?8:0),OriginalSlowUnitsPerMuscle=147,DistinctMotorCellsPerCase=294,
                NeuronalMotorAuthorityQualified=false,IndependentCoupledAccuracyQualified=false,PhysiologyQualified=false,StandingQualified=false});
            Require(complete==cases.Length,"Incomplete native feedback cases; retain all partial evidence.");
        }
        finally{foreach(var item in quiet)item.Dispose();}
    }

    private static void RunCase(string player,string output,int intervals,Condition condition,JsonElement[] paths,JsonElement population,
        JsonElement sensory,JsonElement originalGeometry,JsonDocument[] quiet,JsonElement catalog,bool visible,NativeActiveVestibularInputs.Selection? selection,bool plantar,bool profile,NativeFloorAttachment? measured)
    {
        Console.WriteLine("NATIVE ACTIVE FULL-POPULATION FEEDBACK "+condition.Name);
        string folder=Path.Combine(output,condition.Name);Directory.CreateDirectory(folder);Guid session=Guid.NewGuid();
        using var textArchive=new NativeEvidenceTextArchive(folder,Json,useBlocks:plantar);
        var config=new Wire.Configuration{protocol=Wire.NamedMuscleProtocol,sessionId=session.ToString("N"),
            stepSeconds=(double)originalGeometry.GetProperty("stepSeconds").GetSingle(),passivePreludeSteps=1,mechanicsMode="no-joint-friction",
            declarations=paths.Select(p=>new Wire.Declaration{muscleId=p.GetProperty("MuscleId").GetString()!,provenance=p.GetProperty("Provenance").GetString()!,
                anchors=p.GetProperty("Anchors").EnumerateArray().Select(a=>new Wire.Anchor{id=a.GetProperty("AttachmentId").GetString()!,bodyId=a.GetProperty("BodyId").GetString()!,
                    x=a.GetProperty("LocalPositionMeters").GetProperty("X").GetDouble(),y=a.GetProperty("LocalPositionMeters").GetProperty("Y").GetDouble(),
                    z=a.GetProperty("LocalPositionMeters").GetProperty("Z").GetDouble()}).ToArray()}).ToArray()};
        Wire.Validate(config);string configPath=Path.Combine(folder,"input.json");Write(configPath,config);
        var start=new ProcessStartInfo(player){UseShellExecute=false,CreateNoWindow=!visible,
            WindowStyle=visible?ProcessWindowStyle.Normal:ProcessWindowStyle.Hidden,WorkingDirectory=Path.GetDirectoryName(player)};
        if(!visible){start.ArgumentList.Add("-batchmode");start.ArgumentList.Add("-nographics");}
        foreach(var arg in new[]{"-logFile",Path.Combine(folder,"player.log"),"--neuronal-muscle-qualify","1",
            "--tendon-bridge",session.ToString("N"),"--tendon-config",configPath,"--output",folder})start.ArgumentList.Add(arg);
        if(plantar){start.ArgumentList.Add("--plantar-points");start.ArgumentList.Add("1");}
        if(measured is not null){start.ArgumentList.Add("--sole-start");start.ArgumentList.Add("floor");}
        if(profile){start.ArgumentList.Add("--feedback-cost");start.ArgumentList.Add("1");}
        using var process=Process.Start(start)??throw new InvalidOperationException("Native player did not start.");
        NativePlantarFeedback? feet=null;
        NativeArticulatedBody? body=null;NativeArticulatedHeadInput? head=null;NativeFeedbackKeepalive? keepalive=null;
        VestibularConvergenceConnection? connection=null;ReticulospinalCircuit? circuit=null;NativeCanalMotorLoop? loop=null;
        NativeActiveVestibularInputs? active=null;
        object? SensoryState()
        {
            if(connection is null)return null;
            var state=connection.Capture();
            return selection is null?CanalConvergenceConnection.AsCanalStatus(state):state;
        }
        long publications=0;int endpoints=0,closed=0;
        using var nativeRows=Lines(Path.Combine(folder,"acknowledged.jsonl"));
        using var headRows=Lines(Path.Combine(folder,"heads.jsonl"));
        using var frames=Lines(Path.Combine(folder,"feedback.jsonl.gz"),true);
        void Save(string path,object value)=>Write(path,value,textArchive.Options);
        string SavedJson(object value)=>JsonSerializer.Serialize(value,textArchive.Options);
        try
        {
            body=new(File.ReadAllText(configPath),new FileArticulatedTendonExchange(Path.Combine(folder,"tendon-bridge"),process));
            var beforeHash=body.Last.stateHash;
            if(measured is not null)
            {
                measured.CheckBefore(session,beforeHash);
                var bridge=Path.Combine(folder,"tendon-bridge");
                Require(File.Exists(Path.Combine(bridge,"start-before.json"))&&File.Exists(Path.Combine(bridge,"start-after.json")),
                    "Missing original one-time sole placement evidence.");
            }
            using var actualGeometry=JsonDocument.Parse(body.Last.geometryJson);
            Require(actualGeometry.RootElement.GetProperty("links").GetRawText()==originalGeometry.GetProperty("links").GetRawText()&&
                actualGeometry.RootElement.GetProperty("gravity").GetRawText()==originalGeometry.GetProperty("gravity").GetRawText()&&
                body.Last.stateJson==quiet[0].RootElement.GetProperty("stateJson").GetString(),"Original full-body geometry and initial pose changed.");
            var clock=new PhysicalSampleClock(session,"native-active-feedback","avatar_unity_body",0,body.PhysicsStepMs,0,1000);
            const string instance="isolated-native-feedback-nucleus";
            if(plantar)
            {
                // Same fixed spatial field in both conditions. Cut removes
                // pressure at the ending only, leaving the raw forces intact.
                var geometry=new PlantarStressGeometry(.002,.015);
                int divisions=condition.SensorySteps==8192?32:64;
                bool cut=condition.Name.StartsWith("cut-",StringComparison.Ordinal);
                feet=new(body,clock,instance,geometry,divisions,cut,step=>
                    File.ReadAllText(Path.Combine(folder,"tendon-bridge",$"plantar-{step:D6}.json")));
                Write(Path.Combine(folder,"plantar-configuration.json"),new{NativePlantarFeedback.Version,
                    geometry,divisions,cut,feet.Fingerprint,feet.Inputs,feet.Baseline,CalibratedSkin=false});
            }
            head=new(body,clock);var baseline=Record();var attachment=body.InitializePassiveInterval(clock);var endpoint=Record();
            feet?.AcceptPassive(attachment);
            if(feet is not null)Write(Path.Combine(folder,"plantar-passive.json"),feet.Passive!);
            Require(body.Last.stateJson==quiet[1].RootElement.GetProperty("stateJson").GetString(),"Original passive prelude changed.");
            keepalive=new(body,head,clock,TimeSpan.FromSeconds(30),Path.Combine(folder,"keepalive.jsonl"));
            var assumptions=new NativeFeedbackPopulation.Assumptions(
                "Existing isolated CatLowThreshold/AMPA reference and 2.0625 ms motor axon; human recruitment and spinal conductance uncalibrated",
                MotoneuronReferenceParameters.CatLowThreshold,-65,.125,.003125,1,MotorReceptorKind.AmpaReference,50,.125,2.0625);
            var plan=NativeFeedbackPopulation.FromPreservedInput(population,session,"isolated-native-feedback-motor",assumptions);
            plan.ValidatePassiveEndpoint(attachment.Frame);
            if(measured is not null)
            {
                var checks=measured.Verify(plan,attachment,body.Fingerprint,beforeHash,body.Last.stateHash);
                Write(Path.Combine(folder,"floor-attachment.json"),new{Reference=measured,Session=session,
                    attachment.InitializationEvidenceSha256,attachment.Fingerprint,Checks=checks,
                    PhysicalStep=body.CompletedPhysicsStep,CurrentBody=body.Fingerprint,MeasuredBeforeBinding=true});
            }
            Save(Path.Combine(folder,"population-plan.json"),new{plan.CanonicalJson,plan.Fingerprint});keepalive.InspectIfDue();
            var sensoryClock=new AvatarCanalAfferentClock(clock,262144,condition.SensorySteps);
            active=new(sensory,sensoryClock,baseline,endpoint,instance,selection);
            var sources=active.Canals;
            connection=new(active.Fibres,instance,Path.Combine(folder,"fresh-nucleus"),.125,
                NeuralSubstrateSupply.ReferenceBath,timePolicy:CanalReceiverTimePolicy.ObservedHeadEndpoint);
            circuit=new(instance,"L",attachment.NeuralEpochMs,.125,.125,.125,Path.Combine(folder,"fresh-circuit"),
                Catalog(catalog,StructureId.VestibularNuclei),Catalog(catalog,StructureId.ReticularFormation),Catalog(catalog,StructureId.SpinalCordMotor),
                NeuralSubstrateSupply.ReferenceBath,declaredReticularOutput:plan.Descending,motorBranch:plan.MotorBranch,plantarInputs:feet?.Inputs);
            keepalive.InspectIfDue();
            loop=new(body,head,attachment,connection,circuit,"L",plan.Muscles,condition.MuscleSubsteps,keepalive:keepalive,feet:feet);
            loop.InitializePaused();
            Save(Path.Combine(folder,"initial.json"),new{Clock=clock,Condition=condition,Attachment=attachment,
                OriginalInitializationEvidence=body.InitializationEvidenceJson,PlanFingerprint=plan.Fingerprint,KeepaliveFingerprint=keepalive.Fingerprint,
                Sources=sources.Select(s=>new{s.Source.Source,s.Source.Fingerprint,Cell=s.Cell.Capture(),s.Field,s.Attachment}).ToArray(),
                Loop=loop.Capture(),Muscles=loop.CaptureMuscles(),WorldStartsPaused=true});
            if(selection is not null)Save(Path.Combine(folder,"otolith-initial.json"),new{
                connection.Fingerprint,Selection=selection,Cells=active.Otoliths.Select(o=>new{
                    o.Mount,o.Source.Source,o.Source.Fingerprint,Initial=o.Source.Capture()}),
                Contacts=active.Fibres.Select(f=>new{f.Source.Source.CellId,f.Routes})});
            Console.WriteLine("Original passive body and all neuronal owners initialized paused; starting explicitly owned physical intervals.");
            using var costs=profile?Lines(Path.Combine(folder,"cost.jsonl")):null;
            if(plantar)Write(Path.Combine(folder,"cost-settings.json"),new{Version="native-feedback-cost-v1",Profile=profile,
                Session=session,body.PhysicsStepMs,Visible=visible,Condition=condition,
                MotorCells=plan.MotorBranch.Cells.Count,MotorContacts=plan.MotorBranch.Cells.Sum(c=>c.Contacts.Count),
                UnitBindings=plan.Bindings.Count,Muscles=plan.Muscles.Count,VestibularFibres=active.Count,
                PlantarFibres=feet!.Inputs.Count,Assumptions=assumptions,ProcessorCount=Environment.ProcessorCount,
                CpuReference=true,LiveServices=false});
            loop.Resume();
            long firstTimestamp=plantar?Stopwatch.GetTimestamp():0;
            while(closed<intervals)
            {
                long before=body.AcknowledgedSequence,first=publications,inspections=keepalive.InspectionCount;
                using var counter=profile?new NativeFeedbackCost():null;
                while(true)
                {
                    var frame=loop.PublishNext();
                    using(NativeFeedbackCost.Enter(FeedbackPhase.Archive))frames.WriteLine(SavedJson(frame));
                    publications++;
                    Require(ReferenceEquals(frame,loop.PublishNext()),"A repeated outer publication must retain the same frame without advancing owners.");
                    loop.Acknowledge(frame.Sha256);loop.Acknowledge(frame.Sha256);
                    if(frame.IntervalComplete)
                    {
                        closed++;
                        using(NativeFeedbackCost.Enter(FeedbackPhase.Archive))Record();
                        using(NativeFeedbackCost.Enter(FeedbackPhase.StatusRead))
                            Require(loop.Capture().CompletedIntervals==closed,"Body closure accounting differs.");
                        break;
                    }
                    if(publications%4==0)Console.WriteLine("NATIVE ACTIVE FEEDBACK "+condition.Name+" interval "+(closed+1)+"; publication "+publications);
                }
                if(counter is not null)
                {
                    var report=counter.Finish();
                    costs!.WriteLine(Serialize(new{Closed=closed,Step=body.CompletedPhysicsStep,body.ObservationSequence,
                        PreviousSequence=before,LastSequence=body.AcknowledgedSequence,Publications=publications-first,
                        KeepaliveInspections=keepalive.InspectionCount-inspections,Report=report,
                        WorkingSetBytes=Environment.WorkingSet,ManagedHeapBytes=GC.GetTotalMemory(false)}));
                }
                Console.WriteLine("NATIVE ACTIVE FEEDBACK "+condition.Name+" interval "+closed+"/"+intervals+"; original publications "+publications);
            }
            if(plantar)Write(Path.Combine(folder,"cost-duration.json"),new{WallTicks=Stopwatch.GetTimestamp()-firstTimestamp,
                Stopwatch.Frequency,CompletedIntervals=closed,BodyMs=closed*body.PhysicsStepMs});
            loop.Pause();var final=loop.Capture();Save(Path.Combine(folder,"final.json"),new{Loop=final,Motor=circuit.Motor!.Capture(),
                Sensory=SensoryState(),Sources=active.Fibres.Select(f=>f.Source.Capture().Neuronal).ToArray(),keepalive.InspectionCount});
            if(feet is not null)
            {
                Write(Path.Combine(folder,"plantar-final.json"),feet.Capture());
                Require(feet.CompletedIntervals==closed,"Foot history does not match the closed body intervals.");
            }
            Require(final.Failure is null&&final.Pending is null&&closed==intervals&&endpoints==intervals+2&&
                active.Fibres.All(s=>s.Source.Capture().CompletedSteps==(long)intervals*condition.SensorySteps&&
                    s.Source.Capture().AcknowledgedSteps==s.Source.Capture().CompletedSteps),"Original source/body intervals are incomplete.");
            body.Stop();Require(process.WaitForExit(30000)&&process.ExitCode==0,"Native player did not stop cleanly.");
            Save(Path.Combine(folder,"result.json"),new{Version=plantar?NativePlantarFeedback.Version:selection?.Version??Version,Completed=true,Condition=condition,PhysicalIntervals=closed,Endpoints=endpoints,
                Publications=publications,SensorySteps=(long)intervals*condition.SensorySteps*active.Count+(feet?.TotalFibreSteps??0),keepalive.InspectionCount,
                OriginalNeuronalEventsSuppliedByFixture=false,TendonForcesSuppliedByFixture=false,ActualUnityExecuted=true,
                IndependentCoupledAccuracyQualified=false,PhysiologicalControlQualified=false,StandingQualified=false});
            ArticulatedHeadFrame Record()
            {
                nativeRows.WriteLine(JsonSerializer.Serialize(body.Last,NativeArticulatedBody.Json));var sample=head.ReadAcknowledgedEndpoint();
                headRows.WriteLine(SavedJson(sample));Require(sample.PhysicsStep==endpoints&&sample.Samples.Count==3,"Native head endpoint ownership differs.");endpoints++;return sample;
            }
        }
        catch(Exception error)
        {
            // Flush the original error before evaluating a possibly incomplete
            // owner capture. A secondary evidence error must not hide its cause.
            Write(Path.Combine(folder,"failure-error.json"),new{Error=error.ToString(),publications,endpoints,closed,CommandResent=false});
            try
            {
                if(feet is not null)Write(Path.Combine(folder,"plantar-failure.json"),feet.Capture());
                Save(Path.Combine(folder,"failure.json"),new{Error=error.ToString(),LastAcknowledgedJson=body is null?null:JsonSerializer.Serialize(body.Last,NativeArticulatedBody.Json),
                    LastHead=head?.Last,Loop=loop?.Capture(),Sensory=SensoryState(),Motor=circuit?.Motor?.Capture(),
                    Sources=active?.Fibres.Select(f=>f.Source.Capture().Neuronal).ToArray(),KeepaliveFailure=keepalive?.Failure,publications,endpoints,closed,CommandResent=false});
            }
            catch(Exception captureError)
            {
                Write(Path.Combine(folder,"failure-capture-error.json"),new{OriginalError=error.ToString(),CaptureError=captureError.ToString()});
                Console.Error.WriteLine("Additional evidence capture failed: "+captureError);
            }
            throw;
        }
        finally
        {
            try{keepalive?.Dispose();circuit?.Dispose();connection?.Dispose();}
            finally{if(!process.HasExited){process.Kill(entireProcessTree:true);process.WaitForExit();}}
        }
    }
    private static SynapticConnection[] Catalog(JsonElement catalog,StructureId source)=>catalog.EnumerateArray()
        .Single(s=>s.GetProperty("source").GetString()==source.ToString()).GetProperty("connections").EnumerateArray()
        .Select(r=>new SynapticConnection(Enum.Parse<StructureId>(r.GetProperty("target").GetString()!),r.GetProperty("synapseId").GetGuid(),
            Enum.Parse<NTEnum>(r.GetProperty("neurotransmitter").GetString()!),r.GetProperty("projectionType").GetString()!)).ToArray();
    private static StreamWriter Lines(string path,bool gzip=false)
    {
        Stream stream=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.Read);
        if(gzip)stream=new GZipStream(stream,CompressionLevel.Fastest);return new(stream,new UTF8Encoding(false,true)){AutoFlush=true};
    }
    private static void Write(string path,object value,JsonSerializerOptions? options=null)
    {using var file=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.Read);JsonSerializer.Serialize(file,value,options??Json);}
    private static void Require(bool value,string message){if(!value)throw new InvalidOperationException(message);}
}

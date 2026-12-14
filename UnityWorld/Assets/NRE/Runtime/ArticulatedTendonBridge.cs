using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using static Nre.UnityWorld.ArticulatedTendonWire;

namespace Nre.UnityWorld
{
    // One isolated full Avatar, owned by the host's existing causal muscle plant.
    // Every file is immutable; an uncertain physical command is never retried.
    internal sealed class ArticulatedTendonBridge
    {
        readonly WorldController world;
        ArticulatedMusclePathOwner owner;
        TendonMechanicsDiagnostic mechanics;
        Configuration configuration;
        string directory, configurationHash, observationsJson;
        Reply last;
        PlantarContactCapture[] plantar;
        bool ownsDirectory, advanceAttempted;
        [Serializable] sealed class CommandCost
        {
            public string sessionId, operation, stateHash, observationsHash;
            public long sequence, physicsStep, frequency, admissionTicks, operationTicks, captureTicks, physicsTicks;
        }

        ArticulatedTendonBridge(WorldController world) { this.world = world; }
        internal static IEnumerator Run(WorldController world) => new ArticulatedTendonBridge(world).Run();
        IEnumerator Run()
        {
            yield return null; // Register bodies with physics paused at step zero.
            bool failed = false;
            try
            {
                string session = WorldController.Argument("--tendon-bridge");
                MuscleHingeWire.Require(MuscleHingeWire.GuidN(session) && world.IsolatedQualification && !world.Connected && !world.Running && world.physicsSteps == 0,
                    "Full-body bridge requires a fresh, paused, isolated session.");
                string text = DiagnosticBridgeFiles.ReadPublished(WorldController.Argument("--tendon-config"), 30000);
                configuration = JsonUtility.FromJson<Configuration>(text); float stepSeconds = Validate(configuration);
                MuscleHingeWire.Require(configuration.sessionId == session, "Attachment session differs.");
                configurationHash = Digest(text);
                directory = Path.Combine(world.outputDirectory, "tendon-bridge");
                MuscleHingeWire.Require(!Directory.Exists(directory), "Do not reuse a physical bridge directory.");
                Directory.CreateDirectory(directory); ownsDirectory = true;
                Write("configuration.json", text);
                if (WorldController.Argument("--sole-start") != null)
                {
                    MuscleHingeWire.Require(WorldController.Argument("--sole-start") == "floor" &&
                        WorldController.Argument("--plantar-points") == "1", "Unrecognised initial placement.");
                    PlaceOnce();
                }
                mechanics = TendonMechanicsDiagnostic.Prepare(world, configuration.mechanicsMode);
                owner = new ArticulatedMusclePathOwner(world, configuration.declarations.Select(d => new ArticulatedMusclePathOwner.Declaration(
                    d.muscleId, d.provenance, d.anchors.Select(a => new MusclePathAnchor(a.id, a.bodyId, new MusclePathVector(a.x, a.y, a.z))))), stepSeconds,
                    allowPassivePrelude: configuration.passivePreludeSteps == 1,
                    namedMusclePaths: configuration.protocol == NamedMuscleProtocol);
                mechanics.Bound();
                if (WorldController.Argument("--plantar-points") == "1")
                    plantar = new[] { "left_foot", "right_foot" }.Select(id =>
                        new PlantarContactCapture(world.Avatar.links[id])).ToArray();
                var initial = Capture("hello", 0, true); Validate(initial, configuration, configurationHash);
                Write("hello.json", JsonUtility.ToJson(initial)); last = initial;
            }
            catch (Exception error) { Fail(error); failed = true; }
            if (failed) { Application.Quit(1); yield break; }

            var waiting = System.Diagnostics.Stopwatch.StartNew();
            while (true)
            {
                advanceAttempted = false;
                BridgeReadOutcome outcome = BridgeReadOutcome.Missing; string text = null;
                try { outcome = DiagnosticBridgeFiles.TryRead(Path.Combine(directory, "request-" + checked(last.sequence + 1).ToString("D6") + ".json"), out text); }
                catch (Exception error) { Fail(error); failed = true; }
                if (failed) { Application.Quit(1); yield break; }
                if (outcome != BridgeReadOutcome.Ready)
                {
                    if (waiting.Elapsed.TotalMinutes >= 5)
                    { Fail(new TimeoutException("Same request unavailable; no physical step or resend.")); Application.Quit(1); yield break; }
                    yield return null; continue;
                }
                bool stop = false;
                try
                {
                    // Timing uses the player clock only. Neither a reply nor a
                    // physical input contains a profiling counter.
                    bool profile = world.MeasureMusclePathTime;
                    long start = profile ? System.Diagnostics.Stopwatch.GetTimestamp() : 0;
                    // Capture() verifies the actual mechanics and pose before admission.
                    var current = Capture(last.operation, last.sequence, false);
                    MuscleHingeWire.Require(current.stateHash == last.stateHash, "Body moved outside its owner.");
                    var request = JsonUtility.FromJson<Request>(text); Validate(request, current, configuration, configurationHash);
                    long admitted = profile ? System.Diagnostics.Stopwatch.GetTimestamp() : 0;
                    if (request.operation == "bind") owner.Bind(request.plantFingerprint);
                    if (request.operation == "prelude")
                    {
                        advanceAttempted = true;
                        owner.AdvancePassivePrelude(request.expectedStep, request.stateHash);
                    }
                    if (request.operation == "step")
                    {
                        advanceAttempted = true;
                        owner.Advance(request.expectedStep, request.stateHash, request.plantFingerprint, request.effortId,
                            request.tensions.ToDictionary(t => t.muscleId, t => (double)t.axialNewtons, StringComparer.Ordinal));
                    }
                    long dispatched = profile ? System.Diagnostics.Stopwatch.GetTimestamp() : 0;
                    var after = Capture(request.operation, request.sequence, request.operation == "step" || request.operation == "prelude");
                    ValidateTransition(current, request, after, configuration, configurationHash);
                    string replyJson = JsonUtility.ToJson(after);
                    if (profile)
                    {
                        long end = System.Diagnostics.Stopwatch.GetTimestamp();
                        Write("cost-" + request.sequence.ToString("D6") + ".json", JsonUtility.ToJson(new CommandCost {
                            sessionId = after.sessionId, sequence = after.sequence, operation = after.operation,
                            physicsStep = after.physicsStep, stateHash = after.stateHash, observationsHash = after.observationsHash,
                            frequency = System.Diagnostics.Stopwatch.Frequency, admissionTicks = admitted - start,
                            operationTicks = dispatched - admitted, captureTicks = end - dispatched,
                            physicsTicks = advanceAttempted ? world.LastMusclePhysicsTicks : 0
                        }));
                    }
                    Write("reply-" + request.sequence.ToString("D6") + ".json", replyJson);
                    last = after; waiting.Restart(); stop = request.operation == "stop";
                }
                catch (Exception error) { Fail(error); failed = true; }
                if (failed || stop) { Application.Quit(failed ? 1 : 0); yield break; }
            }
        }
        [Serializable] sealed class StartHeights
        {
            public float floor, left, right, lowestOther, pelvis;
        }
        StartHeights MeasureStart()
        {
            var body=world.Avatar;
            var floor=GameObject.Find("Physical floor").GetComponent<BoxCollider>();
            MuscleHingeWire.Require(floor && floor.enabled && !floor.isTrigger && floor.transform.up == Vector3.up &&
                !floor.attachedRigidbody && !floor.attachedArticulationBody, "Expected the fixed, flat World floor.");
            float Height(string site)
            {
                var b=body.links[site].body;
                var box=b.GetComponentInChildren<BoxCollider>();
                MuscleHingeWire.Require(box && box.enabled && !box.isTrigger && box.attachedArticulationBody == b &&
                    floor.bounds.min.x < box.bounds.min.x && box.bounds.max.x < floor.bounds.max.x &&
                    floor.bounds.min.z < box.bounds.min.z && box.bounds.max.z < floor.bounds.max.z,
                    "Foot must be over the floor.");
                return box.bounds.min.y;
            }
            var others=body.pelvis.GetComponentsInChildren<Collider>().Where(c =>
                c.attachedArticulationBody && !c.attachedArticulationBody.name.EndsWith("_foot",StringComparison.Ordinal)).ToArray();
            MuscleHingeWire.Require(others.Length==13, "Expected all thirteen other link surfaces.");
            return new StartHeights { floor=floor.bounds.max.y,left=Height("left_foot"),right=Height("right_foot"),
                lowestOther=others.Min(c=>c.bounds.min.y),pelvis=body.pelvis.transform.position.y };
        }

        void PlaceOnce()
        {
            var body=world.Avatar;
            MuscleHingeWire.Require(world.IsolatedQualification && !world.Running && !world.Connected &&
                world.physicsSteps==0 && owner==null && !body.DirectTendonForcesEnabled && !body.MusclesEnabled &&
                body.pelvis.isRoot && !body.pelvis.immovable && configuration.passivePreludeSteps==1,
                "Sole placement is only valid before isolated step zero.");
            var before=MeasureStart();
            Write("start-before.json",JsonUtility.ToJson(before));
            var dy=SoleInitialPlacement.Offset(before.floor,before.left,before.right,before.lowestOther);
            var root=body.pelvis;
            // No simulation step is available to reconcile a teleported articulation
            // with its transforms. Register the entire fresh hierarchy at the new pose.
            var shapes=root.GetComponentsInChildren<Collider>();
            MuscleHingeWire.Require(shapes.Length==15 && body.links.Count==15 && root.gameObject.activeInHierarchy,
                "Require the complete active Avatar before placement.");
            var positions=body.links.Values.ToDictionary(l=>l.body,l=>l.body.transform.position);
            var settings=positions.Keys.ToDictionary(link=>link,link=>new {
                link.sleepThreshold,link.solverIterations,link.solverVelocityIterations });
            var links=ArticulatedMusclePathOwner.PlacementLinksJson(body);
            Write("placement-links-before.json",links);
            var scene=ArticulatedMechanicsIdentity.Capture(body);
            Write("placement-mechanics-before.json",scene);
            var ignored=new bool[shapes.Length,shapes.Length];
            for(int i=0;i<shapes.Length;i++)for(int j=i+1;j<shapes.Length;j++)
                ignored[i,j]=Physics.GetIgnoreCollision(shapes[i],shapes[j]);
            var shift=Vector3.up * (float)dy;
            root.gameObject.SetActive(false);
            try { root.transform.position=positions[root]+shift; }
            finally { root.gameObject.SetActive(true); }
            // Re-registration reset these per-body settings to the project defaults
            // in 6000.3.19f1. The scene's global solver settings stayed unchanged.
            foreach(var pair in settings)
            {
                var link=pair.Key;
                var saved=pair.Value;
                if(link.sleepThreshold!=saved.sleepThreshold) link.sleepThreshold=saved.sleepThreshold;
                if(link.solverIterations!=saved.solverIterations) link.solverIterations=saved.solverIterations;
                if(link.solverVelocityIterations!=saved.solverVelocityIterations)
                    link.solverVelocityIterations=saved.solverVelocityIterations;
            }
            for(int i=0;i<shapes.Length;i++)for(int j=i+1;j<shapes.Length;j++)
                if(Physics.GetIgnoreCollision(shapes[i],shapes[j])!=ignored[i,j])
                    Physics.IgnoreCollision(shapes[i],shapes[j],ignored[i,j]);
            Physics.SyncTransforms();
            var after=MeasureStart();
            Write("start-after.json",JsonUtility.ToJson(after));
            var placedScene=ArticulatedMechanicsIdentity.Capture(body);
            Write("placement-mechanics-after.json",placedScene);
            var placedLinks=ArticulatedMusclePathOwner.PlacementLinksJson(body);
            Write("placement-links-after.json",placedLinks);
            SoleInitialPlacement.Verify(before.floor,before.left,before.right,before.lowestOther,
                dy,after.left,after.right,after.lowestOther);
            MuscleHingeWire.Require(placedScene==scene && world.physicsSteps==0 && !world.Running && !world.Connected,
                "Initial placement changed the mechanics or clock.");
            MuscleHingeWire.Require(placedLinks==links,"Initial placement changed per-link settings.");
            foreach(var pair in positions)
            {
                var link=pair.Key;
                MuscleHingeWire.Require(Vector3.Distance(link.transform.position,pair.Value+shift)<=SoleInitialPlacement.Tolerance &&
                    link.linearVelocity.Equals(Vector3.zero) && link.angularVelocity.Equals(Vector3.zero),
                    "Initial rigid translation or rest failed for "+link.name);
            }
            MuscleHingeWire.Require(before.floor==after.floor && Math.Abs(after.pelvis-before.pelvis-dy)<=SoleInitialPlacement.Tolerance,
                "Floor or root changed outside initial placement.");
            body.initialPelvisHeight=after.pelvis;
            body.SynchronizeSkin();
        }

        Reply Capture(string operation, long sequence, bool captureObservations)
        {
            mechanics.CheckUnchanged();
            var s = owner.Capture();
            if (captureObservations)
            {
                var body = world.Avatar;
                // These are the original encoded body/contact observations, including
                // their existing limitations. Muscle activation is owned by the host;
                // legacy body telemetry must not stand in for that dynamic state.
                observationsJson = JsonUtility.ToJson(new Observations {
                    physicsStep = s.PhysicsStep, bodyJson = JsonUtility.ToJson(BodyFrame.Capture(body, s.PhysicsStep)),
                    contactsJson = body.links.Values.OrderBy(l => l.name, StringComparer.Ordinal).Select(l => JsonUtility.ToJson(ContactFrame.Capture(body, l, s.PhysicsStep))).ToArray(),
                    skullJson = new[] { JsonUtility.ToJson(SkullMotionCapture.Capture(body, s.PhysicsStep, "centre", Vector3.zero)),
                        JsonUtility.ToJson(SkullMotionCapture.Capture(body, s.PhysicsStep, "left", new Vector3(-.0625f, 0, 0))),
                        JsonUtility.ToJson(SkullMotionCapture.Capture(body, s.PhysicsStep, "right", new Vector3(.0625f, 0, 0))) }
                });
            }
            if (captureObservations && plantar != null)
                Write("plantar-" + s.PhysicsStep.ToString("D6") + ".json",
                    JsonUtility.ToJson(new PlantarContactCapture.Endpoint {
                        sessionId = configuration.sessionId, sequence = sequence, physicsStep = s.PhysicsStep,
                        stateHash = s.StateHash, observationsHash = Digest(observationsJson),
                        feet = plantar.Select(p => p.Snapshot()).ToArray()
                    }));
            // Inspections replay the original endpoint observation, including its
            // wall receipt timestamp. They do not manufacture another sample.
            return new Reply { protocol = configuration.protocol, sessionId = configuration.sessionId, configurationHash = configurationHash,
                operation = operation, sequence = sequence, unity = Application.unityVersion, isolated = world.IsolatedQualification,
                paused = !world.Running, connected = world.Connected, physicsStep = s.PhysicsStep, physicsStepMs = s.PhysicsStepMs,
                physicalTimeMs = s.PhysicalTimeMs, bodyFingerprint = s.BodyFingerprint, plantFingerprint = s.PlantFingerprint,
                geometryJson = owner.GeometryJson, stateJson = s.StateJson, stateHash = s.StateHash, lastAppliedEffortId = s.LastEffortId,
                observationsJson = observationsJson, observationsHash = Digest(observationsJson), applicationsJson = owner.LastApplicationsJson,
                mechanicsDiagnosticJson = mechanics.Json(),
                paths = s.Paths.Select(p => new MuscleHingeWire.Path { muscleId = p.MuscleId, pathFingerprint = p.PathFingerprint,
                    lengthMeters = p.MusculotendonLengthMeters, velocityMetersPerSecond = p.MusculotendonVelocityMetersPerSecond }).ToArray() };
        }
        void Write(string name, string text)
        {
            string path = Path.Combine(directory, name), temporary = path + ".tmp";
            using (var stream = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            using (var writer = new StreamWriter(stream, new UTF8Encoding(false, true))) writer.Write(text);
            File.Move(temporary, path);
        }
        void Fail(Exception error)
        {
            Debug.LogException(error);
            if (ownsDirectory)
            {
                try { Write("failure.json", JsonUtility.ToJson(new Failure { protocol = configuration?.protocol ?? Protocol, sessionId = configuration?.sessionId,
                    error = error.ToString(), lastAcknowledgedSequence = last?.sequence ?? 0, observedPhysicsStep = world.physicsSteps,
                    advanceAttempted = advanceAttempted, lastAcknowledged = last })); }
                catch (Exception preservationError) { Debug.LogException(preservationError); }
            }
        }
    }
}

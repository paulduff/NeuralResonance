"""Prepare and analyse signed ankle loads and movement from two completed captures."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import shutil
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ankle_moments as m
import named_muscle_native_analysis as n
import native_plantar_study as p

MUSCLES = ("tibant", "soleus", "tibpost", "perlong", "perbrev")
SIDES = {"l": "left_foot", "r": "right_foot"}
NAMES = sorted(a+"_"+s for s in SIDES for a in MUSCLES)
PULLS = ["quiet", *NAMES, "quiet-inspected"]
PASSIVE = {"drop": 50, "half-step": 100, "floor": 50, "floor-half": 100, "floor-repeat": 50}
LIMITS = dict(forceNewtons=1e-10, pathLengthMeters=2e-12, nativePointMeters=2e-6, responseRadians=1e-6)
SOURCES = {
    "pulls": ("named-muscle-native-20261123-998900",
              "B159F247350010364D1A8ABF53C96FBFAFEDB154195EDB10ED79E1DFD773E30E",
              ["named-native-analysis.json", "frame-review/mapped-lower-leg-paths.json", "native/protocol.json"], PULLS),
    "passive": ("sole-start-20261214-4c1b0c",
                "F04F9DCC6017B553CFD065C2959B14263BB9395B32B25C456EF154DA38591ECF",
                ["sole-start.json"], PASSIVE)
}


def inputs(group):
    _, _, records, cases = SOURCES[group]
    return records + ["window-status.json"] + ["native/"+name+"/acknowledged.jsonl" for name in cases]


def prepare():
    assert not p.point.h.git("status", "--porcelain")
    revision = p.point.h.git("rev-parse", "HEAD")
    assert revision == p.point.h.git("rev-parse", "origin/main")
    name = "ankle-moments-"+datetime.now(timezone.utc).strftime("%Y%m%d")+"-"+uuid.uuid4().hex[:6]
    root, backup = p.WORK/name, p.PROTECTED/name
    assert not root.exists() and not backup.exists()
    root.mkdir()
    p.point.paired.archive_source(root, revision)
    for key, (source, manifest, _, _) in SOURCES.items():
        directory = p.WORK/source
        assert p.digest(directory/"backup-manifest.json") == manifest
        assert Path(p.read(directory/"backup-manifest.json")["Destination"]) == p.PROTECTED/source
        p.protect(directory, root/key, inputs(key))
    shutil.copyfile(root/"source/tools/backup-unity-run.ps1", root/"backup-run.ps1")
    p.write(root/"configuration.json", dict(Revision=revision, BackupDestination=str(backup),
            NoLiveMonitoring=True, AnkleMomentStudy=True, ExpectedAnkleControls=17, NativeUnityExecuted=False,
            PythonExecutable=sys.executable, PythonExecutableSha256=p.digest(sys.executable),
            PythonRuntime=p.storage.dependencies(),
            PackageFiles=[dict(Path=f.relative_to(root).as_posix(), Sha256=p.digest(f))
                          for f in sorted(root.rglob("*")) if f.is_file()]))
    preflight(root)
    print(root, flush=True)


def preflight(root):
    cfg = p.read(root/"configuration.json")
    assert cfg["AnkleMomentStudy"] and cfg["ExpectedAnkleControls"] == 17
    assert cfg["NoLiveMonitoring"] and not cfg["NativeUnityExecuted"]
    assert root.parent == p.WORK and Path(cfg["BackupDestination"]) == p.PROTECTED/root.name
    assert cfg["PythonRuntime"] == p.storage.dependencies()
    assert p.digest(sys.executable) == cfg["PythonExecutableSha256"]
    for entry in cfg["PackageFiles"]:
        assert p.digest(root/entry["Path"]) == entry["Sha256"], entry["Path"]
    for key, (_, manifest, _, _) in SOURCES.items():
        p.checked_subset(root/key, manifest, inputs(key))
        status = p.read(root/key/"window-status.json")
        assert status["Status"] == "DIAGNOSTICS_COMPLETE" and status["NativeUnityExecuted"]
    print("Both original inventories and the frozen analysis are preserved. No model or test executed by preflight.")


def load(root, key, case, seen):
    passive = key == "passive"
    count = PASSIVE[case] if passive else 8
    rows = n.rows(root/key/"native"/case/"acknowledged.jsonl")
    assert len(rows) == count+1
    first = rows[0]
    session = first["sessionId"]
    assert session and session not in seen
    seen.add(session)
    dt = n.real(first["physicsStepMs"])
    assert abs(dt - (2.5 if count == 100 else 5.)) < 1e-6
    for i, a in enumerate(rows):
        assert a["physicsStep"] == i and a["sessionId"] == session
        assert a["configurationHash"] == first["configurationHash"]
        assert n.real(a["physicsStepMs"]) == dt and n.real(a["physicalTimeMs"]) == dt*i
        assert a["unity"] == "6000.3.19f1" and a["paused"] and a["isolated"] and not a["connected"]
        assert a["geometryJson"] == first["geometryJson"] and a["bodyFingerprint"] == n.sha(a["geometryJson"])
        assert a["stateHash"] == n.sha(a["stateJson"])
        assert [q["muscleId"] for q in a["paths"]] == (["tibant_l", "tibant_r"] if passive else NAMES)
    return rows


def indexed(raw):
    links = json.loads(raw)["links"]
    table = {link["id"]: link for link in links}
    assert len(links) == len(table) == 15
    return table


def directions(arms):
    result = {}
    for side in SIDES:
        for size in (1, 2, 5):
            columns = {name: arms[name+"_"+side] for name in MUSCLES[:size]}
            result[side+str(size)] = m.coverage(columns)
    return result


def measure(a, geometry, paths, selected=None, following=None):
    """A step reply reports forces applied at the previous physical endpoint."""
    states = indexed(a["stateJson"])
    frames = {foot: m.frame(geometry[foot], states[foot]) for foot in SIDES.values()}
    lengths = {r["muscleId"]: n.real(r["lengthMeters"]) for r in a["paths"]}
    points = None if following is None else iter(json.loads(following["applicationsJson"])["points"])
    values, checks = {}, []
    for name, anchors in paths.items():
        foot = SIDES[name[-1]]
        pivot, axes = frames[foot]
        mask = [b["BodyId"] == foot for b in anchors]
        estimates = [m.position(b, states[b["BodyId"]]) for b in anchors]
        if points is None:
            positions = estimates
        else:
            raw = [next(points) for _ in anchors]
            positions = [n.bitsvec(r["pointBits"]) for r in raw]
            for r, b, pos, estimate in zip(raw, anchors, positions, estimates, strict=True):
                assert (r["muscleId"], r["attachmentId"], r["bodyId"]) == (name, b["AttachmentId"], b["BodyId"])
                assert max(map(abs, n.sub(pos, estimate))) <= LIMITS["nativePointMeters"]
        length, forces = m.path_forces(positions)
        if name in lengths:
            # The passive player declares only the two tibant paths. Its sampled
            # world points were evaluated as float32, our FK in binary64.
            bound = LIMITS["pathLengthMeters"] if points is not None else 2*math.sqrt(3)*(len(anchors)-1)*LIMITS["nativePointMeters"]
            assert abs(length-lengths[name]) <= bound, (name, length, lengths[name])
        arms = m.project(positions, forces, mask, pivot, axes)
        errors = [abs(arm-m.by_length(positions, mask, pivot, axis, h))
                  for arm, axis in zip(arms, axes, strict=True) for h in (1e-5, 5e-6)]
        assert max(errors) <= 2e-10, (name, errors)
        record = dict(name=name, armXZMetres=arms, lengthMetres=length, lengthDerivativeErrorMetres=max(errors))
        if points is not None:
            tension = 40. if selected == name else 0.
            applied = [n.bitsvec(r["appliedBits"]) for r in raw]
            rounding = 0.
            for r, f, actual, pos, moving in zip(raw, forces, applied, positions, mask, strict=True):
                requested = tuple(n.real(r["requested"+k+"Bits"]) for k in "XYZ")
                assert actual == tuple(map(n.f32, requested))
                ideal = n.mul(f, tension)
                assert max(map(abs, n.sub(ideal, requested))) <= LIMITS["forceNewtons"]
                if moving:
                    rounding += math.dist(pivot, pos)*math.dist(ideal, actual)
            torque = m.project(positions, applied, mask, pivot, axes)
            assert max(map(abs, n.sub(torque, n.mul(arms, tension)))) <= rounding + 1e-13
            record.update(appliedXZNm=torque, tensionN=tension, roundingBoundNm=rounding)
        values[name] = arms
        checks.append(record)
    assert points is None or next(points, None) is None
    return dict(step=a["physicsStep"], ms=n.real(a["physicalTimeMs"]), paths=checks, directions=directions(values))


def response(name, active, quiet, old, history):
    foot = SIDES[name[-1]]
    delta = []
    for a, q in zip(active, quiet, strict=True):
        assert a["physicalTimeMs"] == q["physicalTimeMs"]
        x, y = indexed(a["stateJson"]), indexed(q["stateJson"])
        assert x.keys() == y.keys()
        diff = {k: n.sub(n.bitsvec(x[k]["jointPositionBits"]), n.bitsvec(y[k]["jointPositionBits"])) for k in x}
        assert len(diff[foot]) == 3
        delta.append(diff[foot][:2])
    # The original metric takes the maximum across all links at the final endpoint.
    assert max(abs(v) for d in diff.values() for v in d) == old["maximumJointResponseRadians"]
    assert delta[:2] == [(0., 0.)]*2
    signed_peak = tuple(max(column, key=abs) for column in zip(*delta, strict=True))
    torque = [next(r["appliedXZNm"] for r in frame["paths"] if r["name"] == name) for frame in history]
    return dict(muscle=name, foot=foot, appliedXZNm=torque, signedDeltaSlots01Radians=delta,
                firstResponse=delta[2], finalResponse=delta[-1], signedPeak=signed_peak,
                finalAboveOriginalResolution=[abs(d) > LIMITS["responseRadians"] for d in delta[-1]])


def analyse(root):
    preflight(root)
    prior = p.read(root/"pulls/named-native-analysis.json")
    assert prior["nativeAccountingPassed"] and prior["originalQuietMotionExact"] and prior["limits"] == LIMITS
    baseline = {r["muscle"]: r for r in prior["responses"]}
    assert sorted(baseline) == NAMES
    protocol = p.read(root/"pulls/native/protocol.json")
    assert protocol["prescribedTensionNewtons"] == 40 and protocol["passivePreludeSteps"] == 1
    assert [(r["name"], r["muscle"]) for r in protocol["cases"]] == [(k, k if k in NAMES else "") for k in PULLS]
    floor = p.read(root/"passive/sole-start.json")
    assert floor["mechanicalChecksPassed"] and floor["rawAndMotionRepeat"]
    mapped = p.read(root/"pulls/frame-review/mapped-lower-leg-paths.json")
    paths = {r["path"]["MuscleId"]: r["path"]["Anchors"] for r in sorted(mapped["paths"], key=lambda r:r["path"]["MuscleId"])}
    assert list(paths) == NAMES and len(mapped["paths"]) == 10 and sum(map(len, paths.values())) == 44
    seen, responses, recorded, passive = set(), [], {}, {}
    for name in PULLS:
        rows = load(root, "pulls", name, seen)
        if name == "quiet":
            quiet = rows
            geometry = indexed(quiet[0]["geometryJson"])
            declarations = json.loads(json.loads(quiet[0]["geometryJson"])["declarationsJson"])["paths"]
            for side, foot in SIDES.items():
                assert geometry[foot]["parent"] == foot.replace("_foot", "_shin")
                assert geometry[foot]["jointFriction"] == 0
        assert indexed(rows[0]["geometryJson"]) == geometry
        assert json.loads(json.loads(rows[0]["geometryJson"])["declarationsJson"])["paths"] == declarations
        assert [a["stateJson"] for a in rows[:2]] == [a["stateJson"] for a in quiet[:2]]
        assert [a["operation"] for a in rows] == ["hello", "prelude"] + ["step"]*7
        assert not rows[1]["applicationsJson"]
        history = [measure(rows[i-1], geometry, paths, name, rows[i]) for i in range(2, 9)]
        recorded[name] = history
        assert history[0]["directions"] == recorded["quiet"][0]["directions"]
        if name in NAMES:
            result = response(name, rows, quiet, baseline[name], history)
            responses.append(result)
            print(name, "first ankle moment X/Z Nm", result["appliedXZNm"][0],
                  "final ankle slots 0/1 minus quiet rad", result["finalResponse"], flush=True)
        else:
            assert history == recorded["quiet"] and [a["stateHash"] for a in rows] == [a["stateHash"] for a in quiet]
    counts = {}
    for name in PASSIVE:
        rows = load(root, "passive", name, seen)
        g = json.loads(rows[0]["geometryJson"])
        assert indexed(rows[0]["geometryJson"]) == geometry, name
        assert json.loads(g["declarationsJson"])["paths"] == [d for d in declarations if d["id"].startswith("tibant_")]
        history = [measure(a, geometry, paths) for a in rows]
        passive[name] = history
        counts[name] = {group: {sign: sum(bool(row["directions"][group][sign] and row["directions"][group][sign]["resolved"])
                                         for row in history) for sign in targets}
                        for group, targets in history[0]["directions"].items()}
        print(name, len(history), "passive poses with individually isolatable projections", counts[name], flush=True)
    assert passive["floor"] == passive["floor-repeat"]
    assert len(seen) == 17 and sum(map(len, passive.values())) == 355 and sum(map(len, recorded.values())) == 84
    p.write(root/"projected-pulls.json", recorded)
    p.write(root/"passive-geometry.json", passive)
    p.write(root/"ankle-moments.json", dict(
        controlsAndAccountingPassed=True, recordedPullSteps=84, passivePoses=355, pointApplications=3696,
        responses=responses, commonPrePullGeometry=recorded["quiet"][0]["directions"], passiveResolvedCounts=counts,
        numericalSignMarginMetres=m.MARGIN, groups={"1": MUSCLES[:1], "2": MUSCLES[:2], "5": MUSCLES},
        directGeneralizedTorqueQualified=False, activePullsInPassiveTrials=False, neuronalRecruitmentQualified=False,
        physiologicalCalibrationQualified=False, standingQualified=False))
    print("Recorded ankle loads and signed movements reconciled. Passive estimates use virtual rotations only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("prepare", "preflight", "analyse"))
    parser.add_argument("package", nargs="?", type=Path)
    args = parser.parse_args()
    if not __debug__ or (args.package is None) != (args.stage == "prepare"):
        parser.error("Require assertions and a frozen directory only for preflight or analysis.")
    if args.stage == "prepare":
        prepare()
    else:
        {"preflight": preflight, "analyse": analyse}[args.stage](args.package.resolve())

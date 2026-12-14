"""Reconcile a completed, isolated, profiled plantar feedback capture.

Host times are exclusive. The player clock is a second view of work during
the host round trip and must never be added to the host total.
"""
from collections import Counter
import json
from pathlib import Path
import uuid

PHASES=set("""
Other BodyAdvance CommandPublish ReplyWaitAndDecode ReplyValidation HeadInput FootInput
VestibularMechanics VestibularAdvance SensorySnapshot NucleusAndRouting NucleusStep
DescendingAdmission RecurrentAndRouting ReticularStep SpinalStep MotorPool DetailedMotorSample
MotorTransport MuscleClosure StatusRead Evidence Archive Keepalive
""".split())


def unique(pairs):
    value=dict(pairs)
    if len(value)!=len(pairs):raise ValueError("Duplicate cost field")
    return value


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=unique)


def natural(n):
    if type(n) is not int or n<0:raise ValueError(f"Invalid counter {n!r}")
    return n


def phases(report):
    if not __debug__:raise ValueError("Assertions required")
    rows=report["phases"]
    mapped={r["phase"]:r for r in rows}
    assert mapped.keys()==PHASES and len(rows)==len(mapped)
    for r in rows:
        if not natural(r["entries"]):assert r["ticks"]==r["managedBytes"]==0
    assert sum(natural(r["ticks"]) for r in rows)==natural(report["wallTicks"])>0
    assert sum(natural(r["managedBytes"]) for r in rows)==natural(report["threadManagedBytes"])
    for i in range(3):natural(report[f"gen{i}Collections"])
    assert natural(report["frequency"])>0
    return mapped


def player(directory,session,seq):
    def load(kind):return read(directory/f"{kind}-{seq:06d}.json")
    command,reply,cost=map(load,("request","reply","cost"))
    for item in (command,reply,cost):
        assert item["sessionId"]==session and item["sequence"]==seq and item["operation"]==command["operation"]
    for key in ("stateHash","observationsHash","physicsStep"):
        assert cost[key]==reply[key]
    assert reply["isolated"] and reply["paused"] and not reply["connected"]
    stepped=command["operation"] in ("prelude","step")
    assert cost["physicsStep"]==command["expectedStep"]+int(stepped)
    assert natural(cost["frequency"])>0
    for key in ("admissionTicks","operationTicks","captureTicks","physicsTicks"):natural(cost[key])
    assert cost["physicsTicks"]<=cost["operationTicks"]
    if not stepped:assert cost["physicsTicks"]==0
    return cost


def analyse_case(folder):
    if not __debug__:raise ValueError("Assertions required")
    cfg=read(folder/"cost-settings.json");total=read(folder/"cost-duration.json")
    result=read(folder/"result.json")
    assert result["completed"] and result["actualUnityExecuted"] and not result["standingQualified"]
    assert cfg["version"]=="native-feedback-cost-v1" and cfg["profile"] and cfg["cpuReference"] and not cfg["liveServices"]
    assert cfg["condition"]==result["condition"] and result["condition"]["name"]==folder.name
    assert cfg["motorCells"]==cfg["unitBindings"]==294 and cfg["muscles"]==2 and cfg["plantarFibres"]==8
    assert cfg["motorContacts"]>=cfg["motorCells"] and cfg["vestibularFibres"]>2
    session=uuid.UUID(cfg["session"]).hex
    directory=folder/"tendon-bridge"
    rows=[json.loads(line,object_pairs_hook=unique) for line in (folder/"cost.jsonl").read_text(encoding="utf-8-sig").splitlines()]
    assert len(rows)==result["physicalIntervals"]==total["completedIntervals"]==16
    assert total["bodyMs"]==len(rows)*cfg["physicsStepMs"]>0
    assert sum(r["publications"] for r in rows)==result["publications"]
    commands=sorted(directory.glob("request-*.json"))
    assert len(commands)==len(list(directory.glob("reply-*.json")))==len(list(directory.glob("cost-*.json")))
    native={seq:player(directory,session,seq) for seq in range(1,len(commands)+1)}
    assert native[1]["operation"]=="prelude" and native[len(native)]["operation"]=="stop"
    assert [n["physicsStep"] for n in native.values() if n["operation"]=="step"]==list(range(2,18))
    assert len({n["frequency"] for n in native.values()})==1
    previous=rows[0]["previousSequence"]
    assert 4<=previous<len(native) and native[previous]["physicsStep"]==1
    setup=[native[i]["operation"] for i in range(2,previous+1)]
    assert setup.count("bind")==1 and set(setup)=={"bind","inspect"}
    ticks=Counter();allocations=Counter();calls=Counter();player_counts=Counter()
    advance=cfg["condition"]["sensorySteps"]*cfg["vestibularFibres"]
    for number,r in enumerate(rows,1):
        assert r["closed"]==number and r["step"]==number+1 and r["previousSequence"]==previous
        end=r["lastSequence"]
        assert previous<r["observationSequence"]<=end<len(native)
        assert r["report"]["frequency"]==total["frequency"]
        values=phases(r["report"])
        for key,p in values.items():
            calls[key]+=p["entries"];ticks[key]+=p["ticks"];allocations[key]+=p["managedBytes"]
        def entries(key):return values[key]["entries"]
        assert entries("CommandPublish")==entries("ReplyWaitAndDecode")==entries("ReplyValidation")==end-previous
        assert entries("Keepalive")==natural(r["keepaliveInspections"])
        # Verify the pose at the start, issue one step, read its endpoint,
        # then verify the pose again at muscle closure. A keepalive adds
        # precisely one inspection and can never own the step.
        assert end-previous==4+entries("Keepalive")
        assert previous+2<=r["observationSequence"]<=end-2
        assert entries("BodyAdvance")==entries("HeadInput")==entries("FootInput")==entries("MuscleClosure")==1
        assert entries("VestibularAdvance")==entries("SensorySnapshot")==advance
        assert entries("Archive")==r["publications"]+1 and r["publications"]>0
        assert entries("StatusRead")>=r["publications"]+1
        for seq in range(previous+1,end+1):
            n=native[seq]
            assert n["operation"]==("step" if seq==r["observationSequence"] else "inspect")
            assert n["physicsStep"]==number+int(seq>=r["observationSequence"])
            for key in ("admissionTicks","operationTicks","captureTicks","physicsTicks"):
                player_counts[key]+=n[key]
        previous=end
    assert previous==len(native)-1
    assert all(calls[p]>0 for p in ("NucleusStep","ReticularStep","SpinalStep","DetailedMotorSample","Evidence"))
    duration=natural(total["wallTicks"])
    assert 0<sum(ticks.values())<=duration
    seconds=duration/total["frequency"]
    native_hz=native[1]["frequency"]
    return dict(session=session,condition=cfg["condition"],visible=cfg["visible"],
        settings=cfg,physicalMs=total["bodyMs"],elapsedSeconds=seconds,
        biologicalSecondsPerWallSecond=total["bodyMs"]/(1000*seconds),
        hostExclusiveMs={k:t*1000/total["frequency"] for k,t in ticks.most_common()},
        betweenIntervalsMs=(duration-sum(ticks.values()))*1000/total["frequency"],
        calls=dict(calls),ownerManagedBytes=dict(allocations),
        largestSampledHostWorkingSetBytes=max(natural(r["workingSetBytes"]) for r in rows),
        largestSampledHostHeapBytes=max(natural(r["managedHeapBytes"]) for r in rows),
        playerOverlappingMs={k.removesuffix("Ticks"):t*1000/native_hz for k,t in player_counts.items()},
        coldFirstIntervalIncluded=True,playerPhysicsIncludedInOperation=True,wholeBrainMeasured=False,
        gpuSpeedupMeasured=False,standingQualified=False)


def analyse(root:Path):
    if not __debug__:raise ValueError("Assertions required")
    result=read(root/"result.json")
    assert result["completed"] and result["expectedCases"]==result["completedCases"]==4
    assert result["version"]=="native-plantar-spinal-feedback-v1"
    cases=[analyse_case(root/f"{arm}-{steps}") for steps in (8192,16384) for arm in ("cut","touch")]
    assert len({c["session"] for c in cases})==4 and len({c["visible"] for c in cases})==1
    for c in cases:
        assert c["condition"]["sensorySteps"]==int(c["condition"]["name"].split("-")[1])
    return cases

"""Analytic controls for cost accounting. No Unity, neuronal model or recorded study."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyse_feedback_cost as cost


class FeedbackCostChecks(unittest.TestCase):
    def setUp(self):
        scratch=tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder=Path(scratch.name)/"touch-8192"
        (self.folder/"tendon-bridge").mkdir(parents=True)
        case=dict(name=self.folder.name,sensorySteps=8192,muscleSubsteps=160)
        self.save("cost-settings.json",dict(version="native-feedback-cost-v1",profile=True,session="a"*32,
            cpuReference=True,liveServices=False,motorCells=294,unitBindings=294,plantarFibres=8,muscles=2,
            motorContacts=294,vestibularFibres=4,physicsStepMs=5,condition=case,visible=False))
        self.save("result.json",dict(completed=True,condition=case,physicalIntervals=16,publications=512,
            actualUnityExecuted=True,standingQualified=False))
        self.rows=[]
        seq=0

        def command(op,step):
            nonlocal seq
            seq+=1
            key=dict(sessionId="a"*32,operation=op,sequence=seq)
            reply=dict(**key,physicsStep=step,stateHash="b"*64,observationsHash="c"*64)
            self.save(f"tendon-bridge/request-{seq:06d}.json",dict(**key,expectedStep=step-int(op in ("step","prelude"))))
            self.save(f"tendon-bridge/reply-{seq:06d}.json",dict(**reply,paused=True,connected=False,isolated=True))
            self.save(f"tendon-bridge/cost-{seq:06d}.json",dict(**reply,admissionTicks=2,operationTicks=4,
                captureTicks=2,physicsTicks=3 if op in ("step","prelude") else 0,frequency=10000))

        command("prelude",1);command("bind",1);command("inspect",1);command("inspect",1)
        for k in range(1,17):
            previous=seq
            command("inspect",k);command("step",k+1);command("inspect",k+1)
            observed=seq-1
            if k==2:command("inspect",k+1)  # timed keepalive
            command("inspect",k+1)
            entries=dict(VestibularAdvance=32768,SensorySnapshot=32768,CommandPublish=seq-previous,
                ReplyWaitAndDecode=seq-previous,ReplyValidation=seq-previous,Keepalive=int(k==2),Archive=33,StatusRead=33)
            phases=[dict(phase=p,entries=entries.get(p,1),ticks=1 if p!="Keepalive" else 0,
                         managedBytes=12 if p!="Keepalive" else 0) for p in sorted(cost.PHASES)]
            wall=len(cost.PHASES)-1
            self.rows.append(dict(previousSequence=previous,lastSequence=seq,observationSequence=observed,closed=k,step=k+1,
                publications=32,keepaliveInspections=int(k==2),workingSetBytes=3000,managedHeapBytes=1100,
                report=dict(frequency=1000,gen0Collections=0,gen1Collections=0,gen2Collections=0,
                    wallTicks=wall,threadManagedBytes=wall*12,phases=phases)))
        command("stop",17)
        self.save("cost-duration.json",dict(frequency=1000,wallTicks=16*len(cost.PHASES),completedIntervals=16,bodyMs=80))

    def save(self,name,value):
        (self.folder/name).write_text(json.dumps(value),encoding="utf-8")

    def run_analysis(self):
        (self.folder/"cost.jsonl").write_text("".join(json.dumps(r)+"\n" for r in self.rows),encoding="utf-8")
        return cost.analyse_case(self.folder)

    def test_distinct_clocks_and_overlapping_physics(self):
        r=self.run_analysis()
        self.assertEqual(r["betweenIntervalsMs"],16)
        self.assertEqual(r["hostExclusiveMs"]["Archive"],16)
        self.assertEqual(r["playerOverlappingMs"]["physics"],4.8)
        self.assertEqual(r["playerOverlappingMs"]["operation"],26)
        self.assertEqual(r["calls"]["Keepalive"],1)
        self.assertAlmostEqual(sum(r["hostExclusiveMs"].values())+16,r["elapsedSeconds"]*1000)
        self.assertEqual(r["calls"]["VestibularAdvance"],16*32768)

    def test_missing_interval(self):
        del self.rows[1]
        with self.assertRaises(AssertionError):self.run_analysis()

    def test_double_count_is_rejected(self):
        self.rows[3]["report"]["wallTicks"]-=1
        with self.assertRaises(AssertionError):self.run_analysis()

    def test_missing_allocation_is_rejected(self):
        self.rows[3]["report"]["threadManagedBytes"]+=1
        with self.assertRaises(AssertionError):self.run_analysis()

    def test_inspection_cannot_own_a_step(self):
        self.rows[1]["observationSequence"]+=1
        with self.assertRaises(AssertionError):self.run_analysis()

    def test_extra_player_physics_is_rejected(self):
        path="tendon-bridge/cost-000003.json"
        value=cost.read(self.folder/path);value["physicsTicks"]=1;self.save(path,value)
        with self.assertRaises(AssertionError):self.run_analysis()

    def test_foreign_measurement_is_rejected(self):
        path="tendon-bridge/cost-000004.json"
        value=cost.read(self.folder/path);value["stateHash"]="d"*64;self.save(path,value)
        with self.assertRaises(AssertionError):self.run_analysis()

    def test_duplicate_phase_is_rejected(self):
        items=self.rows[-1]["report"]["phases"]
        items[-1]=items[0]
        with self.assertRaises(AssertionError):self.run_analysis()


if __name__=="__main__":
    if not __debug__:raise ValueError("Assertions required.")
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(FeedbackCostChecks)
    assert suite.countTestCases()==8
    result=unittest.TextTestRunner(verbosity=2,stream=sys.stdout).run(suite)
    if not result.wasSuccessful() or result.testsRun!=8 or result.skipped:raise SystemExit(1)

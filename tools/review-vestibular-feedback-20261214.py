"""Review the reported mixed feedback and actual recipient outcome from saved records only."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/vestibular-feedback-20261214-b6f861')
REVISION='0684c59091cc7b29c44012c569964eceb5eb8e41'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists()
    common=module('mixed_review_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('mixed_review_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=common.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(common,PACKAGE,REVISION)
    frozen=module('frozen_mixed_component',PACKAGE/'source/tools/vestibular_convergence_study.py')
    frozen.preflight(PACKAGE)
    assert common.digest(PACKAGE/'managed-runtime-before.json')==common.digest(PACKAGE/'managed-runtime-after.json')
    def compare_saved(path,value):assert value==common.read(path),str(path)
    frozen.write=compare_saved;frozen.check_tests(PACKAGE)
    status=common.read(PACKAGE/'window-status.json');analysis=common.read(PACKAGE/'analysis.json')
    assert proof['manifestSha256']=='6FEF33E310E2D19EA088F4B22ADF0474C27DA997C896B6CACB7DD5CFA80921D0'
    assert status['PassedTests']==275 and analysis['newControls']==14 and analysis['existingRegressions']==261
    assert analysis['originalCanalEquivalenceCases']==6 and analysis['directProjectionCases']==4
    cases=analysis['mixedCases']
    assert len(cases)==4 and sum(c['frames'] for c in cases)==72 and sum(c['recipientReceipts'] for c in cases)==144
    assert sum(len(c['sourceCrossings']) for c in cases)==sum(len(c['contactDeliveries']) for c in cases)==2
    assert all(c['projectedEvents']==0 for c in cases)
    for k in ('NoLiveMonitoring','ComponentChecksPassed','FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):assert status[k],k
    for k in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):assert status[k] is False,k
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
        passedCases=275,newControls=14,existingRegressions=261,frames=72,recipientReceipts=144,
        passiveControlCrossings=2,passiveControlContactArrivals=2,actualProjectedEvents=0,
        prescribedHeadPeer=True,directOriginalStepProjections=4,originalCanalEquivalenceCases=6,exactTestMultiplicity=True,savedAnalysisReproducedExactly=True,
        mixedSourceContactOwnershipPassed=True,originalCanalEquivalencePassed=True,modelsExecutedDuringReview=False,testsExecutedDuringReview=False,pendingCaptureAccessed=False,
        physiologicalCalibrationQualified=False,independentCoupledAccuracyQualified=False,nativeOtolithIntegrationQualified=False,standingQualified=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analysis.json','window-status.json','source-declaration.json'):shutil.copyfile(PACKAGE/name,out/name)
    shutil.copyfile(__file__,out/Path(__file__).name)
    backup.mkdir();entries=[]
    for path in sorted(out.iterdir()):
        shutil.copyfile(path,backup/path.name);assert common.digest(path)==common.digest(backup/path.name)
        entries.append(dict(Path=path.name,Bytes=path.stat().st_size,Sha256=common.digest(path),LogByteSnapshot=False))
    manifest=json.dumps(dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries),indent=2)+'\n'
    for folder in (out,backup):(folder/'backup-manifest.json').write_text(manifest,encoding='utf-8')
    assert common.digest(out/'backup-manifest.json')==common.digest(backup/'backup-manifest.json')
    print(json.dumps(dict(preservation=proof,passedCases=275,reviewFiles=len(entries),reviewBackup=str(backup))),flush=True)

if __name__=='__main__':main()

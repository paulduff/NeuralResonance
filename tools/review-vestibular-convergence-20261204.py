"""Review the reported mixed vestibular component outcome from saved records only."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/vestibular-convergence-20261204-bfd603')
REVISION='ad13b841426b42d18e8a55b54b01d18bde18762e'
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
    assert status['PassedTests']==261 and analysis['newMixedControls']==17 and analysis['existingRegressions']==244 and analysis['originalCanalEquivalenceCases']==6
    for k in ('NoLiveMonitoring','ComponentChecksPassed','FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):assert status[k],k
    for k in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):assert status[k] is False,k
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
        passedCases=261,newMixedControls=17,existingRegressions=244,originalCanalEquivalenceCases=6,exactTestMultiplicity=True,savedAnalysisReproducedExactly=True,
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
    print(json.dumps(dict(preservation=proof,passedCases=261,reviewFiles=len(entries),reviewBackup=str(backup))),flush=True)

if __name__=='__main__':main()

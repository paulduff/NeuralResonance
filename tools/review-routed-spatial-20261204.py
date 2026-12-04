"""Review completed spatial evidence without a model, native player or test rerun."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/routed-spatial-20261204-f3f458')
REVISION='b1fb205b57fb6f2d17c7a9bb884e39c40ca49187'
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review'); assert not out.exists()
    c=module('spatial_review_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('spatial_review_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=c.verify(PACKAGE,[],REVISION,'DIAGNOSTICS_COMPLETE',0,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    frozen=module('completed_spatial_package',PACKAGE/'source/tools/routed_spatial_study.py'); frozen.preservation(PACKAGE)
    analysis=c.read(PACKAGE/'analysis.json'); status=c.read(PACKAGE/'window-status.json'); controls=c.read(PACKAGE/'spatial-controls.json')
    assert controls==dict(testsRun=12,passed=True,analyticSyntheticInputs=True,bodyModelsExecuted=False)
    assert status['PassedSpatialControls']==12 and status['SavedSpatialCriteriaPassed'] and status['OriginalCaptureAndBackupsPreserved']
    assert analysis['completed'] and analysis['spatialReferenceCriteriaPassed'] and analysis['originalFailurePreserved']
    assert analysis['originalMotionStudyStatus']=='FAILED' and analysis['originalFailureCounts']=={'analytic length rate':98,'analytic power':16}
    assert not any(analysis[k] for k in ('originalIdealHingeCriteriaPassed','originalBoundsChanged','nativeKinematicClosureQualified',
        'finiteTimeTrajectoryQualified','movingLoadStudyRequalified','anatomicalCalibrationQualified','neuronalAuthorityQualified','avatarStandingQualified','modelsExecuted','nativePlayerExecuted'))
    # Reconcile saved arithmetic in memory only; do not replace any completed file.
    reference=module('completed_spatial_arithmetic',PACKAGE/'source/tools/routed_spatial_reference.py'); reproduced={}
    def retain(path,value):
        name=Path(path).name; assert name not in reproduced; reproduced[name]=value
    reference.write=retain; reference.compare(PACKAGE)
    assert set(reproduced)=={'analysis.json','spatial-reference-values.json'}
    for name,value in reproduced.items(): assert value==c.read(PACKAGE/name),name
    assert len(analysis['spatialReferences'])==196 and len(analysis['powerChecks'])==98
    assert all(r['passed'] for r in analysis['spatialReferences']+analysis['powerChecks'])
    poses={}
    for pose in ('original','bent-knees'):
        rows=[r for r in analysis['spatialReferences'] if r['pose']==pose]
        poses[pose]=dict(pathRecords=len(rows),maximumSpatialRateError=max(r['rateErrorMetersPerSecond'] for r in rows),
            maximumIdealHingeRateError=max(abs(r['originalIdealRateError']) for r in rows),
            maximumRemainingIdealError=max(abs(r['idealErrorAfterClosureAccounting']) for r in rows),
            maximumTransverseAngularSpeed=max(r['diagnostics']['transverseAngularSpeed'] for r in rows))
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,package=str(PACKAGE),revision=REVISION,
        preservation=proof,savedArithmeticReproducedExactly=True,passedAnalyticControls=12,passedSpatialPaths=196,passedPowerRecords=98,
        maximumRateErrorMetersPerSecond=analysis['maximumRateErrorMetersPerSecond'],maximumPowerErrorWatts=analysis['maximumPowerErrorWatts'],
        poses=poses,originalMovingKneeFailurePreserved=True,spatialArithmeticSupported=True,nativeKinematicClosureQualified=False,
        continuousMotionCauseEstablished=False,coupledTrajectoriesQualified=False,physiologyQualified=False,neuronalAuthorityQualified=False,
        standingQualified=False,newTestsExecuted=False,newModelsExecuted=False)
    out.mkdir()
    (out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analysis.json','spatial-controls.json','window-status.json'):
        shutil.copyfile(PACKAGE/name,out/name); assert c.digest(PACKAGE/name)==c.digest(out/name)
    print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__': main()

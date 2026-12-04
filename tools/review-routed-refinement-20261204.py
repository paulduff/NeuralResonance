"""Review completed native refinement and saved arithmetic, without integration."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/routed-refinement-20261204-f7e53f')
REVISION='ee8c0a06af25eedade234f3b444c2045df578813'
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');assert not out.exists()
    c=module('completed_hinge_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('completed_hinge_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=c.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    for entry in c.read(PACKAGE/'player-files.json'):
        Path(entry['Path']).relative_to(PACKAGE/'player');assert c.digest(entry['Path'])==entry['Sha256']
    status=c.read(PACKAGE/'window-status.json');analysis=c.read(PACKAGE/'analysis.json')
    assert status['PassedManagedChecks']==11 and status['PassedAnalyticControls']==18 and status['PassedAvatarBuildInputChecks']==8
    assert status['NativeAccountingPassed'] and status['UnityBuildSucceeded'] and status['ManagedRuntimePreserved']
    assert c.digest(PACKAGE/'managed-runtime-before.json')==c.digest(PACKAGE/'managed-runtime-after.json')
    frozen=module('completed_refinement_package',PACKAGE/'source/tools/routed_refinement_study.py')
    frozen.preflight(PACKAGE);reproduced=[]
    def check_saved(path,value):
        name=Path(path).name;assert name not in reproduced
        assert value==c.read(PACKAGE/name),name;reproduced.append(name)
    frozen.write=check_saved;frozen.check_tests(PACKAGE)
    reference=module('completed_refinement_arithmetic',PACKAGE/'source/tools/routed_refinement_analysis.py')
    reference.write=check_saved;reference.load.write=check_saved;reference.compare(PACKAGE)
    assert len(reproduced)==13
    exits=c.read(PACKAGE/'native-exits.json')
    assert len(exits)==28 and all(row['ExitCode']==0 and not row['TimedOut'] for row in exits)
    assert len({(r['Level'],r['Case']) for r in exits})==28
    assert analysis['originalMovingKneeFailureStatus']=='FAILED' and not analysis['originalBoundsChanged']
    checks=c.read(PACKAGE/'refinement-spatial-checks.json');power=c.read(PACKAGE/'refinement-power-checks.json')
    assert len(checks)==1372 and len(power)==343 and all(r['passed'] for r in checks+power)
    resolution=analysis['matchedResolution'];first,last=resolution[0],resolution[-1]
    failures=[]
    for n in ('legacy','n1','n2','n4'):
        rows=c.read(PACKAGE/f'load-checks-{n}.json');kinds=('analytic length rate','analytic power')
        failures.append(dict(level=n,checks=len(rows),failed=sum(not r['passed'] for r in rows),
            maxima={key:max(r['error'] for r in rows if r['label']==key) for key in kinds}))
    temporal=[dict(level=n,**{key:max(r[key] for r in analysis['temporalSamples'] if r['level']==n) for key in
        ('insertionCentralErrorMetersPerSecond','coordinateCentralErrorRadiansPerSecond','lengthCentralErrorMetersPerSecond')}) for n in ('n1','n2','n4')]
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,package=str(PACKAGE),revision=REVISION,
        preservation=proof,savedArithmeticReproducedExactly=True,reproducedFiles=reproduced,passedManagedControls=11,
        passedAnalyticControls=18,passedAssetControls=8,nativeCases=28,physicalSteps=448,pointForces=3920,constraintMoments=1568,
        spatialPathRecords=1372,powerRecords=343,forceAccountingPassed=True,originalBothPosesReplayExact=True,
        matchedResolution=resolution,maximumMatchedRateErrorReduction=first['maximumIdealHingeRateError']/last['maximumIdealHingeRateError'],
        rmsMatchedRateErrorReduction=first['rmsIdealHingeRateError']/last['rmsIdealHingeRateError'],
        finestOriginalIdealHingeBoundsPassed=analysis['finestIdealHingeBoundsPassed'],loadFailures=failures,
        temporalMaxima=temporal,trajectoryDifferences=[{k:v for k,v in row.items() if k!='samples'} for row in analysis['trajectoryDifferences']],
        originalFailurePreserved=True,timeStepSensitivityDemonstrated=True,nativeKinematicConsistencyQualified=False,
        independentCoupledAccuracyQualified=False,physiologyQualified=False,neuronalAuthorityQualified=False,standingQualified=False,
        newModelsExecuted=False,newTestsExecuted=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analysis.json','window-status.json','schedule-controls.json','refinement-controls.json','spatial-controls.json'):
        shutil.copyfile(PACKAGE/name,out/name);assert c.digest(PACKAGE/name)==c.digest(out/name)
    print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()

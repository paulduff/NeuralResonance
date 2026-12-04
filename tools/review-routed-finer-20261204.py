"""Reconcile reported finer native evidence without running physics or neurons."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/routed-finer-20261204-9daba5')
REVISION='780e6c8feb098b72358cd05b3cadf6f168632747'
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');assert not out.exists()
    c=module('finer_completed_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('finer_completed_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=c.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    for e in c.read(PACKAGE/'player-files.json'):
        Path(e['Path']).relative_to(PACKAGE/'player');assert c.digest(e['Path'])==e['Sha256']
    assert c.digest(PACKAGE/'managed-runtime-before.json')==c.digest(PACKAGE/'managed-runtime-after.json')
    status=c.read(PACKAGE/'window-status.json');analysis=c.read(PACKAGE/'analysis.json')
    assert status['PassedManagedChecks']==13 and status['PassedAnalyticControls']==18 and status['PassedAvatarBuildInputChecks']==8
    frozen=module('finer_completed_protocol',PACKAGE/'source/tools/routed_refinement_study.py')
    frozen.preflight(PACKAGE);reproduced=[]
    def check_saved(path,value):
        name=Path(path).name;assert name not in reproduced;assert value==c.read(PACKAGE/name),name;reproduced.append(name)
    frozen.write=check_saved;frozen.check_tests(PACKAGE)
    arithmetic=module('finer_completed_arithmetic',PACKAGE/'source/tools/routed_refinement_analysis.py')
    arithmetic.write=check_saved;arithmetic.load.write=check_saved;arithmetic.compare(PACKAGE)
    assert len(reproduced)==11 and analysis['priorFinestReplayExact'] is True
    assert analysis['originalLegacyReplayExact'] is None and analysis['originalBentReplayExact'] is None
    exits=c.read(PACKAGE/'native-exits.json');assert len(exits)==21 and len({(r['Level'],r['Case']) for r in exits})==21
    assert all(r['ExitCode']==0 and not r['TimedOut'] for r in exits)
    levels=[]
    for n in ('n4','n8','n16'):
        rows=c.read(PACKAGE/f'load-checks-{n}.json');summary=c.read(PACKAGE/f'load-analysis-{n}.json')
        assert summary['forceAccountingPassed'] and all(summary['exactControlPairs'].values())
        levels.append(dict(level=n,checks=len(rows),failedChecks=[r for r in rows if not r['passed']],
            idealHingeCriteriaPassed=summary['idealHingeCriteriaPassed'],maxima={key:max(r['error'] for r in rows if r['label']==key)
                for key in ('analytic length rate','analytic power')}))
    assert levels[1]['idealHingeCriteriaPassed'] and not levels[1]['failedChecks']
    assert not levels[2]['idealHingeCriteriaPassed'] and len(levels[2]['failedChecks'])==1
    spatial=c.read(PACKAGE/'refinement-spatial-checks.json');power=c.read(PACKAGE/'refinement-power-checks.json')
    assert len(spatial)==5488 and len(power)==1372 and all(r['passed'] for r in spatial+power)
    assert analysis['originalMovingKneeFailureStatus']=='FAILED' and analysis['originalBoundsChanged'] is False
    differences=[{k:v for k,v in row.items() if k!='samples'} for row in analysis['trajectoryDifferences']]
    worst=[]
    for row in analysis['trajectoryDifferences']:
        for key in ('positionDifferenceMeters','velocityDifferenceMetersPerSecond','maximumJointDifferenceRadians'):
            worst.append(dict(coarse=row['coarse'],fine=row['fine'],quantity=key,sample=max(row['samples'],key=lambda s:s[key])))
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,package=str(PACKAGE),revision=REVISION,
        preservation=proof,savedArithmeticReproducedExactly=True,reproducedFiles=reproduced,passedManagedControls=13,
        passedAnalyticControls=18,passedAssetControls=8,nativeCases=21,physicalSteps=1568,pointForces=13720,constraintMoments=5488,
        spatialPathRecords=5488,powerRecords=1372,forceAccountingPassed=True,priorFinestReplayExact=True,levels=levels,
        matchedResolution=analysis['matchedResolution'],trajectoryDifferences=differences,worstTrajectorySamples=worst,
        matchedIdealResidualDecreases=analysis['matchedIdealResidualDecreases'],positionRefinementDifferenceDecreases=analysis['positionRefinementDifferenceDecreases'],
        originalFailurePreserved=True,nativeKinematicConsistencyQualified=False,independentCoupledAccuracyQualified=False,
        physiologicalCalibrationQualified=False,neuronalAuthorityQualified=False,standingQualified=False,newModelsExecuted=False,newTestsExecuted=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analysis.json','window-status.json','schedule-controls.json','refinement-controls.json','spatial-controls.json'):
        shutil.copyfile(PACKAGE/name,out/name);assert c.digest(PACKAGE/name)==c.digest(out/name)
    print(json.dumps({k:v for k,v in result.items() if k!='levels'},indent=2),flush=True)
    for level in levels:print(json.dumps({**level,'failedChecks':level['failedChecks'] if level['level']!='n4' else len(level['failedChecks'])}),flush=True)
if __name__=='__main__':main()

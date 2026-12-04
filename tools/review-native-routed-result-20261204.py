"""Review completed native routed loads and replay saved arithmetic only."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/native-routed-path-20261204-77c932')
REVISION='256d7b43154b2129ba1b18fc58a9d2b64d02c92d'
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    output=ROOT/'artifacts'/(PACKAGE.name+'-review');assert not output.exists()
    c=module('routed_capture_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('routed_capture_git',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    review=c.verify(PACKAGE,[],REVISION,progress_every=1000)
    review['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    cfg=c.read(PACKAGE/'configuration.json');status=c.read(PACKAGE/'window-status.json')
    assert status['UnityBuildSucceeded'] and status['NativeRoutedLoadCriteriaPassed'] and status['NativeUnityExecuted'] and status['FrozenInputsPreserved']
    assert status['PassedAvatarBuildInputChecks']==8 and status['UnityEditorExitCode']==0
    assert not any(status[k] for k in ['LiveBrainAccessed','OldSavesLoaded','IndependentCoupledTrajectoryQualified','AnatomicalCalibrationQualified','NeuronalAuthorityQualified','AvatarStandingQualified'])
    player=c.read(PACKAGE/'player-files.json');assert len(player)==144
    for e in player:
        p=Path(e['Path']);p.relative_to(PACKAGE/'player');assert c.digest(p)==e['Sha256']
    assert c.read(PACKAGE/'player/build-result.json')['result']=='Succeeded'
    exits=c.read(PACKAGE/'native-exits.json');assert [e['Case'] for e in exits]==cfg['Cases'] and all(e['ExitCode']==0 and not e['TimedOut'] for e in exits)
    frozen=module('saved_routed_arithmetic',PACKAGE/'source/tools/native_routed_study.py')
    recomputed={}
    def retain(path,value):
        key=Path(path).name;assert key not in recomputed;recomputed[key]=value
    frozen.write=retain
    frozen.analyse(PACKAGE)
    assert set(recomputed)=={'analysis.json','load-checks.json'}
    for name,value in recomputed.items():assert value==c.read(PACKAGE/name),name
    analysis=recomputed['analysis.json'];checks=recomputed['load-checks.json']
    assert analysis['nativeLoadCriteriaPassed'] and len(checks)==26215 and analysis['failedChecks']==0
    assert analysis['pointForces']==490 and analysis['constraintMoments']==196 and analysis['physicalSteps']==56
    assert analysis['originalQuietRetained'] and all(analysis['exactControlPairs'].values())
    active=[];knees=[]
    for name in cfg['Cases']:
        folder=PACKAGE/'native'/name;report=c.read(folder/'routed-native-result.json');settings=json.loads(report['mechanicsJson'])['owned']['bodies']
        bounds={b['id']:(frozen.real(b['drives'][0]['lower']),frozen.real(b['drives'][0]['upper'])) for b in settings if b['id'] in ('left_shin','right_shin')}
        assert bounds=={'left_shin':(0.,140.),'right_shin':(0.,140.)}
        for i in range(7):
            row=c.read(folder/f'step-{i:02}.json')
            for p in row['paths']:
                q=frozen.real(p['qBits']);knees.append(q)
                if frozen.real(p['tensionBits']):active.append(dict(case=name,step=i,muscle=p['muscleId'],angleRadians=q,analyticGeneralizedLoadNewtonMeters=-.042*frozen.real(p['tensionBits'])))
    assert {name:sum(a['case']==name for a in active) for name in cfg['Cases']}==dict(quiet=0,left=4,right=4,both=8,**{'both-cut':0,'invalid-last':0,'both-replay':8})
    assert max(map(abs,knees))<1e-7 and all(abs(a['analyticGeneralizedLoadNewtonMeters']+1.68)<1e-14 for a in active)
    review.update(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,
        passedAssetInputControls=8,verifiedPlayerFiles=144,nativeCases=7,nativePhysicsSteps=56,
        pointForces=490,constraintMoments=196,savedArithmeticChecks=26215,savedArithmeticReproducedExactly=True,
        maximumAllowanceFraction=analysis['maximumAllowanceFraction'],maximumAbsoluteMeasuredKneeAngleRadians=max(map(abs,knees)),
        observedActiveExtensions=active,interpretation='Extensor loads were applied with knees already at their straight lower stops; meaningful free joint movement is not demonstrated.',
        modelsExecutedDuringReview=False,testsExecutedDuringReview=False,nativePlayerRerun=False,
        independentCoupledTrajectoryQualified=False,anatomicalCalibrationQualified=False,neuronalAuthorityQualified=False,avatarStandingQualified=False)
    output.mkdir();(output/'review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
    for name in ['window-status.json','analysis.json','avatar-input-controls.log']:shutil.copyfile(PACKAGE/name,output/name)
    shutil.copyfile(__file__,output/Path(__file__).name)
    print('All 26,215 saved checks reproduced exactly; native force delivery passes. Loaded knees were at their straight joint stops. No player/model/test rerun.',flush=True)
if __name__=='__main__':main()

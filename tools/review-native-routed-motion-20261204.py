"""Review the operator-reported moving-knee failure without replaying a model."""
from collections import Counter
from datetime import datetime,timezone
import importlib.util
import json
import math
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/native-routed-motion-20261204-c63ffb')
REVISION='cce4df37808a2905e269b320c5e62598092178ff'
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');assert not out.exists()
    c=module('motion_review_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('motion_review_git',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    review=c.verify(PACKAGE,[],REVISION,'FAILED',1,progress_every=1000)
    review['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    status=c.read(PACKAGE/'window-status.json');cfg=c.read(PACKAGE/'configuration.json')
    assert status['UnityBuildSucceeded'] and status['UnityEditorExitCode']==0 and status['PassedAvatarBuildInputChecks']==8 and status['FrozenInputsPreserved']
    assert cfg['MotionStudy'] and cfg['InitialPoses']==['original','bent-knees']
    assert not any(status[k] for k in ['LiveBrainAccessed','OldSavesLoaded','IndependentCoupledTrajectoryQualified','AnatomicalCalibrationQualified','NeuronalAuthorityQualified','AvatarStandingQualified'])
    exits=c.read(PACKAGE/'native-exits.json')
    assert [(e['Pose'],e['Case']) for e in exits]==[(p,n) for p in cfg['InitialPoses'] for n in cfg['Cases']]
    assert all(e['ExitCode']==0 and not e['TimedOut'] for e in exits)
    player=c.read(PACKAGE/'player-files.json');assert len(player)==144
    for e in player:
        p=Path(e['Path']);p.relative_to(PACKAGE/'player');assert c.digest(p)==e['Sha256']
    f=module('motion_review_frozen',PACKAGE/'source/tools/native_routed_study.py')
    retained={}
    def save(path,value):
        assert Path(path).name not in retained;retained[Path(path).name]=value
    f.write=save
    original=f.analyse(PACKAGE,'original')
    try:f.analyse(PACKAGE,'bent-knees')
    except RuntimeError as error:assert str(error)=='Native routed criteria failed; preserve all observations and original bounds.'
    else:raise AssertionError('Original failed analysis was not reproduced.')
    assert len(retained)==4
    for name,value in retained.items():assert value==c.read(PACKAGE/name),name
    bent=retained['analysis-bent-knees.json'];failed=[r for r in retained['load-checks-bent-knees.json'] if not r['passed']]
    assert original['nativeLoadCriteriaPassed'] and not bent['nativeLoadCriteriaPassed']
    counts=dict(Counter(r['label'] for r in failed));assert counts=={'analytic length rate':98,'analytic power':16}
    assert all(bent['exactControlPairs'].values()) and original['checks']==bent['checks']==26215
    assert not (PACKAGE/'analysis.json').exists(),'Original failure must remain incomplete at the combined stage.'
    original_replay=True;postures=[];responses=[];owned=None
    for pose in cfg['InitialPoses']:
        for name in cfg['Cases']:
            folder=PACKAGE/'native'/pose/name;report=c.read(folder/'routed-native-result.json');p=report['posture']
            settings=json.loads(report['mechanicsJson'])['owned']
            if owned is None:owned=settings
            assert owned==settings
            assert p['mode']==pose and p['rootPositionBefore']==p['rootPositionAfter'] and p['rootRotationBefore']==p['rootRotationAfter']
            assert len(p['before'])==len(p['after'])==15
            for before,after in zip(p['before'],p['after'],strict=True):
                assert before['id']==after['id'] and before['velocity']==after['velocity'] and before['force']==after['force']
                if pose=='bent-knees' and after['id'] in ('left_shin','right_shin'):assert f.vec(after['position'])==[f.f32(.35)]
                else:assert before==after
            states=[json.loads(c.read(folder/f'endpoint-{i:02}.json')['stateJson']) for i in range(9)]
            if pose=='original':
                baseline=PACKAGE/'qualified-original/native'/name
                for i,s in enumerate(states):original_replay &= f.clean_state(s)==f.clean_state(json.loads(c.read(baseline/f'endpoint-{i:02}.json')['stateJson']))
                for i in range(7):
                    current=c.read(folder/f'step-{i:02}.json');old=c.read(baseline/f'step-{i:02}.json')
                    original_replay &= current['paths']==old['paths']
                    for key in ('points','torques','requestedPowerBits','nativeBoundaryPowerBits'):
                        original_replay &= json.loads(current['loadJson'])[key]==json.loads(old['loadJson'])[key]
            else:
                angles=[f.real(b['jointPosition'][0]) for s in states[1:] for b in s['bodies'] if b['id'] in ('left_shin','right_shin')]
                initialized=all(abs(f.real(b['jointPosition'][0])-f.f32(.35))<.05 for b in states[1]['bodies'] if b['id'] in ('left_shin','right_shin'))
                postures.append(dict(case=name,minimumKneeRadians=min(angles),maximumKneeRadians=max(angles),
                    clearOfOriginalStops=min(angles)>.05 and max(angles)<math.radians(140)-.05,initialPoseEstablished=initialized))
                if name in ('left','right','both'):
                    quiet={b['id']:b for b in json.loads(c.read(PACKAGE/'native/bent-knees/quiet/endpoint-08.json')['stateJson'])['bodies']}
                    for side in (['left','right'] if name=='both' else [name]):
                        b=next(b for b in states[-1]['bodies'] if b['id']==side+'_shin');q=f.real(b['jointPosition'][0]);delta=q-f.real(quiet[b['id']]['jointPosition'][0])
                        power=max(abs(f.real(json.loads(c.read(folder/f'step-{i:02}.json')['loadJson'])['nativeBoundaryPowerBits'])) for i in range(0,7,2))
                        responses.append(dict(case=name,joint=b['id'],finalRadians=q,initialRadians=f.f32(.35),differenceFromOwnQuietRadians=delta,
                            absoluteExtensionFromInitial=q<f.f32(.35),relativeExtensionDetected=delta<-1e-6,maximumActivePowerWatts=power))
    assert original_replay and len(responses)==4 and len(postures)==7
    review.update(operatorReportedCompletion=True,reviewedUtc=datetime.now(timezone.utc).isoformat(),
        originalFailurePreserved=True,savedArithmeticReproducedExactly=True,originalSevenCasesReplayedExactly=original_replay,
        completedNativeCases=14,physicalSteps=112,pointForces=980,constraintMoments=392,checksPerPose=26215,
        failedCheckCounts=counts,failedChecks=failed,postureChecks=postures,movement=responses,
        unchangedMechanicalSettings=True,originalBoundsChanged=False,nativePlayerRerun=False,modelsExecuted=False,testsExecuted=False,
        movingLoadQualified=False,independentCoupledTrajectoryQualified=False,anatomicalCalibrationQualified=False,
        neuronalAuthorityQualified=False,avatarStandingQualified=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
    for name in ('window-status.json','analysis-original.json','analysis-bent-knees.json','analyse.log'):shutil.copyfile(PACKAGE/name,out/name)
    shutil.copyfile(__file__,out/Path(__file__).name)
    print(json.dumps(dict(originalReplay=original_replay,failedCounts=counts,postures=postures,movement=responses),indent=2),flush=True)
if __name__=='__main__':main()

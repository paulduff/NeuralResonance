"""Use only the reviewed floor start. The original control keeps its original inputs."""
import json
from pathlib import Path
import re
import shutil
import uuid

from native_active_feedback_analysis import n,fold,rows
from native_avatar_tendon_study import read,write,digest
import sole_start_study as sole

BODY='sole-start-20261214-4c1b0c'
BODY_HASH='F04F9DCC6017B553CFD065C2959B14263BB9395B32B25C456EF154DA38591ECF'
POP_HASH='8A6110A0CBEBD3D341C1556C51BD566E6E641CB2E96866AB2BD2FA1AE9102043'
SIDES=('tibant_l','tibant_r')
REPLACED={'quiet.jsonl','population.json'}
BODY_FILES=['native/drop/tendon-bridge/hello.json','native/floor/acknowledged.jsonl']
REVIEW_FILES=['review.json','window-status.json','attachment-summary.json']
SOLVE_FILES=['initial/floor/attachment.json','initial/floor/population.json','initial/floor/solve/result.json',
             'window-status.json','attachment-summary.json']


def proof(folder,spec,checked_subset):
    assert re.fullmatch(r'sole-population-\d{8}-[0-9a-f]{6}',spec['name'])
    assert re.fullmatch('[0-9A-F]{64}',spec['manifest'])
    checked_subset(folder,spec['manifest'],REVIEW_FILES)
    review=read(folder/'review.json')
    status=read(folder/'window-status.json')
    assert review['operatorReportedCompletion'] and review['passedCases']==321
    assert review['originalStatus']==status['Status']=='DIAGNOSTICS_COMPLETE'
    assert status['PassiveBalancePassed'] and status['CheckedRoots']==20 and status['ExitCode']==0
    assert status['ManagedRuntimePreserved'] and status['FrozenSourceAndBinariesPreserved']
    assert not status['NativeUnityExecuted'] and not status['StandingQualified']
    data=review['measurements']
    assert data['roots']==20 and data['sourceBodyManifest']==BODY_HASH and data['sourceMuscleManifest']==POP_HASH
    assert data['starts']['floor']['populationSha256']==data['starts']['floor-repeat']['populationSha256']
    info=review['preservation']
    assert status['Revision']==info['sourceRevision'] and Path(info['capture'])==Path('D:/DNNE-build-work')/spec['name']
    assert Path(info['backup'])==Path('D:/DNNE-desktop-runs/UnityWorld')/spec['name']
    return info['manifestSha256'],data['starts']['floor']


def measured(pkg,spec,checked_subset):
    manifest,values=proof(pkg/'balance-review',spec,checked_subset)
    checked_subset(pkg/'balance',manifest,SOLVE_FILES)
    checked_subset(pkg/'placement',BODY_HASH,BODY_FILES)
    for f in ('window-status.json','attachment-summary.json'):
        assert digest(pkg/'balance'/f)==digest(pkg/'balance-review'/f)
    base=pkg/'balance/initial/floor'
    assert digest(base/'population.json')==values['populationSha256']
    assert digest(base/'attachment.json')==values['receiptSha256']
    record=read(base/'attachment.json')
    population=read(base/'population.json')
    prior=read(pkg/'original/inputs/population.json')
    assert set(population)=={'version','parameterRows','parameterSha256','cases'}
    for key in ('version','parameterRows','parameterSha256'):assert population[key]==prior[key]
    assert len(population['parameterRows'])==147 and len(population['cases'])==2
    assert record['history']=='floor' and record['physicalStep']==1 and record['timeMs']==values['bodyTimeMs']
    recorded=pkg/'placement/native/floor/acknowledged.jsonl'
    with recorded.open('rb') as f:lines=[next(f),next(f)]
    before,after=map(json.loads,lines)
    assert before['sessionId']==after['sessionId']==record['sessionId']
    assert before['stateHash']==record['previousHash'] and after['stateHash']==record['stateHash']
    assert record['observationsHash']==after['observationsHash'] and record['timeMs']==n.real(after['physicalTimeMs'])
    assert all(n.sha(row['stateJson'])==row['stateHash'] for row in (before,after))
    assert len(after['paths'])==2
    legs=[]
    for i,side in enumerate(SIDES):
        value=values['legs'][side]
        path=after['paths'][i]
        assert path==record['paths'][side]['wire'] and path['muscleId']==side
        key=('left-mixed','right-mixed')[i]
        old,=[x for x in prior['cases'] if x['key']==key]
        assert population['cases'][i]==dict(key=key,geometry=old['geometry'],initialTimeMs=record['timeMs'],
            initialMusculotendonLengthMeters=value['lengthMeters'],initialFiberLengthMeters=value['initialFiberMeters'])
        leg=dict(muscleId=side,lengthMeters=n.real(path['lengthMeters']),
                 velocityMetersPerSecond=n.real(path['velocityMetersPerSecond']))
        assert all(leg[k]==value[k]==record['paths'][side][k] for k in ('lengthMeters','velocityMetersPerSecond'))
        legs.append(leg)
    reference=dict(version='native-sole-passive-attachment-v1',sourceSession=str(uuid.UUID(record['sessionId'])),
                   beforeSha256=before['stateHash'],afterSha256=after['stateHash'],populationSha256=values['populationSha256'],
                   physicalTimeMs=record['timeMs'],legs=legs)
    return reference,b''.join(lines)


def freeze(pkg,spec,study):
    review=study.ROOT/'artifacts'/(spec['name']+'-review')
    manifest,_=proof(review,spec,study.checked_subset)
    assert digest(study.WORK/spec['name']/'backup-manifest.json')==manifest
    assert digest(study.WORK/BODY/'backup-manifest.json')==BODY_HASH
    study.protect(review,pkg/'balance-review',REVIEW_FILES)
    study.protect(study.WORK/spec['name'],pkg/'balance',SOLVE_FILES)
    study.protect(study.WORK/BODY,pkg/'placement',BODY_FILES)
    reference,lines=measured(pkg,spec,study.checked_subset)
    with (pkg/'inputs/quiet.jsonl').open('xb') as stream:stream.write(lines)
    shutil.copyfile(pkg/'balance/initial/floor/population.json',pkg/'inputs/population.json')
    write(pkg/'inputs/floor-reference.json',reference)


def check(pkg,spec,checked_subset):
    reference,lines=measured(pkg,spec,checked_subset)
    assert read(pkg/'inputs/floor-reference.json')==reference
    assert (pkg/'inputs/quiet.jsonl').read_bytes()==lines
    assert digest(pkg/'inputs/population.json')==reference['populationSha256']


def audit_player(pkg,folder,initial,ack):
    reference=read(pkg/'inputs/floor-reference.json')
    report=read(folder/'floor-attachment.json')
    assert report['reference']==reference and report['physicalStep']==1 and report['measuredBeforeBinding']
    assert uuid.UUID(report['session']).hex==ack[0]['sessionId'] and report['session']!=reference['sourceSession']
    assert report['currentBody']==ack[0]['bodyFingerprint']==ack[1]['bodyFingerprint']
    assert report['fingerprint']==initial['attachment']['fingerprint']
    assert report['initializationEvidenceSha256']==initial['attachment']['initializationEvidenceSha256']
    assert report['initializationEvidenceSha256']==n.sha(initial['originalInitializationEvidence'])
    assert [a['stateHash'] for a in ack[:2]]==[reference['beforeSha256'],reference['afterSha256']]
    for saved,current in zip(rows(pkg/'inputs/quiet.jsonl'),ack[:2],strict=True):
        assert sole.point.observation(saved)==sole.point.observation(current)
    placement=sole.placement_report(read(pkg/'placement/native/drop/tendon-bridge/hello.json'),ack[0],folder/'tendon-bridge')
    assert placement['passed']
    solved=read(pkg/'balance/initial/floor/solve/result.json')
    assert solved['passed'] and len(solved['cases'])==4
    assert len(report['checks'])==len(ack[1]['paths'])==2
    muscles=fold(initial['muscles'])
    for i,side in enumerate(SIDES):
        path=ack[1]['paths'][i]
        assert path['muscleId']==side
        actual=report['checks'][i]
        row=solved['cases'][2*i+1]
        assert row['key']==side+'-source-dimensions' and row['passed']
        r=row['result']
        state=r['candidate']
        assert actual==dict(muscleId=side,lengthMeters=n.real(path['lengthMeters']),
            velocityMetersPerSecond=n.real(path['velocityMetersPerSecond']),fiberLengthMeters=state['fiberLengthMeters'],
            tendonNewtons=state['forces']['tendonAxialForceNewtons'],residualNewtons=r['forceImbalanceNewtons'],
            allowanceNewtons=r['forceAllowanceNewtons'])
        fresh=muscles[side]
        assert fresh['timems']==state['timeMs']==reference['physicalTimeMs']
        assert fresh['musculotendonlengthmeters']==actual['lengthMeters']
        assert fresh['fiberlengthmeters']==actual['fiberLengthMeters'] and fresh['fibervelocitymeterspersecond']==0
        assert fresh['forces']['tendonaxialforcenewtons']==actual['tendonNewtons']
        assert fresh['forces']['activefiberforcenewtons']==0 and len(fresh['units'])==147
        assert all(u['arrivals']==u['activation']==u['releasedrive']==0 for u in fresh['units'])
    return dict(placement=placement,checkedMuscles=2,originalVelocitiesRetained=True,initialForceMatched=True)

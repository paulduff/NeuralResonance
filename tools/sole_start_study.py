"""Paired Unity controls for initial body height. Preserve the real body and unforced contact history."""
import argparse
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import plantar_point_study as point

read,write,digest=point.read,point.write,point.digest
BASE='a010932cafc1338f8178a14fba353cc46dc29ba9'
SOLVER=Path('D:/DNNE-build-work/sole-start-20261214-b42aa5')
SOLVER_MANIFEST='C84D8AC5871C203681F572AC94F6947CA704536863E765DBD097F5E958F2AA46'
SOLVER_REVIEW='6CC2731A3C4BF7E0B648FE144C399DBBB9B8222B5FBBF1187F5F62A2E1C7388A'
REGISTRATION=Path('D:/DNNE-build-work/sole-start-20261214-40c4b7')
REGISTRATION_MANIFEST='F3A518BBE381AA01E8708104993FFF738A4DAC2FF96DCA75F9CB499E4BF874E2'
REGISTRATION_REVIEW='8299704DBC5401AB0B241C933A2FE081CEBA6836203AE82B110C14004805C342'
FILES=["UnityWorld/Assets/NRE/Runtime/ArticulatedTendonBridge.cs",
       "UnityWorld/Assets/NRE/Runtime/ArticulatedMusclePathOwner.cs"]
FAILURE=Path('D:/DNNE-build-work/sole-start-20261214-0292ae')
FAILED_MANIFEST='EF79AF5AC121E1353DA6641BB052F27E39532336D4637E98DAE60B6675040880'
FAILED_REVIEW='72B121FFCF51A80469A1F8D7526324180171DAE402C53D12A1799DF13B084828'
COUNTS=dict(point.COUNTS,SoleInitialPlacementTests=16)
CASES={'drop':50,'half-step':100,'floor':50,'floor-half':100,'floor-repeat':50}
ORIGINAL=Path('D:/DNNE-build-work/plantar-point-20261214-565cf6')
MANIFEST='C0E90DC43630D6A9F48DF7A439E6F5853432E3735473815A750B7A1237F185C9'
REVIEW='89A70FEB254460FFF1249C9231AC11577B32728418867B37F8884C18FA3347AF'
CRITERIA=dict(soleGapMeters=1e-6,translationToleranceMeters=5e-7,earlyMs=45,
              durationMs=250,nonFootContactAllowedInEarlyWindow=False)

def inventory():return point.inventory(COUNTS)

def copy_baseline(pkg):
    point.paired.head.protected_copy(SOLVER,pkg/'solver',['window-status.json','sole-start.json',
        *['native/'+name+'/tendon-bridge/hello.json' for name in CASES]])
    point.paired.head.protected_copy(ROOT/'artifacts'/(SOLVER.name+'-review'),pkg/'solver-review',['review.json'])
    point.paired.head.protected_copy(REGISTRATION,pkg/'registration',['window-status.json',
        *['native/floor/tendon-bridge/'+f+'.json' for f in ('failure','start-before','start-after',
          'placement-mechanics-before','placement-mechanics-after')]])
    point.paired.head.protected_copy(ROOT/'artifacts'/(REGISTRATION.name+'-review'),pkg/'registration-review',['review.json'])
    point.paired.head.protected_copy(FAILURE,pkg/'failure',['window-status.json',
        'native/floor/tendon-bridge/failure.json','native/floor/tendon-bridge/start-before.json',
        'native/floor/tendon-bridge/start-after.json'])
    point.paired.head.protected_copy(ROOT/'artifacts'/(FAILURE.name+'-review'),pkg/'failed-review',['review.json'])
    review=ROOT/'artifacts'/(ORIGINAL.name+'-review')
    assert digest(ORIGINAL/'backup-manifest.json')==MANIFEST and digest(review/'backup-manifest.json')==REVIEW
    point.paired.head.protected_copy(review,pkg/'point-review',['review.json','plantar-points.json'])
    files=['plantar-points.json','window-status.json']
    for name in ('drop','half-step'):
        files.extend([name+'-points.json','native/'+name+'/acknowledged.jsonl'])
        files.extend(f'native/{name}/tendon-bridge/plantar-{i:06d}.json' for i in range(CASES[name]+1))
    point.paired.head.protected_copy(ORIGINAL,pkg/'baseline',files)

def check_baseline(pkg,cfg):
    assert digest(pkg/'solver/backup-manifest.json')==SOLVER_MANIFEST
    assert digest(pkg/'solver-review/backup-manifest.json')==SOLVER_REVIEW
    assert read(pkg/'solver/window-status.json')['Status']=='FAILED'
    assert read(pkg/'solver/sole-start.json')['mechanicalChecksPassed'] is False
    evidence=read(pkg/'solver-review/review.json')
    assert evidence['originalStatus']=='FAILED' and evidence['preservation']['manifestSha256']==SOLVER_MANIFEST
    for name in CASES:
        old=geometry(read(pkg/'solver/native'/name/'tendon-bridge/hello.json'))
        expected=(6,1) if name.startswith('floor') else (24,12)
        assert len(old['links'])==15
        assert all((b['solverIterations'],b['solverVelocityIterations'])==expected for b in old['links'])
    assert digest(pkg/'registration/backup-manifest.json')==REGISTRATION_MANIFEST
    assert digest(pkg/'registration-review/backup-manifest.json')==REGISTRATION_REVIEW
    assert read(pkg/'registration/window-status.json')['Status']=='FAILED'
    prior=read(pkg/'registration-review/review.json')
    assert prior['preservation']['manifestSha256']==REGISTRATION_MANIFEST and prior['placementPassed'] is False
    assert len(prior['measurements']['sleepThresholdChanges'])==15 and prior['measurements']['placedSteps']==0
    stop=read(pkg/'registration/native/floor/tendon-bridge/failure.json')
    assert stop['observedPhysicsStep']==0 and stop['advanceAttempted'] is False
    assert digest(pkg/'failure/backup-manifest.json')==FAILED_MANIFEST
    assert digest(pkg/'failed-review/backup-manifest.json')==FAILED_REVIEW
    assert read(pkg/'failure/window-status.json')['Status']=='FAILED'
    bridge=pkg/'failure/native/floor/tendon-bridge'
    failure=read(bridge/'failure.json')
    assert failure['observedPhysicsStep']==0 and failure['advanceAttempted'] is False
    reviewed=read(pkg/'failed-review/review.json')
    assert reviewed['placementPassed'] is False and reviewed['preservation']['manifestSha256']==FAILED_MANIFEST
    for stage in ('before','after'):
        assert read(bridge/('start-'+stage+'.json'))==reviewed['measurements'][stage]
    assert cfg['BaseRevision']==BASE and sorted(cfg['ChangedFiles'])==sorted(FILES)
    assert cfg['ExpectedTestCases']==sum(COUNTS.values())==266 and cfg['ExpectedTestMethods']==inventory()
    assert cfg['PlacementCriteria']==CRITERIA and cfg['Cases']==CASES and cfg['ExpectedEndpoints']==355
    assert digest(pkg/'baseline/backup-manifest.json')==MANIFEST
    assert digest(pkg/'point-review/backup-manifest.json')==REVIEW
    assert read(pkg/'point-review/review.json')['pointAccountingVerified']
    assert read(pkg/'baseline/plantar-points.json')==read(pkg/'point-review/plantar-points.json')
    assert read(pkg/'baseline/window-status.json')['PointAccountingPassed']

def geometry(ack):
    g=json.loads(ack['geometryJson'])
    scene=json.loads(g['sceneMechanicsJson'])
    # Unity instance IDs belong to one player process. The bridge enforces
    # the complete fingerprint including IDs for every endpoint in that player.
    for kind in ('shapes','bodies'):
        instances=[q.pop('instance') for q in scene[kind]]
        assert len(instances)==len(set(instances))
    g['sceneMechanicsJson']=scene
    return g

def start_positions(ack):
    links=json.loads(ack['stateJson'])['links']
    assert len(links)==15 and ack['physicsStep']==0
    for b in links:
        for name in ('velocity','angularVelocity','jointVelocity','jointPosition','jointForce'):
            assert all(point.h.real(x)==0 for x in b[name+'Bits']), (b['id'],name)
        assert [point.h.real(x) for x in b['rotationBits']]==[0,0,0,1]
    return {b['id']:tuple(map(point.h.real,b['positionBits'])) for b in links}

def gaps(g,positions):
    shapes=g['sceneMechanicsJson']['shapes']
    floor,=[s for s in shapes if s['name'].startswith('/Physical floor[')]
    def top_or_bottom(s,sign):
        t,=s['transforms']
        assert s['kind']=='BoxCollider' and s['enabled'] and not s['trigger'] and s['active']
        assert list(map(point.h.real,t['rotation']))==[0,0,0,1]
        centre=point.h.real(s['dimensions'][1])
        half=point.h.real(s['dimensions'][4])/2
        return point.h.real(t['position'][1])+(centre+sign*half)*point.h.real(t['scale'][1])
    top=top_or_bottom(floor,1)
    heights={}
    for side in ('left','right'):
        box,=[s for s in shapes if s['body']==side+'_foot']
        heights[side]=positions[side+'_foot'][1]+top_or_bottom(box,-1)-top
    return top,heights

def verify_start(pkg,name,acks):
    control='half-step' if name=='floor-half' else 'drop'
    prior=point.paired.read_rows(pkg/'baseline/native'/control/'acknowledged.jsonl')[0]
    report=placement_report(prior,acks[0],pkg/'native'/name/'tendon-bridge')
    write(pkg/(name+'-placement.json'),report)
    return report['passed']

def placement_report(prior,ack,folder):
    g=geometry(ack)
    same_geometry=g==geometry(prior)
    assert ack['sessionId']!=prior['sessionId']
    before=start_positions(prior);after=start_positions(ack)
    assert before.keys()==after.keys()
    top,original=gaps(geometry(prior),before)
    floor,current=gaps(g,after)
    dy=CRITERIA['soleGapMeters']-min(original.values())
    tolerance=CRITERIA['translationToleranceMeters']
    residual={k:math.dist((x,y+dy,z),after[k]) for k,(x,y,z) in before.items()}
    assert digest(folder/'placement-mechanics-before.json')==digest(folder/'placement-mechanics-after.json')
    assert digest(folder/'placement-links-before.json')==digest(folder/'placement-links-after.json')
    saved=read(folder/'placement-links-before.json')['links']
    assert len(saved)==len(g['links'])==15
    for a,b in zip(saved,g['links'],strict=True):
        assert a['id']==b['id']
        assert (a['solverIterations'],a['solverVelocityIterations'])==(b['solverIterations'],b['solverVelocityIterations'])==(24,12)
    start,end=(read(folder/('start-'+stage+'.json')) for stage in ('before','after'))
    raw_match=all(abs(q['floor']-f)<=tolerance and abs(q['pelvis']-p['pelvis'][1])<=tolerance
                  and all(abs(q[k]-f-h[k])<=tolerance for k in h)
                  for f,q,h,p in [(top,start,original,before),(floor,end,current,after)])
    ok=(top==floor and same_geometry and dy<0 and raw_match and max(residual.values())<=tolerance and
        abs(min(current.values())-CRITERIA['soleGapMeters'])<=tolerance and
        abs(end['lowestOther']-start['lowestOther']-dy)<=tolerance and end['lowestOther']>min(end['left'],end['right']))
    return dict(originalGapsMeters=original,newGapsMeters=current,expectedShiftMeters=dy,
          sameGeometry=same_geometry,originalAndNewBoundsMatch=raw_match,positionErrorMeters=residual,passed=ok)

def summary(pkg,name):
    folder=pkg/'native'/name
    acks=point.paired.read_rows(folder/'acknowledged.jsonl')
    rows,_=point.foot.observe(acks,point.paired.head.rows(folder/'heads.jsonl'),read(folder/'clock.json')['physicsStepMs'])
    points=read(pkg/(name+'-points.json'))
    dt=read(folder/'clock.json')['physicsStepMs']
    early=round(CRITERIA['earlyMs']/dt)
    assert early in (9,18) and abs(dt*early-45)<1e-4 and abs(dt*(len(rows)-1)-250)<1e-4
    samples=[]
    for step,r in enumerate(rows):
        left,right=points[step*2:step*2+2]
        body=point.observation(acks[step])[0]['articulation']['musculoskeletal']
        samples.append(dict(step=step,ms=r['ms'],leftNs=left['supportNs'],rightNs=right['supportNs'],
            meanNormalN=(left['supportNs']+right['supportNs'])*1000/dt,otherNewtons=r['otherContactNewtons'],
            centreHeadMps2=math.hypot(*r['head']['centre']['rightDownForwardMps2']) if step else None,
            pelvisYMeters=next(link['position']['y'] for link in json.loads(acks[step]['stateJson'])['links'] if link['id']=='pelvis'),
            reportedPhase=body['balance']['phase']))
    write(pkg/(name+'-support.json'),samples)
    first=samples[1:early+1]
    initial=samples[0]
    assert initial['leftNs']==initial['rightNs']==initial['otherNewtons']==0
    early_both=sum(min(q['leftNs'],q['rightNs'])>0 for q in first)
    other=max(q['otherNewtons'] for q in first)
    return dict(firstPositiveMs={s:next((q['ms'] for q in samples if q[s+'Ns']>0),None) for s in ('left','right')},
        earlyBilateralSamples=early_both,earlySamples=early,earlyOtherContactMaxN=other,
        earlyBilateralFootOnly=early_both>0 and other==0,earlyImpulseNs=sum(q['leftNs']+q['rightNs'] for q in first),
        peakNormalN=max(q['meanNormalN'] for q in samples),peakHeadMps2=max(q['centreHeadMps2'] for q in samples[1:]),
        pelvisDescentMeters=initial['pelvisYMeters']-samples[-1]['pelvisYMeters'])

def analyse(pkg):
    assert read(pkg/'native/result.json')==dict(completed=True,reconstructedOriginalEndpoints=20,newPhysicalSteps=350,
        newEndpoints=355,activeTensions=False,standingQualified=False)
    results={};raw={};sessions=set()
    for name,steps in CASES.items():
        placed=name.startswith('floor')
        folder=pkg/'native'/name
        session=read(folder/'input.json')['sessionId']
        assert session not in sessions
        sessions.add(session)
        info,raw[name]=point.capture(pkg,name,steps,placement=sys.modules[__name__] if placed else None)
        if not placed:
            assert not list((folder/'tendon-bridge').glob('start-*.json'))
            same_points=all(feet==read(pkg/'baseline/native'/name/'tendon-bridge'/f'plantar-{step:06d}.json')['feet']
                            for step,feet in enumerate(raw[name]))
            info['priorRawPointsReproduced']=same_points
            info['passed'] &= same_points and read(pkg/(name+'-points.json'))==read(pkg/'baseline'/(name+'-points.json'))
        info['support']=summary(pkg,name)
        results[name]=info
        print('EARLY SUPPORT',name,json.dumps(info['support']),flush=True)
    def endpoints(name):
        return [(ack['stateJson'],point.observation(ack)) for ack in point.paired.read_rows(pkg/'native'/name/'acknowledged.jsonl')]
    repeat=raw['floor']==raw['floor-repeat'] and endpoints('floor')==endpoints('floor-repeat')
    passed=repeat and all(c['passed'] for c in results.values())
    bilateral=all(results[k]['support']['earlyBilateralFootOnly'] for k in results if k.startswith('floor'))
    write(pkg/'sole-start.json',dict(cases=results,rawAndMotionRepeat=repeat,mechanicalChecksPassed=passed,
        earlyBilateralObserved=bilateral,earlyBilateralInputSupported=passed and bilateral,liveDNNE=False,
        physiologicalFiringQualified=False,standingQualified=False))
    if not passed:raise RuntimeError('Initial placement or mechanical controls failed. Keep every trace and original criterion.')
    print('Mechanical checks passed. Bilateral load within 45 ms at both settings:',bilateral,flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':point.prepare(sys.modules[__name__])
    elif a.stage=='preflight':point.preflight(a.package.resolve(),sys.modules[__name__])
    else:dict(runtime=point.v.epoch.runtime,analyse=analyse,**{'check-tests':point.paired.check_tests})[a.stage](a.package.resolve())

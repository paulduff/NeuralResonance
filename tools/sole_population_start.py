"""Fresh passive population attachment to observed body endpoints. No Unity or live DNNE."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from decimal import localcontext
import json
import math
from pathlib import Path
import shutil
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import muscle_initial_balance_reference as reference
from muscle_population_initial import validate_results
import native_plantar_study as study

read,write,digest=study.read,study.write,study.digest
sole,point,n=study.sole,study.point,study.analysis.n
HISTORIES=('drop','half-step','floor','floor-half','floor-repeat')
SIDES=('tibant_l','tibant_r')
SOURCE='sole-start-20261214-4c1b0c'
POPULATION='muscle-population-initial-20261123-370cb9-review'
BODY_HASH='F04F9DCC6017B553CFD065C2959B14263BB9395B32B25C456EF154DA38591ECF'
REVIEW_HASH='E00D0C7B06C26DB49A50BF51C425A6FC220420B09CE888D3E5E1C422C810A8F7'
MUSCLE_HASH='8A6110A0CBEBD3D341C1556C51BD566E6E641CB2E96866AB2BD2FA1AE9102043'
WIRE=('configuration.json','hello.json','request-000001.json','reply-000001.json',
      'plantar-000000.json','plantar-000001.json')
FILES=['input.json','clock.json','acknowledged.jsonl']+['tendon-bridge/'+f for f in WIRE]
SOURCES={
    'body':(study.WORK/SOURCE,BODY_HASH,['window-status.json','sole-start.json']+
            [f'native/{name}/{f}' for name in HISTORIES for f in FILES]),
    'review':(ROOT/'artifacts'/(SOURCE+'-review'),REVIEW_HASH,['review.json','sole-start.json','window-status.json']),
    'population':(ROOT/'artifacts'/POPULATION,MUSCLE_HASH,['review.json','population-input.json',
                                                         'population-result.json','population-analysis.json'])}
COUNTS=dict(sole.COUNTS,MuscleInitialBalanceTests=20,NamedMuscleBridgeTests=28,NativeFeedbackSetupTests=7)
FILTER='|'.join('FullyQualifiedName~'+name for name in COUNTS)


def inventory():
    tests=point.inventory(COUNTS)
    assert len(tests)==229 and sum(tests.values())==321
    return tests


def prepare():
    assert not point.h.git('status','--porcelain')
    revision=point.h.git('rev-parse','HEAD')
    assert revision==point.h.git('rev-parse','origin/main')
    assert not point.h.git('diff','--name-only',study.BASE,revision,'--',*point.v.SCOPES)
    name='sole-population-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=study.WORK/name
    backup=study.PROTECTED/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    point.paired.archive_source(pkg,revision)
    for target,(source,manifest,files) in SOURCES.items():
        assert digest(source/'backup-manifest.json')==manifest
        study.protect(source,pkg/target,files)
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=study.BASE,BackupDestination=str(backup),
          SolePopulationStudy=True,NoLiveMonitoring=True,ExpectedTestMethods=inventory(),ExpectedTestCases=321,
          Cases=HISTORIES,ExpectedRoots=20,TestFilter=FILTER,PythonExecutable=sys.executable,
          PythonExecutableSha256=digest(sys.executable),PythonRuntime=study.storage.dependencies(),
          DecimalRuntime=reference.runtime(),DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
          PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p))
                        for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg)
    print(pkg,flush=True)


def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert pkg.parent==study.WORK and Path(cfg['BackupDestination'])==study.PROTECTED/pkg.name
    assert cfg['SolePopulationStudy'] and cfg['NoLiveMonitoring'] and cfg['BaseRevision']==study.BASE
    assert cfg['TestFilter']==FILTER and cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedTestCases']==321
    assert tuple(cfg['Cases'])==HISTORIES==tuple(sole.CASES) and cfg['ExpectedRoots']==20
    for entry in cfg['PackageFiles']:assert digest(pkg/entry['Path'])==entry['Sha256'],entry['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==study.storage.dependencies() and cfg['DecimalRuntime']==reference.runtime()
    for name,(_,manifest,files) in SOURCES.items():study.checked_subset(pkg/name,manifest,files)
    proof=read(pkg/'review/review.json')
    assert proof['operatorReportedCompletion'] and proof['preservation']['manifestSha256']==BODY_HASH
    assert proof['passedCases']==266 and proof['originalStatus']=='DIAGNOSTICS_COMPLETE'
    for f in ('window-status.json','sole-start.json'):assert digest(pkg/'review'/f)==digest(pkg/'body'/f)
    saved=read(pkg/'review/sole-start.json')
    assert saved['rawAndMotionRepeat'] and saved['mechanicalChecksPassed'] and saved['earlyBilateralInputSupported']
    pop=read(pkg/'population/review.json')
    assert pop['operatorReportedCompletion'] and pop['unitsPerMuscle']==147 and pop['initialBalancePassed']
    assert pop['passedManagedTests']==379 and pop['populationEquilibria']==4
    print('Frozen body receipts, source muscle rows, original limits and runtime preserved. No tests or model executed by preflight.',flush=True)


def recording(pkg,name):
    folder=pkg/'body/native'/name
    wire=folder/'tendon-bridge'
    text=(folder/'input.json').read_bytes().decode('utf-8')
    with (folder/'acknowledged.jsonl').open(encoding='utf-8-sig') as stream:
        # No history after the first physical step may influence initialization.
        endpoints=[json.loads(next(stream)),json.loads(next(stream))]
    return dict(text=text,clock=read(folder/'clock.json'),ack=endpoints,
                wire={key:read(wire/key) for key in WIRE})


def receipt(name,data):
    config=json.loads(data['text'])
    clock=data['clock']
    wire=data['wire']
    before,after=data['ack']
    request=wire['request-000001.json']
    assert before==wire['hello.json'] and after==wire['reply-000001.json']
    assert config==wire['configuration.json'] and config['protocol']=='named-avatar-tendon-wire-v1'
    assert config['mechanicsMode']=='no-joint-friction' and config['passivePreludeSteps']==1
    dt=n.real(config['stepSeconds'])*1000
    assert dt==clock['physicsStepMs']==(2.4999999441206455 if sole.CASES[name]==100 else 4.999999888241291)
    assert clock['initialPhysicsStep']==clock['physicalEpochMs']==0 and clock['neuralEpochMs']==1000
    assert clock['sourceId']=='avatar_unity_body' and clock['bodyId']=='native-foot-load'
    session=uuid.UUID(clock['sessionId']).hex
    assert session==config['sessionId']
    geometry=before['geometryJson']
    declarations=json.loads(json.loads(geometry)['declarationsJson'])['paths']
    assert declarations==[dict(id=d['muscleId'],provenance=d['provenance'],anchors=[
        dict(id=a['id'],bodyId=a['bodyId'],xBits=a['x']['bits'],yBits=a['y']['bits'],zBits=a['z']['bits'])
        for a in d['anchors']]) for d in config['declarations']]
    assert tuple(d['id'] for d in declarations)==SIDES
    body=n.sha(geometry)
    fingerprints=[(d['id'],study.analysis.identity.path_digest(d,body)) for d in declarations]
    for item in (before,request,after):
        assert item['protocol']==config['protocol'] and item['sessionId']==session
        assert item['configurationHash']==n.sha(data['text']) and item['bodyFingerprint']==body
        assert item['plantFingerprint']==''
    assert request['operation']=='prelude' and request['sequence']==1 and request['expectedStep']==0
    assert request['stateHash']==before['stateHash'] and request['effortId']=='' and request['tensions']==[]
    assert n.real(request['startTimeMs'])==0 and n.real(request['endTimeMs'])==dt
    for i,ack in enumerate((before,after)):
        assert ack['operation']==('hello','prelude')[i] and ack['sequence']==ack['physicsStep']==i
        assert n.real(ack['physicsStepMs'])==dt and n.real(ack['physicalTimeMs'])==i*dt
        assert ack['geometryJson']==geometry and ack['unity']=='6000.3.19f1'
        assert ack['paused'] and ack['isolated'] and not ack['connected']
        assert ack['applicationsJson']==ack['lastAppliedEffortId']==''
        assert ack['stateHash']==n.sha(ack['stateJson']) and ack['observationsHash']==n.sha(ack['observationsJson'])
        assert [(p['muscleId'],p['pathFingerprint']) for p in ack['paths']]==fingerprints
        plantar=wire[f'plantar-{i:06d}.json']
        assert all(plantar[k]==ack[k] for k in ('sessionId','sequence','physicsStep','stateHash','observationsHash'))
    _,gaps=sole.gaps(sole.geometry(before),sole.start_positions(before))
    tolerance=sole.CRITERIA['translationToleranceMeters']
    target=sole.CRITERIA['soleGapMeters']
    if name.startswith('floor'):assert abs(min(gaps.values())-target)<=tolerance
    else:assert min(gaps.values())>target+tolerance
    paths={}
    for p in after['paths']:
        length,velocity=n.real(p['lengthMeters']),n.real(p['velocityMetersPerSecond'])
        assert math.isfinite(length) and length>0 and math.isfinite(velocity)
        paths[p['muscleId']]=dict(lengthMeters=length,velocityMetersPerSecond=velocity,
                                  pathFingerprint=p['pathFingerprint'],wire=p)
    return dict(history=name,sessionId=session,bodyFingerprint=body,initialGapsMeters=gaps,
                timeMs=dt,physicalStep=1,clock=clock,paths=paths,previousHash=before['stateHash'],
                stateHash=after['stateHash'],observationsHash=after['observationsHash'])


def initial_input(original,record):
    # Only the measured path lengths and the body timestamp are replaced.
    # The old geometryDeclarations include a session that must not be reused.
    result={k:original[k] for k in ('version','parameterSha256','parameterRows')}
    cases=original['cases']
    assert [(c['muscleId'],c['shape']) for c in cases]==[
        (muscle,shape) for muscle in SIDES for shape in ('reference','source-dimensions')]
    result['cases']=[dict(c,measuredPathLengthMeters=record['paths'][c['muscleId']]['lengthMeters'],
                          physicalTimeMs=record['timeMs']) for c in cases]
    return result


def checked_input(folder,source,record):
    assert read(folder/'attachment.json')==record
    expected=initial_input(source,record)
    assert read(folder/'population-input.json')==expected
    assert digest(folder/'population-input.json')==digest(folder/'solve/input.json')
    return expected


def negative_controls(data):
    def swap(raw):
        for x in (raw['ack'][1],raw['wire']['reply-000001.json']):x['paths'].reverse()
    def reset(raw):
        for x in (raw['ack'][1],raw['wire']['reply-000001.json']):x['physicalTimeMs']={'bits':'0000000000000000'}
    def stale(raw):
        raw['wire']['request-000001.json']=data['drop']['wire']['request-000001.json']
    def thrust(raw):
        raw['wire']['request-000001.json']['tensions']=[{'muscleId':SIDES[0],'axialNewtons':{'bits':'3FF0000000000000'}}]
    def lost(raw):
        raw['wire']['plantar-000001.json']['observationsHash']=raw['ack'][0]['observationsHash']
    rejected=[]
    for change in (swap,reset,stale,thrust,lost):
        sample=deepcopy(data['floor'])
        change(sample)
        try:receipt('floor',sample)
        except AssertionError:rejected.append(change.__name__)
        else:raise ValueError('Invalid recorded input accepted: '+change.__name__)
    return rejected


def derive(pkg):
    data={name:recording(pkg,name) for name in HISTORIES}
    receipts={name:receipt(name,raw) for name,raw in data.items()}
    assert len({r['sessionId'] for r in receipts.values()})==len(receipts)
    for name,other in [('floor','drop'),('floor-half','half-step'),('floor-repeat','floor')]:
        assert sole.geometry(data[name]['ack'][0])==sole.geometry(data[other]['ack'][0])
    for step in (0,1):
        a,b=(data[k]['ack'][step] for k in ('floor','floor-repeat'))
        # Preserve and hash each raw observation. As in the original repeat,
        # exclude wall timestamps only for comparison across player sessions.
        assert a['stateJson']==b['stateJson'] and point.observation(a)==point.observation(b)
        assert [(v['lengthMeters'],v['velocityMetersPerSecond']) for v in a['paths']]==[
            (v['lengthMeters'],v['velocityMetersPerSecond']) for v in b['paths']]
    rejected=negative_controls(data)
    source=read(pkg/'population/population-input.json')
    for name,record in receipts.items():
        folder=pkg/'initial'/name
        folder.mkdir(parents=True)
        write(folder/'attachment.json',record)
        write(folder/'population-input.json',initial_input(source,record))
    write(pkg/'input-controls.json',dict(verifiedReceipts=len(receipts),rejected=rejected))
    print('Five independent passive starts and five corrupted-input controls checked.',flush=True)


def verify_state(row,declared,previous):
    r=row['result']
    muscle=declared['muscleId']
    assert r['muscleId']==row['muscleId']==muscle and row['shape']==declared['shape']
    state=r['candidate']
    definition=r['definition']
    assert state['musculotendonLengthMeters']==declared['measuredPathLengthMeters']==r['measuredPathLengthMeters']
    assert state['timeMs']==declared['physicalTimeMs'] and not state['faulted'] and state['boundary']=='Free'
    assert state['yield']==1 and state['forces']['activeFiberForceNewtons']==0
    assert state['integratedNetImpulseNewtonSeconds']==state['integratedNetFiberWorkJoules']==0
    assert definition['muscleId']==muscle and definition['geometry']==declared['geometry']
    assert definition['initialFiberLengthMeters']==state['fiberLengthMeters']
    assert definition['initialFiberVelocityMetersPerSecond']==state['fiberVelocityMetersPerSecond']==0
    assert r['forceAllowanceNewtons']==1e-9+1e-12*declared['geometry']['referenceForceNewtons']
    assert abs(r['forceImbalanceNewtons'])<=r['forceAllowanceNewtons']
    assert previous['key']==declared['key'] and definition['units']==previous['result']['definition']['units']
    for index,(unit,entry) in enumerate(zip(state['units'],definition['units'],strict=True),1):
        contact=entry['contact']
        assert contact['sourceNeuronId']==f'alpha-{index:03d}'
        assert unit['motorUnitId']==contact['motorUnitId']==f'{muscle}/unit-{index:03d}'
        assert all(unit[k]==0 for k in ('freeCalcium','boundCalcium','activation','releaseDrive',
                                       'releasedCalcium','recoveredCalcium','netBoundCalcium','arrivals'))
        assert uuid.UUID(unit['lastMessageId']).int==0


def sensitivity(row,previous):
    # Counterfactual only. Never substitute this value in the fresh solve.
    old=previous['result']['candidate']
    probe=dict(row,result=dict(row['result'],candidate=dict(fiberLengthMeters=old['fiberLengthMeters'])))
    _,residual=reference.reference(probe,110)
    with localcontext() as ctx:
        ctx.prec=110
        ratio=abs(residual)/reference.number(row['result']['forceAllowanceNewtons'])
    return dict(priorFiberLengthMeters=old['fiberLengthMeters'],priorTimeMs=old['timeMs'],
                priorPathLengthMeters=old['musculotendonLengthMeters'],residualNewtons=str(residual),
                ratioToForceAllowance=str(ratio),outsideForceAllowance=ratio>1)


def feedback_declaration(source,result,record):
    # Minimal FromPreservedInput shape. No prescribed spikes, clocks from a
    # previous session, or authorization to bypass a new endpoint check.
    items=[]
    for index,side in enumerate(('left','right')):
        row=result['cases'][2*index+1]
        assert row['shape']=='source-dimensions' and row['muscleId']==SIDES[index]
        state=row['result']['candidate']
        items.append(dict(key=side+'-mixed',geometry=row['geometry'],initialTimeMs=record['timeMs'],
                     initialMusculotendonLengthMeters=record['paths'][row['muscleId']]['lengthMeters'],
                     initialFiberLengthMeters=state['fiberLengthMeters']))
    return dict(version='named-ta-full-slow-population-dynamics-v1',parameterSha256=source['parameterSha256'],
                parameterRows=source['parameterRows'],cases=items)


def analyse(pkg):
    original=read(pkg/'population/population-input.json')
    prior=read(pkg/'population/population-result.json')
    assert validate_results(original,prior)==read(pkg/'population/population-analysis.json')
    results={}
    declarations={}
    controls=read(pkg/'input-controls.json')
    assert controls==dict(verifiedReceipts=5,rejected=['swap','reset','stale','thrust','lost'])
    for name in HISTORIES:
        folder=pkg/'initial'/name
        record=receipt(name,recording(pkg,name))
        source=checked_input(folder,original,record)
        result=read(folder/'solve/result.json')
        report=validate_results(source,result)
        for case,row,previous,metric in zip(source['cases'],result['cases'],prior['cases'],report['cases'],strict=True):
            assert read(folder/'solve'/(case['key']+'.json'))==row
            verify_state(row,case,previous)
            metric['oldFiberAtMeasuredLength']=sensitivity(row,previous)
        results[name]=report
        declarations[name]=feedback_declaration(source,result,record)
        print(name,'fresh roots passed',report['passed'],'prior fibre outside force allowance',
              sum(m['oldFiberAtMeasuredLength']['outsideForceAllowance'] for m in report['cases']),'/ 4',flush=True)
    assert declarations['floor']==declarations['floor-repeat']
    assert digest(pkg/'initial/floor/solve/result.json')==digest(pkg/'initial/floor-repeat/solve/result.json')
    # Evaluate the old fibre lengths independently against measured floor
    # paths. Keep the fresh results intact regardless of sensitivity.
    stale=deepcopy(read(pkg/'initial/floor/solve/result.json'))
    for bad,old in zip(stale['cases'],prior['cases'],strict=True):
        bad['result']['candidate']['fiberLengthMeters']=old['result']['candidate']['fiberLengthMeters']
        bad['result']['definition']['initialFiberLengthMeters']=old['result']['candidate']['fiberLengthMeters']
    floor=read(pkg/'initial/floor/population-input.json')
    rejected=not validate_results(floor,stale)['passed']
    passed=all(x['passed'] for x in results.values()) and rejected
    write(pkg/'attachment-summary.json',dict(passed=passed,controls=controls,staleFloorRejected=rejected,
        histories=results,repeatExact=True,measuredPathVelocityRetained=True,initialFiberSpeedAssumedZero=True,
        activeMotionSimulated=False,physiologicalRestQualified=False,standingQualified=False))
    if not passed:raise RuntimeError('Attachment criteria failed. Retain the recordings and original limits.')
    for name,declaration in declarations.items():
        write(pkg/'initial'/name/'population.json',declaration)
    print('20 fresh passive balances checked at 80 and 110 digits. No movement or standing test.',flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    stages={'preflight':preflight,'runtime':point.v.epoch.runtime,'check-tests':point.paired.check_tests,
            'derive':derive,'analyse':analyse}
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['prepare',*stages])
    parser.add_argument('package',type=Path,nargs='?')
    args=parser.parse_args()
    if args.stage=='prepare':
        if args.package:parser.error('Preparation allocates a fresh directory.')
        prepare()
    elif args.package:stages[args.stage](args.package.resolve())
    else:parser.error('Supply the frozen package.')

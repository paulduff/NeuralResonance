"""Frozen unforced foot contact and simultaneous head motion. No live brain."""
import argparse
from datetime import datetime,timezone
import json
import math
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import uuid
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import vestibular_convergence_study as v
import native_articulated_head_study as head
h=v.h
read,write,digest=v.read,v.write,v.digest
BASE='a0bf2de183e5204f6e99caaf541f0715dbc2d0d4'
OLD=Path('D:/DNNE-build-work/native-active-feedback-20261204-260ae9')
MANIFEST='B3F4BF1EB30809C3E56343CB1645CD5EF204AEF1661ECCA4F1084F6A2AD4F4BE'
CASES={'drop':50,'half-step':100,'repeat':50}
FILES=['tools/NativeMotorBridgeProbe/'+x+'.cs' for x in ('FootLoadStudy','Program','NativeArticulatedHeadInput')]+[
    'tests/NeuralResonanceEngine.DNNE.Tests/HeadReceiptReplayTests.cs']
COUNTS=dict(v.profile(True,True)[0],NativeArticulatedHeadInputTests=16,HeadReceiptReplayTests=8)

def inventory():
    prior=h.COUNTS
    try:
        h.COUNTS=COUNTS
        return h.inventory()
    finally:h.COUNTS=prior

def prepare():
    assert not h.git('status','--porcelain'),'Commit the candidate first.'
    revision=h.git('rev-parse','HEAD')
    assert revision==h.git('rev-parse','origin/main')
    changed=h.git('diff','--name-only',BASE,revision,'--',*v.SCOPES).splitlines()
    assert sorted(changed)==sorted(FILES),changed
    assert digest(OLD/'backup-manifest.json')==MANIFEST
    assert read(OLD/'window-status.json')['Status']=='FAILED'
    prior=read(OLD/'configuration.json')
    player=[e['Path'] for e in prior['PackageFiles'] if e['Path'].startswith('qualified-player/player/')]
    assert len(player)==144 and prior['PlayerRelativePath'] in player
    original=['native/'+case+'/'+file for case in ('sensory-8192','sensory-16384')
              for file in ('initial.json','input.json','acknowledged.jsonl','heads.jsonl')]
    name='foot-load-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    package=OLD.parent/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not package.exists() and not backup.exists()
    package.mkdir()
    subprocess.run(['git','archive','--format=zip','--output='+str(package/'source.zip'),revision],cwd=ROOT,check=True)
    with ZipFile(package/'source.zip') as archive:
        for entry in archive.infolist():
            path=PurePosixPath(entry.filename)
            assert not path.is_absolute() and '..' not in path.parts and ':' not in entry.filename and '\\' not in entry.filename
            assert ((entry.external_attr>>16)&0o170000)!=0o120000
            if not entry.is_dir():
                target=package/'source'/path
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream:stream.write(archive.read(entry))
    head.protected_copy(OLD,package/'preserved',player+original+['configuration.json','window-status.json'])
    for path in ['UnityWorld/Assets/NRE/Runtime/ArticulatedTendonWire.cs','UnityWorld/Assets/NRE/Runtime/MuscleHingeWire.cs',
                 'tools/NativeMotorBridgeProbe/NativeArticulatedBody.cs']:
        assert digest(package/'source'/path)==digest(OLD/'source'/path),path
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    (package/'bridge-change.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,
        BackupDestination=str(backup),NoLiveMonitoring=True,FootLoadStudy=True,VestibularFeedbackStudy=True,ActiveVestibularStudy=True,
        ExpectedTestCases=317,ExpectedTestMethods=inventory(),NewControls=8,ExistingControls=309,
        TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),Cases=CASES,ZeroTension=True,
        HeadAbsolute=1e-8,HeadRelative=1e-10,ExpectedPhysicalSteps=200,OriginalCaptureManifest=MANIFEST,
        PlayerRelativePath='preserved/'+prior['PlayerRelativePath'],OriginalPlayerFiles=144,
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()]))
    preflight(package)
    print(package,flush=True)

def preflight(package):
    cfg=read(package/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['FootLoadStudy'] and cfg['BaseRevision']==BASE and sorted(cfg['ChangedFiles'])==sorted(FILES)
    assert cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedTestCases']==sum(COUNTS.values())==317
    assert cfg['Cases']==CASES and cfg['ZeroTension'] and cfg['HeadAbsolute']==1e-8 and cfg['HeadRelative']==1e-10
    assert cfg['OriginalCaptureManifest']==digest(package/'preserved/backup-manifest.json')==MANIFEST
    assert cfg['PlayerRelativePath']=='preserved/qualified-player/player/DNNE Unity World.exe'
    for e in cfg['PackageFiles']:assert digest(package/e['Path'])==e['Sha256'],e['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Original receipts, qualified player, assembly inputs and dependencies preserved. No model or test executed by preflight.',flush=True)

def validate_wire(folder,original,steps):
    wire=folder/'tendon-bridge'
    config=read(folder/'input.json')
    assert config==read(wire/'configuration.json')
    assert {k:v for k,v in original.items() if k not in ('sessionId','stepSeconds')}=={
        k:v for k,v in config.items() if k not in ('sessionId','stepSeconds')}
    assert config['sessionId']!=original['sessionId']
    dt=h.real(config['stepSeconds']['bits'])*1000
    assert dt==h.real(original['stepSeconds']['bits'])*1000*(50/steps)
    clock=read(folder/'clock.json')
    assert uuid.UUID(clock['sessionId']).hex==config['sessionId'] and clock['physicsStepMs']==dt
    assert (clock['initialPhysicsStep'],clock['physicalEpochMs'],clock['neuralEpochMs'])==(0,0,1000)
    expected=['prelude','bind']+['step','inspect']*(steps-1)+['stop']
    assert len(list(wire.glob('request-*.json')))==len(list(wire.glob('reply-*.json')))==len(expected)
    prev=read(wire/'hello.json');acks=[prev];efforts=set()
    assert prev['operation']=='hello' and prev['sequence']==prev['physicsStep']==0
    assert prev['bodyFingerprint']==head.sha(prev['geometryJson'])
    assert prev['configurationHash']==digest(folder/'input.json')
    for i,operation in enumerate(expected,1):
        request=read(wire/f'request-{i:06d}.json');reply=read(wire/f'reply-{i:06d}.json')
        assert request['operation']==reply['operation']==operation and request['sequence']==reply['sequence']==i
        assert request['sessionId']==reply['sessionId']==prev['sessionId']==config['sessionId']
        assert request['stateHash']==prev['stateHash'] and request['expectedStep']==prev['physicsStep']
        assert request['bodyFingerprint']==reply['bodyFingerprint']==prev['bodyFingerprint'] and reply['geometryJson']==prev['geometryJson']
        assert request['configurationHash']==reply['configurationHash']==prev['configurationHash']
        assert reply['isolated'] and reply['paused'] and not reply['connected'] and reply['unity']=='6000.3.19f1'
        assert reply['stateHash']==head.sha(reply['stateJson']) and reply['observationsHash']==head.sha(reply['observationsJson'])
        assert reply['physicsStep']==prev['physicsStep']+int(operation in ('prelude','step'))
        assert h.real(request['startTimeMs']['bits'])==dt*prev['physicsStep']
        assert h.real(reply['physicalTimeMs']['bits'])==h.real(request['endTimeMs']['bits'])==dt*reply['physicsStep']
        if operation=='step':
            assert [t['muscleId'] for t in request['tensions']]==['tibant_l','tibant_r']
            assert all(h.real(t['axialNewtons']['bits'])==0 for t in request['tensions'])
            assert reply['lastAppliedEffortId']==request['effortId'] and request['effortId'] not in efforts
            efforts.add(request['effortId'])
            points=json.loads(reply['applicationsJson'])['points']
            assert len(points)==8 and all(head.vec(p['appliedForceNewtons'])==[0,0,0] for p in points)
        elif operation!='prelude':
            assert all(reply[k]==prev[k] for k in ('stateJson','observationsJson','applicationsJson','paths'))
        if operation in ('prelude','inspect'):acks.append(reply)
        prev=reply
    assert acks==head.rows(folder/'acknowledged.jsonl') and len(acks)==steps+1
    return acks,dt

def observe(acks,heads,dt):
    rows=[];errors=[];seen=set()
    def check(actual,expected):
        assert math.isfinite(actual) and math.isfinite(expected)
        errors.append(abs(actual-expected)/(1e-8+1e-10*abs(expected)))
    for i,(a,frame) in enumerate(zip(acks,heads,strict=True)):
        assert frame['physicsStep']==a['physicsStep']==i and frame['physicalMs']==dt*i and frame['neuralMs']==1000+dt*i
        assert frame['bodyStateSha256']==a['stateHash']==head.sha(a['stateJson'])
        assert frame['originalObservationsJson']==a['observationsJson']
        assert frame['observationsSha256']==a['observationsHash']==head.sha(a['observationsJson'])
        raw=json.loads(a['observationsJson'])
        assert raw['physicsStep']==i and len(raw['contactsJson'])==15 and len(raw['skullJson'])==3
        contacts=[json.loads(c) for c in raw['contactsJson']]
        by_id={c['inputSource']:c for c in contacts}
        assert len(by_id)==15
        feet=[by_id['avatar_unity_'+side+'_foot_contact'] for side in ('left','right')]
        for c in contacts:
            assert all(math.isfinite(c[k]) and c[k]>=0 for k in ('forceNewtons','impulseNewtonSeconds','durationMilliseconds'))
        forces=[c['forceNewtons'] for c in feet];impulses=[c['impulseNewtonSeconds'] for c in feet]
        record=dict(step=i,ms=i*dt,footNewtons=forces,footImpulseNs=impulses,footNormalY=[c['surfaceNormalY'] for c in feet],
                    otherContactNewtons=sum(c['forceNewtons'] for c in contacts if c not in feet),head={})
        rows.append(record)
        assert [s['sensorId'] for s in frame['samples']]==['centre','left','right']
        ids={s['observation']['sampleId'] for s in frame['samples']}
        assert len(ids)==1 and not ids.intersection(seen)
        seen.update(ids)
        for j,s in enumerate(frame['samples']):
            o=s['observation'];r=s['kinematics'];native=raw['skullJson'][j]
            assert native==s['originalNativeJson'] and head.sha(native)==s['nativeSha256']
            fields=json.loads(native)
            assert all(fields[k]==o[k] for k in o if k!='sampleId')
            assert head.sha(r['rawObservationJson'])==r['rawObservationSha256']
            assert r['physicsStep']==i and r['physicalTimeMs']==dt*i and r['neuralTimeMs']==1000+dt*i
            if not i:
                assert all(r[k] is None for k in ('vestibularInput','accelerationFromStep','previousObservationSha256','averageAccelerationWorldMetersPerSecondSquared'))
                continue
            prior=heads[i-1]['samples'][j]
            assert r['accelerationFromStep']==i-1 and r['previousObservationSha256']==prior['kinematics']['rawObservationSha256']
            dv=head.sub(head.vec(o['pointVelocityWorldMetersPerSecond']),head.vec(prior['observation']['pointVelocityWorldMetersPerSecond']))
            acc=[x/(dt/1000) for x in dv]
            for actual,expected in zip(head.vec(r['averageAccelerationWorldMetersPerSecondSquared']),acc,strict=True):check(actual,expected)
            basis=[head.vec(o[k]) for k in ('rightWorld','upWorld','forwardWorld')]
            g=head.sub(head.vec(o['gravityWorldMetersPerSecondSquared']),acc)
            local=[head.dot(g,basis[0]),-head.dot(g,basis[1]),head.dot(g,basis[2])]
            omega=[head.dot(head.vec(o['angularVelocityWorldRadiansPerSecond']),b) for b in basis]
            sensory=r['vestibularInput']
            assert sensory['physicsStep']==i and sensory['physicalSampleId']==o['sampleId']
            for key,value in zip(('pitchVelocityRadiansPerSecond','yawVelocityRadiansPerSecond','rollVelocityRadiansPerSecond',
                    'gravitoInertialRightMetersPerSecondSquared','gravitoInertialDownMetersPerSecondSquared',
                    'gravitoInertialForwardMetersPerSecondSquared'),omega+local,strict=True):check(sensory[key],value)
            record['head'][s['sensorId']]=dict(rightDownForwardMps2=local,angularRadPerSec=omega)
    assert len(errors)==(len(acks)-1)*27
    return rows,max(errors)

def analyse(package):
    assert read(package/'analysis.json')['passedCases']==317
    old=package/'preserved/native';new=package/'native'
    assert read(new/'result.json')==dict(completed=True,reconstructedOriginalEndpoints=20,newPhysicalSteps=200,
        newEndpoints=203,activeTensions=False,standingQualified=False)
    recorded={};all_cases={};peak_fraction=0
    for case in ('sensory-8192','sensory-16384',*CASES):
        fresh=case in CASES
        folder=(new if fresh else old)/case
        cfg=read(old/'sensory-16384/input.json')
        if fresh:acks,dt=validate_wire(folder,cfg,CASES[case])
        else:acks,dt=head.rows(folder/'acknowledged.jsonl'),h.real(cfg['stepSeconds']['bits'])*1000
        assert len(acks)==CASES.get(case,9)+1 and acks[0]['sessionId'] not in {a[0]['sessionId'] for a in recorded.values()}
        recorded[case]=acks
        if fresh:
            for i in range(1 if case=='half-step' else 2):
                assert acks[i]['stateJson']==recorded['sensory-16384'][i]['stateJson']
            for k in ('links','gravity'):
                assert json.loads(acks[0]['geometryJson'])[k]==json.loads(recorded['sensory-16384'][0]['geometryJson'])[k]
        rows,peak=observe(acks,head.rows(folder/'heads.jsonl'),dt)
        write(package/(case+'-samples.json'),rows)
        peak_fraction=max(peak,peak_fraction)
        loaded=[r for r in rows if max(r['footNewtons'])>0]
        first=loaded[0]['ms'] if loaded else None
        info=dict(endpoints=len(acks),stepMs=dt,firstPositiveFootSampleMs=first,
            firstFootImpulseMs=next((r['ms'] for r in rows if max(r['footImpulseNs'])>0),None),
            positiveFootSamples=len(loaded),bothPositiveSamples=sum(min(r['footNewtons'])>0 for r in rows),
            peakSummedFootNewtons=max(sum(r['footNewtons']) for r in rows),summedFootImpulseNs=sum(sum(r['footImpulseNs']) for r in rows),
            peakHeadSignalMps2=max(math.hypot(*r['head']['centre']['rightDownForwardMps2']) for r in rows[1:]),
            peakErrorFraction=peak)
        all_cases[case]=info
        print(case,'first positive foot reading (ms)',first,'positive samples',len(loaded),
              'peak head signal (m/s^2)',info['peakHeadSignalMps2'],flush=True)
    repeat=all(a['stateJson']==b['stateJson'] and json.loads(a['observationsJson'])['skullJson']==json.loads(b['observationsJson'])['skullJson']
               for a,b in zip(recorded['drop'],recorded['repeat'],strict=True))
    repeat=repeat and read(package/'drop-samples.json')==read(package/'repeat-samples.json')
    unloaded=all(all_cases[k]['positiveFootSamples']==0 and all_cases[k]['summedFootImpulseNs']==0 for k in ('sensory-8192','sensory-16384'))
    contact=all(all_cases[k]['positiveFootSamples']>0 and all_cases[k]['summedFootImpulseNs']>0 for k in CASES)
    ok=repeat and peak_fraction<=1 and unloaded and contact
    write(package/'foot-load.json',dict(completed=True,cases=all_cases,exactRepeat=repeat,maximumHeadErrorFraction=peak_fraction,
        originalUnloaded=unloaded,contactRecorded=contact,checksPassed=ok,originalSteps=18,newSteps=200,
        positiveForceIsSustainedSupport=False,neuronalControlQualified=False,physiologyQualified=False,standingQualified=False))
    if not ok:raise RuntimeError('Foot-load or replay criteria failed. Preserve recordings and inspect foot-load.json.')
    print('Three passive native captures and both original head histories reconciled. Foot contact is separate from standing.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':v.check_tests})[a.stage](a.package.resolve())

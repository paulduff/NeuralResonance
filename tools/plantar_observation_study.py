"""Frozen passive and original Unity endpoints through both body and contact validators."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path,PurePosixPath
import shutil
import struct
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import native_articulated_head_study as head
import vestibular_convergence_study as v

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='644373028bbe3b227dcc050b7d38d03a1be04515'
INPUT=Path('D:/DNNE-build-work/foot-load-20261214-6f5d22')
MANIFEST='1E1A14326398E6048F9DFEC8AED6EE99B14BD642FEE0643423BBA964022E04F3'
REVIEW='B65E2F1A9371CCDD0C85ACF1F11202C6492713BCB0C3B4CFCED453D7B2F36E77'
FILES=['Shared.Contracts/PhysicalContactLimits.cs','ControlProgram/PhysicalBodyTransducerRuntime.cs',
    'ControlProgram/SomaticContactTransducerRuntime.cs','src/NRE.SimAvatar/AvatarPlantarInput.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/PlantarInputTests.cs','tools/NativeMotorBridgeProbe/NativeMotorBridgeProbe.csproj',
    'tools/NativeMotorBridgeProbe/Program.cs','tools/NativeMotorBridgeProbe/PlantarObservationStudy.cs']
COUNTS=dict(PhysicalObservationTests=31,NativeArticulatedHeadInputTests=16,HeadReceiptReplayTests=8,
    UnityBodyEncodingTests=4,UnityBodySensorTests=16,UnitySensoryWireTests=9,PhysicalBodyTransducerTests=23,
    SomaticContactTransducerTests=26,PlantarInputTests=23,AvatarArticulatedBodyTests=40,
    PhysicalSampleTransportTests=22,PhysicalSampleProducerTests=16)
CASES={'sensory-8192':10,'sensory-16384':10,'drop':51,'half-step':101,'repeat':51}
PACKETS=[1,17]

def inventory():
    prior=h.COUNTS
    try:
        h.COUNTS=COUNTS
        return h.inventory()
    finally:h.COUNTS=prior

def archive_source(pkg,revision):
    subprocess.run(['git','archive','--format=zip','--output='+str(pkg/'source.zip'),revision],cwd=ROOT,check=True)
    with ZipFile(pkg/'source.zip') as archive:
        for entry in archive.infolist():
            path=PurePosixPath(entry.filename)
            assert not path.is_absolute() and '..' not in path.parts and ':' not in entry.filename and '\\' not in entry.filename
            assert ((entry.external_attr>>16)&0o170000)!=0o120000
            if not entry.is_dir():
                target=pkg/'source'/path
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream:stream.write(archive.read(entry))

def prepare():
    assert not h.git('status','--porcelain'),'Commit the candidate first.'
    revision=h.git('rev-parse','HEAD')
    assert revision==h.git('rev-parse','origin/main')
    changed=h.git('diff','--name-only',BASE,revision,'--',*v.SCOPES).splitlines()
    assert sorted(changed)==sorted(FILES),changed
    review=ROOT/'artifacts'/(INPUT.name+'-review')
    assert digest(review/'backup-manifest.json')==REVIEW and digest(INPUT/'backup-manifest.json')==MANIFEST
    inventory()
    name='plantar-input-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=INPUT.parent/name;backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    archive_source(pkg,revision)
    head.protected_copy(review,pkg/'review',['review.json','foot-load.json'])
    files=['window-status.json','foot-load.json']
    for case in CASES:
        original=case.startswith('sensory-')
        prefix=('preserved/' if original else '')+'native/'+case+'/'
        files.extend(prefix+f for f in ['heads.jsonl','acknowledged.jsonl','input.json','initial.json' if original else 'clock.json'])
        files.append(case+'-samples.json')
    head.protected_copy(INPUT,pkg/'saved',files)
    for case in CASES:
        source=pkg/'saved'/('preserved' if case.startswith('sensory-') else '')/'native'/case
        shutil.copytree(source,pkg/'inputs'/case)
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'observation-change.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,PlantarObservationStudy=True,ExpectedEndpoints=223,
        ExpectedTestCases=234,ExpectedTestMethods=inventory(),NewControls=23,ExistingControls=211,
        TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),Cases=CASES,Packets=PACKETS,
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg);print(pkg,flush=True)

def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['PlantarObservationStudy'] and cfg['BaseRevision']==BASE
    assert sorted(cfg['ChangedFiles'])==sorted(FILES) and cfg['Packets']==PACKETS
    assert cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedTestCases']==sum(COUNTS.values())==234
    assert cfg['Cases']==CASES and cfg['ExpectedEndpoints']==sum(CASES.values())==223
    assert digest(pkg/'review/backup-manifest.json')==REVIEW and digest(pkg/'saved/backup-manifest.json')==MANIFEST
    assert read(pkg/'review/review.json')['nativeContactVerified'] and read(pkg/'saved/foot-load.json')['checksPassed']
    status=read(pkg/'saved/window-status.json')
    assert status['FootLoadChecksPassed'] and status['PassedTests']==317 and status['Status']=='DIAGNOSTICS_COMPLETE'
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Frozen body measurements, reviewed copies, neuronal sources and dependencies preserved. No model or test executed by preflight.',flush=True)

def check_tests(package):
    cfg=read(package/'configuration.json');ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'}
    tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)};counts=Counter()
    results=tree.findall('.//t:UnitTestResult',ns)
    for row in results:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];counts[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(results)==cfg['ExpectedTestCases'] and dict(counts)==cfg['ExpectedTestMethods']
    print(len(results),'declared controls passed.',flush=True)

def read_rows(path):
    with path.open(encoding='utf-8-sig') as stream:
        return [json.loads(row) for row in stream]

def scalar(x):
    assert math.isfinite(x)
    return struct.pack('>f',x)

def verify_members(original,received):
    # Unity prints long decimals and the .NET serializer uses shortest round trips.
    expected={k[0].upper()+k[1:]:v for k,v in original.items()}
    assert expected.keys()==received.keys()
    for k,v in expected.items():
        if k in ('Sequence','TimestampMs','InputSource'):assert received[k]==v,k
        else:assert scalar(received[k])==scalar(v),k

def analyse_case(pkg,case):
    source=pkg/'inputs'/case
    original=read_rows(source/'acknowledged.jsonl')
    heads=read_rows(source/'heads.jsonl')
    prior=read(pkg/'saved'/(case+'-samples.json'))
    paths=[pkg/'plantar'/(case+'-'+str(n)+'.jsonl') for n in PACKETS]
    assert digest(paths[0])==digest(paths[1]),case
    rows=read_rows(paths[0])
    assert len(rows)==len(original)==len(heads)==len(prior)==CASES[case]
    assert len({uuid.UUID(r['Receipt']['Reading']['SampleId']) for r in rows})==len(rows)
    assert len({r['Receipt']['Sha256'] for r in rows})==len(rows)
    over=[];loaded=[];rejected=[];impulses=[[],[]]
    for i,(reply,headrow,baseline,row) in enumerate(zip(original,heads,prior,rows,strict=True)):
        label=(case,i)
        record=row['Receipt']['Reading']
        assert i==reply['physicsStep']==headrow['physicsStep']==baseline['step']==record['PhysicsStep'],label
        sha=hashlib.sha256(reply['observationsJson'].encode()).hexdigest().upper()
        assert sha==reply['observationsHash']==row['NativeHash']==headrow['observationsSha256'],label
        assert uuid.UUID(row['HeadSampleId'])==uuid.UUID(headrow['samples'][0]['observation']['sampleId']),label
        assert record['PhysicalTimeMs']==baseline['ms']==headrow['physicalMs'],label
        assert record['PreviousPhysicalTimeMs']==(prior[i-1]['ms'] if i else None),label
        assert record['AvailableAtNeuralMs']==row['HeadMs']==headrow['neuralMs']==1000+baseline['ms'],label
        assert len(bytes.fromhex(record['ObservationSha256']))==len(bytes.fromhex(row['Receipt']['Sha256']))==32,label
        raw=json.loads(reply['observationsJson'])
        body=json.loads(raw['bodyJson'])['articulation']
        contacts={c['inputSource']:c for c in map(json.loads,raw['contactsJson'])}
        assert len(contacts)==row['Contacts']==15,label
        if not row['BodyAccepted'] or row['ContactErrors'] or not row['LoadsPreserved']:
            rejected.append(dict(step=i,body=row['BodyError'],contacts=row['ContactErrors'],preserved=row['LoadsPreserved']))
        for j,side in enumerate(('left','right')):
            site=side+'_foot'
            foot=record[side.title()]
            original_contact=contacts['avatar_unity_'+site+'_contact']
            assert foot['SiteId']==site and original_contact['sequence']==i,label
            verify_members(original_contact,foot['Contact'])
            pressure=body[side+'FootPressure']
            verify_members(pressure,foot['RegionalLoads'])
            assert len(pressure)==4 and foot['HasRegionalLoad']==any(x>0 for x in pressure.values()),label
            assert scalar(body[side+'FootLoadNewtons'])==scalar(original_contact['forceNewtons'])==scalar(baseline['footNewtons'][j]),label
            assert scalar(original_contact['impulseNewtonSeconds'])==scalar(baseline['footImpulseNs'][j]),label
            impulses[j].append(original_contact['impulseNewtonSeconds'])
        peak=max(baseline['footNewtons'])
        if peak>0:loaded.append(i)
        assert row['AboveOldLimit']==(peak>5000),label
        if peak>5000:over.append(dict(step=i,ms=baseline['ms'],newtons=baseline['footNewtons']))
    print(case,len(rows),'endpoints, loaded',len(loaded),'over previous limit',len(over),'rejected',len(rejected),flush=True)
    return dict(case=case,endpoints=len(rows),firstLoadMs=prior[loaded[0]]['ms'] if loaded else None,
        loadedSamples=len(loaded),footImpulseNs=[math.fsum(x) for x in impulses],aboveOldLimit=over,rejected=rejected,
        packetStreamsIdentical=True,pairedSha256=digest(paths[0]))

def analyse(pkg):
    results=[analyse_case(pkg,k) for k in CASES]
    over=[(r['case'],e['step']) for r in results for e in r['aboveOldLimit']]
    passed=not any(r['rejected'] for r in results) and ('half-step',29) in over
    write(pkg/'plantar-analysis.json',dict(cases=results,endpoints=sum(CASES.values()),contactFrames=15*sum(CASES.values()),
        packetSizes=PACKETS,checksPassed=passed,liveUnityExecuted=False,neuronalFiringAssessed=False,standingAssessed=False))
    if not passed:raise RuntimeError('Inspect the retained body/contact validation results and full original measurements.')
    print('223 endpoints and 3,345 contacts reconciled in both packet sizes. No neuronal or body integration.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':check_tests})[a.stage](a.package.resolve())

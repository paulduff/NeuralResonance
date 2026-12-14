"""Preserve per-point Unity impulses alongside the unmodified body and contact stream."""
import argparse
from datetime import datetime,timezone
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import plantar_observation_study as paired
import vestibular_convergence_study as v
import native_foot_load_study as foot
import unity_metadata as metadata

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='d982a21c23f58ca213dd52a8dedf25d995023d4b'
FILES=[
    "UnityWorld/Assets/NRE/Runtime/ArticulatedAvatar.cs",
    "UnityWorld/Assets/NRE/Runtime/ArticulatedTendonBridge.cs",
    "UnityWorld/Assets/NRE/Runtime/PlantarContactCapture.cs",
    "UnityWorld/Assets/NRE/Runtime/PlantarContactCapture.cs.meta",
    "src/NRE.SimAvatar/AvatarPlantarImpulse.cs",
    "tests/NeuralResonanceEngine.DNNE.Tests/PlantarImpulseTests.cs",
    "tools/NativeMotorBridgeProbe/FootLoadStudy.cs",
    "tools/NativeMotorBridgeProbe/Program.cs"
]
COUNTS=dict(paired.COUNTS,PlantarImpulseTests=16)
INPUT,MANIFEST,REVIEW=paired.INPUT,paired.MANIFEST,paired.REVIEW
UNITY=Path('C:/Program Files/Unity/Hub/Editor/6000.3.19f1/Editor/Unity.exe')
LIMITS=dict(absoluteNs=1e-6,relative=1e-5,opposingNs=1e-8,unitNormal=2e-5,
            hostAbsolute=1e-10,hostRelative=1e-9,legacyAbsoluteN=1e-4,legacyRelative=2e-5)

def inventory(counts=COUNTS):
    prior=h.COUNTS
    try:
        h.COUNTS=counts
        return h.inventory()
    finally:h.COUNTS=prior

def prepare(placement=None):
    base,changed_files,counts,cases=(BASE,FILES,COUNTS,foot.CASES) if placement is None else (
        placement.BASE,placement.FILES,placement.COUNTS,placement.CASES)
    assert not h.git('status','--porcelain'),'Commit source first.'
    revision=h.git('rev-parse','HEAD')
    assert revision==h.git('rev-parse','origin/main')
    changed=h.git('diff','--name-only',base,revision,'--',*v.SCOPES).splitlines()
    assert sorted(changed)==sorted(changed_files),changed
    tests=inventory(counts)
    review=ROOT/'artifacts'/(INPUT.name+'-review')
    assert digest(INPUT/'backup-manifest.json')==MANIFEST and digest(review/'backup-manifest.json')==REVIEW
    name=('plantar-point-' if placement is None else 'sole-start-')+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=INPUT.parent/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    paired.archive_source(pkg,revision)
    write(pkg/'unity-avatar-inputs.json',metadata.freeze_avatar_assets(ROOT/'UnityWorld',pkg/'source/UnityWorld'))
    write(pkg/'unity-metadata.json',metadata.validate(pkg/'source/UnityWorld'))
    paired.head.protected_copy(review,pkg/'review',['review.json','foot-load.json'])
    files=['window-status.json','foot-load.json']
    for case in ('sensory-8192','sensory-16384'):
        files.extend('preserved/native/'+case+'/'+f for f in ['heads.jsonl','acknowledged.jsonl','input.json','initial.json'])
    files.extend('native/'+case+'/acknowledged.jsonl' for case in foot.CASES)
    paired.head.protected_copy(INPUT,pkg/'prior',files)
    if placement is not None:placement.copy_baseline(pkg)
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'point.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=base,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,PlantarPointStudy=True,PlacementStudy=placement is not None,
        PlacementCriteria=placement.CRITERIA if placement else None,ExpectedTestCases=sum(counts.values()),ExpectedTestMethods=tests,
        Limits=LIMITS,Cases=cases,ExpectedEndpoints=sum(cases.values())+len(cases),NewControls=16,ExistingControls=sum(counts.values())-16,
        UnityExecutable=str(UNITY),UnityExecutableSha256=digest(UNITY),UnityVersion='6000.3.19f1',
        UnityBuildWorkspace=str(pkg.with_name(name+'-unity-build')),
        TestFilter='|'.join('FullyQualifiedName~'+name for name in counts),
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg,placement);print(pkg,flush=True)

def preflight(pkg,placement=None):
    cfg=read(pkg/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['PlantarPointStudy'] and cfg['Limits']==LIMITS
    assert cfg.get('PlacementStudy',False)==(placement is not None)
    if placement is not None:placement.check_baseline(pkg,cfg)
    else:
        assert cfg['BaseRevision']==BASE and sorted(cfg['ChangedFiles'])==sorted(FILES)
        assert cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedTestCases']==sum(COUNTS.values())==250
        assert cfg['Cases']==foot.CASES and cfg['ExpectedEndpoints']==203
    assert cfg['UnityVersion']=='6000.3.19f1' and cfg['UnityExecutable']==str(UNITY)
    assert cfg['UnityBuildWorkspace']==str(pkg.with_name(pkg.name+'-unity-build'))
    assert metadata.validate(pkg/'source/UnityWorld')==read(pkg/'unity-metadata.json')
    assert metadata.avatar_assets(pkg/'source/UnityWorld')==read(pkg/'unity-avatar-inputs.json')
    assert digest(pkg/'review/backup-manifest.json')==REVIEW and digest(pkg/'prior/backup-manifest.json')==MANIFEST
    assert read(pkg/'prior/window-status.json')['FootLoadChecksPassed']
    assert read(pkg/'prior/foot-load.json')==read(pkg/'review/foot-load.json')
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet','Unity'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Original body evidence, Avatar assets, point observer, criteria and dependencies verified. No model or test executed by preflight.',flush=True)

def vector(v):
    assert set(v)==set('xyz') and all(math.isfinite(x) for x in v.values())
    return tuple(v[k] for k in 'xyz')

def signed_error(raw,total):
    return min(math.dist(raw,total),math.dist(raw,tuple(-x for x in total)))

def close(a,b):
    if a is None or b is None:return a is b
    return math.isclose(a,b,rel_tol=LIMITS['hostRelative'],abs_tol=LIMITS['hostAbsolute'])

def sole(sample,reduced,side,seconds,contact,pressure):
    assert sample['site']==reduced['site']==side+'_foot'
    assert contact['inputSource']=='avatar_unity_'+side+'_foot_contact'
    counts=[0]*4;regions=[0.]*4;excluded=0.;weighted=[];sums=[];errors=[];tangents=[];projected_errors=[]
    ok=True;matches=True
    for pair,audit in zip(sample['pairs'],reduced['audits'],strict=True):
        total=vector(pair['impulse']);sums.append(math.hypot(*total))
        points=pair['points'];assert points
        forces=[];normal_vectors=[];components=[];transverse=[];positions=[]
        for p in points:
            assert p['ownCollider'] and p['other'].strip() and math.isfinite(p['separation'])
            vector(p['position'])
            n=vector(p['normal']);imp=vector(p['impulse']);local=vector(p['local'])
            size=math.hypot(*n);assert abs(size-1)<=LIMITS['unitNormal']
            cosine=math.fsum(x*y for x,y in zip(n,imp))/size
            projection=tuple(x*cosine/size for x in n)
            forces.append(imp);normal_vectors.append(projection);components.append(cosine)
            transverse.append(math.dist(projection,imp))
            positions.append((n[1]>.5,local[0],local[2]))
        sign=-1 if max(components,key=abs)<0 else 1
        error=signed_error(tuple(map(math.fsum,zip(*forces))),total)
        projected=signed_error(tuple(map(math.fsum,zip(*normal_vectors))),total)
        limit=LIMITS['absoluteNs']+LIMITS['relative']*max(sums[-1],math.fsum(math.hypot(*v) for v in forces))
        consistent=error<=limit and min(sign*q for q in components)>=-LIMITS['opposingNs']
        ok &= consistent
        errors.append(error/limit);tangents.append(sum(transverse));projected_errors.append(projected)
        matches &= (audit['orientation']==sign and audit['consistent']==consistent and
                    close(audit['vectorErrorNs'],error) and close(audit['vectorLimitNs'],limit) and
                    close(audit['projectedErrorNs'],projected) and close(audit['tangentialNs'],sum(transverse)))
        for value,(support,x,z) in zip(components,positions):
            ns=value*sign
            if not support:excluded+=ns;continue
            index=2*(z>=0)+int(x<0 if side=='left' else x>0)
            counts[index]+=1;regions[index]+=ns;weighted.append((ns,x,z))
    support=math.fsum(regions)
    centre=[math.fsum(p[0]*p[k] for p in weighted)/support if support>0 else None for k in (1,2)]
    matches &= (reduced['consistent']==ok and close(reduced['supportNs'],support) and
                close(reduced['normalNewtons'],support/seconds) and close(reduced['excludedNs'],excluded) and
                close(reduced['centreX'],centre[0]) and close(reduced['centreZ'],centre[1]) and
                all(close(a,b) for a,b in zip(regions,reduced['regionNs'],strict=True)))
    aggregate=math.fsum(sums)
    legacy=[pressure[r+'LoadNewtons'] for r in ('heelMedial','heelLateral','forefootMedial','forefootLateral')]
    equal=[contact['forceNewtons']*k/max(1,sum(counts)) for k in counts]
    legacy_ok=math.isclose(aggregate,contact['impulseNewtonSeconds'],rel_tol=LIMITS['legacyRelative'],abs_tol=LIMITS['absoluteNs'])
    legacy_ok &= all(math.isclose(x,y,rel_tol=LIMITS['legacyRelative'],abs_tol=LIMITS['legacyAbsoluteN'])
                     for x,y in zip(legacy+[contact['forceNewtons']],equal+[aggregate/seconds]))
    # Compare the *shape* as fractions, separate from aggregate vs normal magnitude.
    fraction=.5*sum(abs(q/support-k/sum(counts)) for q,k in zip(regions,counts)) if support>0 else None
    return dict(side=side,pairs=len(sums),supportPoints=sum(counts),points=sum(len(p['points']) for p in sample['pairs']),
        aggregateNs=aggregate,supportNs=support,excludedNs=excluded,regionsNs=regions,centreXZ=centre,legacyNewtons=legacy,
        distributionDifference=fraction,maxVectorErrorFraction=max(errors,default=0),tangentialNs=sum(tangents),
        maxProjectedVectorErrorNs=max(projected_errors,default=0),vectorAccounting=ok,hostMatches=matches,legacyMatches=legacy_ok)

def observation(ack):
    o=json.loads(ack['observationsJson'])
    def strip(text):
        row=json.loads(text);del row['timestampMs'];return row
    return strip(o['bodyJson']),[strip(c) for c in o['contactsJson']],o['skullJson']

def capture(pkg,name,steps,*,placement=None):
    folder=pkg/'native'/name
    original=read(pkg/'prior/preserved/native/sensory-16384/input.json')
    acks,dt=foot.validate_wire(folder,original,steps)
    _,peak=foot.observe(acks,paired.head.rows(folder/'heads.jsonl'),dt)
    previous=paired.read_rows(pkg/'prior/native'/name/'acknowledged.jsonl') if placement is None else None
    resolved=paired.read_rows(folder/'point-loads.jsonl')
    assert len(list((folder/'tendon-bridge').glob('plantar-*.json')))==len(acks)
    records=[];raw_feet=[]
    if previous is not None:
        matching=all(ack['stateJson']==old['stateJson'] and observation(ack)==observation(old)
                     for ack,old in zip(acks,previous,strict=True))
    else:
        matching=placement.verify_start(pkg,name,acks)
    for step,(ack,host) in enumerate(zip(acks,resolved,strict=True)):
        data=read(folder/'tendon-bridge'/f'plantar-{step:06d}.json')
        assert data['physicsStep']==host['physicsStep']==step and data['sequence']==max(0,2*step-1)
        assert data['sessionId']==ack['sessionId'] and data['stateHash']==ack['stateHash']
        assert data['observationsHash']==host['observationsHash']==ack['observationsHash']
        body,contacts,skull=observation(ack)
        by_id={c['inputSource']:c for c in contacts}
        assert step or all(not f['pairs'] for f in data['feet'])
        raw_feet.append(data['feet'])
        for side,sample,reduced in zip(('left','right'),data['feet'],host['feet'],strict=True):
            evidence=sole(sample,reduced,side,dt/1000,by_id['avatar_unity_'+side+'_foot_contact'],
                          body['articulation'][side+'FootPressure'])
            records.append(dict(step=step,physicalMs=step*dt,**evidence))
    write(pkg/(name+'-points.json'),records)
    shape=[r['distributionDifference'] for r in records if r['distributionDifference'] is not None]
    info=dict(endpoints=len(acks),pointCount=sum(r['points'] for r in records),pairs=sum(r['pairs'] for r in records),
              headErrorFraction=peak,
              vectorAccounting=all(r['vectorAccounting'] for r in records),
              hostMatches=all(r['hostMatches'] for r in records),legacyMatches=all(r['legacyMatches'] for r in records),
              maxVectorErrorFraction=max(r['maxVectorErrorFraction'] for r in records),
              maxProjectedVectorErrorNs=max(r['maxProjectedVectorErrorNs'] for r in records),
              loadedFootSamples=len(shape),maxDistributionDifference=max(shape,default=None),
              loadedSides=sorted({r['side'] for r in records if r['supportNs']>0}),
              normalImpulseNs=sum(r['supportNs'] for r in records),aggregateNs=sum(r['aggregateNs'] for r in records),
              excludedNs=sum(r['excludedNs'] for r in records),pointTangentialNs=sum(r['tangentialNs'] for r in records))
    info['physicalReplay' if previous is not None else 'placementVerified']=matching
    info['passed']=matching and all(info[k] for k in ('hostMatches','legacyMatches','vectorAccounting')) and peak<=1 and info['loadedSides']==['left','right']
    print(name,json.dumps(info),flush=True)
    return info,raw_feet

def analyse(pkg):
    assert read(pkg/'native/result.json')==dict(completed=True,reconstructedOriginalEndpoints=20,newPhysicalSteps=200,
        newEndpoints=203,activeTensions=False,standingQualified=False)
    cases={};raw={}
    for name,steps in foot.CASES.items():cases[name],raw[name]=capture(pkg,name,steps)
    repeat=raw['drop']==raw['repeat']
    passed=repeat and all(c['passed'] for c in cases.values())
    write(pkg/'plantar-points.json',dict(cases=cases,rawRepeat=repeat,criteriaPassed=passed,limits=LIMITS,
          tissueStressMeasured=False,neuronalControlQualified=False,standingQualified=False))
    if not passed:raise RuntimeError('Point accounting or original motion failed. Keep original limits and every raw sample.')
    print('All 203 original endpoints and the individual foot contacts reconciled. No tissue stress or neuronal command.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':paired.check_tests})[a.stage](a.package.resolve())

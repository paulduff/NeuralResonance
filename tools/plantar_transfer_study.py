"""Frozen original Unity floor contacts through candidate tissue, Merkel fibres and spinal contacts."""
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
import plantar_ingress_study as ingress
from decimal import Decimal as D,localcontext
from collections import Counter

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='11ca7a9996fe626203b4aeb51c6f5c7d6365bc1b'
FILES=['src/NRE.SimAvatar/AvatarPlantarStressInput.cs','tests/NeuralResonanceEngine.DNNE.Tests/PlantarStressTests.cs',
       'tools/NativeMotorBridgeProbe/PlantarTransferStudy.cs','tools/NativeMotorBridgeProbe/Program.cs']
COUNTS=dict(ingress.COUNTS,PlantarImpulseTests=16,PlantarStressTests=16)
INPUT=Path('D:/DNNE-build-work/plantar-point-20261214-565cf6')
MANIFEST='C0E90DC43630D6A9F48DF7A439E6F5853432E3735473815A750B7A1237F185C9'
REVIEW='89A70FEB254460FFF1249C9231AC11577B32728418867B37F8884C18FA3347AF'
INGRESS='3D17432B6AA670928407BF3A95838F3F6AAAC2D56D8F7D276B2A142BDF1C2D84'
DROPS={'drop':50,'half-step':100,'repeat':50}
FIELDS=[(side,region) for side in ('Left','Right')
        for region in ('HeelMedial','HeelLateral','ForefootMedial','ForefootLateral')]
SITES=['Eight','Five','Three','One']
CONDITIONS=[(1,15,False),(2,15,False),(1,30,False),(2,30,False),(2,15,True)]
PROJECTION=ingress.PROJECTION
EPOCH,DELAY,STEPS=1000,2.5,1600
BOUNDS=dict(stressPa=1e-8,relativeStress=1e-10,spikeMs=1e-6,voltageMv=1e-6,historyPa=1e-8,currentPa=2e-9)

def inventory():
    prior=h.COUNTS
    try:
        h.COUNTS=COUNTS
        return h.inventory()
    finally:h.COUNTS=prior

def prepare():
    assert not h.git('status','--porcelain'),'Commit source first.'
    revision=h.git('rev-parse','HEAD')
    assert revision==h.git('rev-parse','origin/main')
    changed=h.git('diff','--name-only',BASE,revision,'--',*v.SCOPES).splitlines()
    assert sorted(changed)==sorted(FILES),changed
    tests=inventory()
    review=ROOT/'artifacts'/(INPUT.name+'-review')
    assert digest(INPUT/'backup-manifest.json')==MANIFEST and digest(review/'backup-manifest.json')==REVIEW
    route=ROOT/'artifacts'/'plantar-ingress-20261214-85ef65-review'
    assert digest(route/'backup-manifest.json')==INGRESS
    name='plantar-transfer-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=INPUT.parent/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    paired.archive_source(pkg,revision)
    paired.head.protected_copy(review,pkg/'review',['review.json','plantar-points.json'])
    paired.head.protected_copy(route,pkg/'route',['review.json','plantar-ingress.json'])
    files=['window-status.json','plantar-points.json']
    for drop,n in DROPS.items():
        prefix='native/'+drop+'/'
        files.extend(prefix+name for name in ('clock.json','acknowledged.jsonl','input.json'))
        files.extend(prefix+f'tendon-bridge/plantar-{k:06d}.json' for k in range(n+1))
    paired.head.protected_copy(INPUT,pkg/'input',files)
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'route.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,PlantarTransferStudy=True,ExpectedEndpoints=203,ExpectedHistories=15,
        ExpectedTestCases=364,ExpectedTestMethods=tests,NewControls=16,ExistingControls=348,
        Conditions=CONDITIONS,Bounds=BOUNDS,EpochMs=EPOCH,DelayMs=DELAY,Steps=STEPS,Projection=PROJECTION,
        TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg);print(pkg,flush=True)

def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['PlantarTransferStudy'] and cfg['BaseRevision']==BASE
    assert sorted(cfg['ChangedFiles'])==sorted(FILES) and cfg['ExpectedTestMethods']==inventory()
    assert cfg['ExpectedTestCases']==sum(COUNTS.values())==364
    assert [cfg[k] for k in ('ExpectedEndpoints','ExpectedHistories','EpochMs','DelayMs','Steps','Projection')]==[
        203,15,EPOCH,DELAY,STEPS,PROJECTION]
    assert cfg['Conditions']==list(map(list,CONDITIONS)) and cfg['Bounds']==BOUNDS
    assert digest(pkg/'review/backup-manifest.json')==REVIEW and read(pkg/'review/plantar-points.json')['criteriaPassed']
    assert digest(pkg/'route/backup-manifest.json')==INGRESS and read(pkg/'route/plantar-ingress.json')['deliveryCriteriaPassed']
    assert digest(pkg/'input/backup-manifest.json')==MANIFEST and read(pkg/'input/window-status.json')['PointAccountingPassed']
    assert read(pkg/'review/plantar-points.json')==read(pkg/'input/plantar-points.json')
    tract=[c for p in read(pkg/'source/connectivity/dnne-connectivity.json') if p['source']=='SomaticAfferents'
           for c in p['connections'] if c['projectionType']=='cutaneous_reflex_afference']
    assert len(tract)==1 and tract[0]['target']=='SpinalCordMotor' and tract[0]['neurotransmitter']=='GLUTAMATE'
    assert tract[0]['synapseId']==PROJECTION
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Original contact points, spinal projection, receiving and learning equations and runtime preserved. No model or test executed by preflight.',flush=True)

def pressure(sample,step_ms,depth,inset):
    """Independent 50-digit point solution in millimetres, using vertical floor impulses only."""
    pi=D("3.1415926535897932384626433832795028841971693993751")
    with localcontext() as ctx:
        ctx.prec=50
        result=[]
        for side,foot in enumerate(sample['feet']):
            assert foot['site']==('left_foot','right_foot')[side]
            points=[]
            for pair in foot['pairs']:
                for p in pair['points']:
                    assert p['other']=='Physical floor' and p['ownCollider'] and p['normal']==dict(x=0,y=1,z=0)
                    force=abs(p['impulse']['y'])*1000/D(step_ms)
                    points.append((force,p['local']['x']*1000,p['local']['z']*1000))
            for region in range(4):
                sx=(1,-1)[(side+region)%2]
                sz=(-1,1)[region//2]
                triggers={}
                for key,ox,oz in zip(SITES,(1,-1,1,-1),(1,1,-1,-1),strict=True):
                    x=sx*(55-inset+ox)
                    z=sz*(125-inset+oz)
                    total=D(0)
                    for force,px,pz in points:
                        r=((x-px)**2+(z-pz)**2+depth**2).sqrt()
                        total+=3*force*depth**3*10**6/(2*pi*r**5)
                    triggers[key]=float(total)
                result.append(triggers)
        return result

def compare_loads(path,folder,steps,ms,depth,inset):
    saved=paired.read_rows(folder/'loads.jsonl')
    assert len(saved)==steps+1
    largest=0.
    for k,row in enumerate(saved):
        sample=json.loads((path/'tendon-bridge'/f'plantar-{k:06d}.json').read_text(encoding='utf-8-sig'),parse_float=D)
        assert row['Step']==sample['physicsStep']==k and row['AvailableAtMs']==EPOCH+ms*k
        assert row['UntilMs']==EPOCH+ms*(k+1) and len(row['SourceDigest'])==64
        for i,(field,reference) in enumerate(zip(row['Fields'],pressure(sample,ms,depth,inset),strict=True)):
            assert field['Field']==dict(Side=i//4,Region=i%4)
            for key,expected in reference.items():
                x=field['Pascals'][key]
                err=abs(x-expected)
                assert math.isfinite(x) and x>=0 and err<=BOUNDS['stressPa']+BOUNDS['relativeStress']*abs(expected),(k,i,key,x,expected)
                largest=max(largest,err)
    assert len({r['SourceDigest'] for r in saved})==len(saved)
    return saved,largest

def fibres(folder,layout,loads,cut):
    div=layout['divisions']
    cells=layout['cells']
    assert len(set(cells))==len(cells)==8
    signals={}
    peaks=[0.]*8
    saved={}
    events=[]
    steps=0
    endpoint={}
    errors=Counter()
    zero=dict.fromkeys(SITES,0)
    for scale,name in ((1,'endpoints'),(2,'refined')):
        last=[-1]*8
        ordinal=[0]*8
        dt=layout['dt']/scale
        seen=set()
        common=set()
        with (folder/(name+'.jsonl')).open(encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line)
                k,i,r=row['k'],row['i'],row['r']
                tick=r['StartingStep']+1
                assert 0<=i<8 and 1<=tick<=STEPS*scale and k==(tick-1)//(div*scale)
                assert last[i]<tick and (scale==2 or tick==(1 if last[i]<0 else last[i]+1))
                last[i]=tick
                assert loads[k]['AvailableAtMs']<=r['StartMs']==EPOCH+(tick-1)*dt
                assert r['EndMs']==EPOCH+tick*dt<=loads[k]['UntilMs']
                expected=zero if cut else loads[k]['Fields'][i]['Pascals']
                assert r['Input']==expected
                assert 0<=r['RefractoryRemainingMs']<=1
                assert len(r['Heminodes'])==4
                for h,key in zip(r['Heminodes'],SITES,strict=True):
                    assert h['StressPa']==expected[key] and all(map(math.isfinite,h.values()))
                    assert 0<=h['VoltageMv']<=30 and h['CurrentPicoampsPerComplex']>=0
                    peaks[i]=max(peaks[i],h['StressPa'])
                event=r['Spike']
                if event:
                    oid=event['EventId']
                    ordinal[i]+=1
                    assert oid not in seen and event['Ordinal']==ordinal[i] and event['CompletedStep']==tick
                    assert r['StartMs']<event['TimeMs']<=r['EndMs'] and event['CellId']==cells[i]
                    assert event['InitiatingClusterSize'] in (8,5,3,1)
                    seen.add(oid)
                    if scale==1:
                        events.append(dict(k=k,i=i,spike=event))
                        saved[oid]=(i,event)
                    else:
                        j,original=saved[oid]
                        assert i==j and event['Ordinal']==original['Ordinal'] and event['InitiatingClusterSize']==original['InitiatingClusterSize']
                        error=abs(event['TimeMs']-original['TimeMs'])
                        errors['spikeMs']=max(errors['spikeMs'],error)
                        assert error<=BOUNDS['spikeMs']
                if tick%(div*scale)==0:
                    common.add((k,i))
                    if scale==1:endpoint[k,i]=r
                    else:
                        base=endpoint[k,i]
                        assert abs(base['RefractoryRemainingMs']-r['RefractoryRemainingMs'])<=BOUNDS['spikeMs']
                        for a,b in zip(base['Heminodes'],r['Heminodes'],strict=True):
                            for key,x in a.items():
                                kind={'VoltageMv':'voltageMv','CurrentPicoampsPerComplex':'currentPa'}.get(key,'historyPa')
                                err=abs(x-b[key]);errors[kind]=max(errors[kind],err)
                                assert err<=BOUNDS[kind],(k,i,key,x,b[key])
                elif scale==2:assert event
                if scale==1:steps+=1
        assert seen==set(saved) and last==[STEPS*scale]*8 and len(common)==8*(len(loads)-1)
    assert steps==STEPS*8 and events==paired.read_rows(folder/'events.jsonl')
    assert not cut or not events
    for i,(side,region) in enumerate(FIELDS):
        times=[p['TimeMs']-EPOCH for j,p in saved.values() if j==i]
        assert all(b-a>=1-1e-10 for a,b in zip(times,times[1:]))
        signals[side+'/'+region]=dict(maximumAppliedPa=peaks[i],events=len(times),
            firstMs=min(times,default=None),lastMs=max(times,default=None),
            shortestSpacingMs=min((b-a for a,b in zip(times,times[1:])),default=None))
    return saved,signals,dict(errors)

def inspect(pkg,drop,depth,inset,cut):
    path=pkg/'input/native'/drop
    label=f'{drop}-d{depth}-i{inset}'+('-cut' if cut else '')
    folder=pkg/'transfer'/label
    rows=lambda key:paired.read_rows(folder/(key+'.jsonl'))
    summary=read(folder/'summary.json');layout=read(folder/'sources.json')
    clock=read(path/'clock.json')
    ms=clock['physicsStepMs']
    assert layout['clock']['Fingerprint']==clock['fingerprint']
    assert layout['cut'] is cut and layout['Delay']==DELAY and layout['divisions']*DROPS[drop]==STEPS
    dt=ms/layout['divisions']
    assert layout['dt']==dt and clock['neuralEpochMs']==EPOCH
    loads,error=compare_loads(path,folder,DROPS[drop],ms,depth,inset)
    saved,signals,refinement=fibres(folder,layout,loads,cut)
    sources={r['Source']['CellId']:r for r in layout['Inputs']}
    assert len(sources)==len(layout['Inputs'])==8 and set(sources)==set(layout['cells'])
    for i,cell in enumerate(layout['cells']):
        source=sources[cell]['Source']
        side,region=FIELDS[i]
        assert source['SessionId']==layout['Session'] and source['Plantar']==dict(Side=side,Region=region)
        assert source['NeuronId']==side+':'+region+':merkel_sa1:'+uuid.UUID(cell).hex
        assert source['EpochMs']==EPOCH and source['StepMs']==dt
        route,=sources[cell]['Routes']
        assert route['ProjectionId']==PROJECTION and route['RemainingDelayMs']==DELAY and route['TargetCell']==8+i//2
    partition=layout['divisions']
    progress=dict.fromkeys(sources,0);admissions={};contacts={};seen=set();packets=0
    with (folder/'packets.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            p=json.loads(line);cell=p['Cell'];packets+=1
            assert p['StartingStep']==progress[cell] and p['CompletedStep']==min(STEPS,progress[cell]+partition)
            progress[cell]=p['CompletedStep']
            r=p['Receipt']
            assert r['PacketFingerprint']==p['Fingerprint'] and r['SourceCompletedStep']==progress[cell]
            assert r['SourceCompletedMs']==EPOCH+dt*progress[cell] and r['TargetSafeThroughMs']==EPOCH+dt*min(progress.values())+DELAY
            for event,delivery in zip(p['Events'],r['Deliveries'],strict=True):
                key=event['MessageId'];index,spike=saved[key]
                assert key==delivery['OriginalEventId'] and key not in seen and spike['CellId']==cell
                seen.add(key)
                assert p['StartingStep']<event['CompletedStep']<=p['CompletedStep']
                assert all(spike[k]==event[k] for k in ('Ordinal','CompletedStep','InitiatingClusterSize'))
                assert spike['TimeMs']==event['CrossingTimeMs']==delivery['SourceTimeMs']
                assert delivery['ScheduledArrivalMs']==spike['TimeMs']+DELAY
                assert delivery['TargetCell']==8+index//2 and delivery['ProjectionId']==PROJECTION
                assert contacts.setdefault(cell,delivery['ContactId'])==delivery['ContactId']
                assert delivery['DeliveryId'] not in admissions
                admissions[delivery['DeliveryId']]=(cell,delivery)
    assert packets==summary['packetCount']==8*math.ceil(STEPS/partition)
    assert set(progress.values())=={STEPS} and seen==set(saved) and len(set(contacts.values()))==len(contacts)
    delivered=rows('deliveries');learning=rows('contacts')
    # The last input boundary is real. Keep delayed contacts queued beyond it.
    due={key for key,(_,item) in admissions.items() if item['ScheduledArrivalMs']<=EPOCH+STEPS*dt}
    assert len(delivered)==len(learning)==len(due) and {d['OriginalMessageId'] for d in delivered}==due
    arrivals=[];weights=0
    for actual,plasticity in zip(delivered,learning,strict=True):
        message=json.loads(actual['OriginalJson'])
        identifier=actual['OriginalMessageId']
        cell,a=admissions[identifier]
        origin=sources[cell]['Source']
        assert message['MessageId']==plasticity['MessageId']==identifier
        assert message['SourceNeuronId']==origin['NeuronId'] and message['SourceInstanceKey']==origin['InstanceKey']
        assert message['TimestampMs']==a['SourceTimeMs'] and message['ProjectionId']==PROJECTION
        assert not (message['IsFeedback'] or message['IsSyntheticBackground'] or message['IsRightingCircuitSpike'])
        assert a['TargetCell']==actual['ActualTargetIndex']==plasticity['Target']
        assert actual['ArrivalAtMs']==actual['AppliedAtMs']==a['ScheduledArrivalMs']==plasticity['ProcessedMs']==plasticity['ScheduledMs']
        arrivals.append(actual['AppliedAtMs'])
        syn=a['ContactId']
        assert syn==plasticity['ContactId']==actual['ReceivingContactId']==message['SynapseId']
        pre={r['ContactId']:r for r in plasticity['Before']}
        post={r['ContactId']:r for r in plasticity['After']}
        assert pre.keys()==post.keys() and all(pre[k]==post[k] for k in pre if k!=syn)
        assert post[syn]['Updates']==pre[syn]['Updates']+1 and post[syn]['PreTrace']>0
        assert not post[syn]['Synthetic'] and post[syn]['SourceNeuron']==origin['NeuronId']
        weights+=int(pre[syn]['Weight']!=post[syn]['Weight'])
    assert arrivals==sorted(arrivals)
    ticks=rows('targets')
    assert len(ticks)==STEPS==summary['ticks']==summary['CompletedTick']
    peak={i:0. for i in range(8,12)}
    first={i:min((d['AppliedAtMs'] for d in delivered if d['ActualTargetIndex']==i),default=math.inf) for i in peak}
    for k,t in enumerate(ticks,1):
        assert t['Tick']==k and t['TimeMs']==EPOCH+k*dt
        assert [q['Index'] for q in t['Targets']]==list(peak)
        for q in t['Targets']:
            i=q['Index']
            assert all(math.isfinite(q[key]) for key in ('Ampa','Nmda','VoltageMv','NetSynapticCurrent'))
            if t['TimeMs']<first[i]:assert q['Ampa']==q['Nmda']==0
            peak[i]=max(peak[i],q['Ampa'])
    assert summary['spikes']==summary['admitted']==len(saved)
    assert summary['actual']==summary['learned']==len(due) and summary['QueuedEvents']==len(saved)-len(due)
    assert summary['ReceivingContacts']==len({admissions[key][0] for key in due})
    assert summary['Commands']==0 and summary['LiveBody'] is False and summary['outCount']==len(rows('outgoing'))
    if cut:assert not any(peak.values()) and not saved
    print(label,'events',len(saved),'applied',len(due),'retained',len(saved)-len(due),'peak AMPA',peak,flush=True)
    return dict(name=label,fields=signals,peakAmpa=peak,maximumStressErrorPa=error,refinementErrors=refinement,
                spikes=len(saved),applied=len(due),queued=len(saved)-len(due),receivingContacts=summary['ReceivingContacts'],
                weightChanges=weights,outgoing=summary['outCount'],endpointCount=len(loads),spinalTicks=len(ticks))

def analyse(pkg):
    summaries={}
    for d in DROPS:
        for condition in CONDITIONS:
            result=inspect(pkg,d,*condition)
            summaries[result['name']]=result
        base=pkg/'transfer'/(d+'-d2-i15')
        assert digest(base/'loads.jsonl')==digest(base.with_name(base.name+'-cut')/'loads.jsonl')
    for depth,inset,cut in CONDITIONS:
        suffix=f'-d{depth}-i{inset}'+('-cut' if cut else '')
        a,b=(summaries[name+suffix] for name in ('drop','repeat'))
        assert a['fields']==b['fields'] and a['spikes']==b['spikes']
    assert len(summaries)==15
    write(pkg/'transfer-analysis.json',dict(cases=summaries,accountingPassed=True,
        measuredSkinStress=False,independentCoupledTrajectoryQualified=False,
        physiologicalFiringQualified=False,liveBrain=False,standingQualified=False))
    print('All 203 original endpoints and 15 stress histories accounted for. Inspect geometry sensitivity and firing separately.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':paired.check_tests})[a.stage](a.package.resolve())

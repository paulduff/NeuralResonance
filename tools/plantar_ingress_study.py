"""Replay original touch nerve events through the declared cutaneous spinal projection."""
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
import merkel_fibre_study as merkel

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='fa910e053dbacb30421e4c922d7d3681033a1b60'
FILES=[
    "Protocol/ObservedAfferentPacket.cs",
    "Protocol/ObservedPlantarOrigin.cs",
    "Structures/_SharedRuntime/ConvergentAfferentIngress.cs",
    "Structures/_SharedRuntime/IsolatedAfferentIngress.cs",
    "Structures/_SharedRuntime/StructureEngine.cs",
    "tools/NativeMotorBridgeProbe/Program.cs",
    "src/NRE.SimAvatar/AvatarMerkelPacketSource.cs",
    "tests/NeuralResonanceEngine.DNNE.Tests/PlantarIngressTests.cs",
    "tools/NativeMotorBridgeProbe/PlantarIngressStudy.cs"
]
COUNTS=dict(merkel.COUNTS,PlantarIngressTests=15,ConvergentAfferentIngressTests=14,ObservedAfferentIngressTests=20,
            VestibularConvergenceConnectionTests=19,CanalConvergenceConnectionTests=12)
INPUT=Path('D:/DNNE-build-work/merkel-fibre-20261214-7e9b5f')
MANIFEST='E5C2B54A833B013F3DDB3144B8F7065D1F9EC71DD5FBF62F103C3E87811D346C'
REVIEW='A98D4955B209996E302884E371AC403463ADD38C30D5987A5F47879C59CD6015'
PROJECTION='7f8f58cb-ef95-4f17-89ec-74b49f4f1093'
STEPS=7296
DT=.25
DELAY=2.5
EPOCH=1000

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
    name='plantar-ingress-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=INPUT.parent/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    paired.archive_source(pkg,revision)
    paired.head.protected_copy(review,pkg/'review',['review.json','merkel-analysis.json'])
    paired.head.protected_copy(INPUT,pkg/'input',['stimuli.json','window-status.json','merkel-analysis.json']+
        ['fibre/'+s['Name']+'-4.jsonl' for s in merkel.stimuli()])
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'route.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,PlantarIngressStudy=True,ExpectedOriginalSpikes=64,OriginalSamples=11192,
        ExpectedTestCases=332,ExpectedTestMethods=tests,NewControls=15,ExistingControls=317,
        StepMs=DT,EpochMs=EPOCH,DelayMs=DELAY,Steps=STEPS,Projection=PROJECTION,Partitions=[1,17],
        TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg);print(pkg,flush=True)

def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['PlantarIngressStudy'] and cfg['BaseRevision']==BASE
    assert sorted(cfg['ChangedFiles'])==sorted(FILES) and cfg['ExpectedTestMethods']==inventory()
    assert cfg['ExpectedTestCases']==sum(COUNTS.values())==332
    assert [cfg[k] for k in ['ExpectedOriginalSpikes','OriginalSamples','StepMs','EpochMs','DelayMs','Steps','Projection','Partitions']]==[
        64,11192,DT,EPOCH,DELAY,STEPS,PROJECTION,[1,17]]
    assert digest(pkg/'review/backup-manifest.json')==REVIEW and read(pkg/'review/review.json')['prescribedStressNumericsVerified']
    assert digest(pkg/'input/backup-manifest.json')==MANIFEST and read(pkg/'input/window-status.json')['MerkelNumericsPassed']
    assert read(pkg/'input/stimuli.json')==merkel.stimuli()
    assert read(pkg/'input/merkel-analysis.json')==read(pkg/'review/merkel-analysis.json')
    tract=[c for p in read(pkg/'source/connectivity/dnne-connectivity.json') if p['source']=='SomaticAfferents'
           for c in p['connections'] if c['projectionType']=='cutaneous_reflex_afference']
    assert len(tract)==1 and tract[0]['target']=='SpinalCordMotor' and tract[0]['neurotransmitter']=='GLUTAMATE'
    assert tract[0]['synapseId']==PROJECTION
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Original fibre steps, spinal projection, receiving and learning equations and runtime preserved. No model or test executed by preflight.',flush=True)

def inspect(pkg,partition):
    folder=pkg/'relay'/('batch-'+str(partition))
    rows=lambda key:paired.read_rows(folder/(key+'.jsonl'))
    summary=read(folder/'summary.json');layout=read(folder/'sources.json')
    assert layout['partition']==partition and layout['Steps']==STEPS and layout['Dt']==DT and layout['Epoch']==EPOCH and layout['Delay']==DELAY
    trials={t['Name']:t for t in layout['Trials']}
    sources={r['Source']['CellId']:r for r in layout['Inputs']}
    assert len(trials)==len(sources)==7
    saved={}
    for s in merkel.stimuli():
        name=s['Name'];trial=trials[name];cell=trial['Cell']
        original=paired.read_rows(pkg/'input/fibre'/(name+'-4.jsonl'))
        assert len(original)==trial['SavedRows']
        metadata=sources[cell];source=metadata['Source']
        side=['Left','Right'][s['Side']]
        region=['HeelMedial','HeelLateral','ForefootMedial','ForefootLateral'][s['Region']]
        assert source['Plantar']==dict(Side=side,Region=region)
        assert source['NeuronId']==side+':'+region+':merkel_sa1:'+uuid.UUID(cell).hex
        assert source['EpochMs']==EPOCH and source['StepMs']==DT
        route,=metadata['Routes']
        assert route['ProjectionId']==PROJECTION and route['RemainingDelayMs']==DELAY
        assert route['TargetCell']==trial['Target']==8+2*s['Side']+s['Region']//2
        for row in original:
            if event:=row['Spike']:
                assert event['CellId']==cell and event['EventId'] not in saved
                saved[event['EventId']]=(name,event)
    assert len(saved)==64
    emitted=rows('events')
    assert len(emitted)==64 and all(x['original'] for x in emitted)
    assert {x['spike']['EventId']:(x['Name'],x['spike']) for x in emitted}==saved
    progress=dict.fromkeys(sources,0);admissions={};contacts={};seen=set();packets=0
    with (folder/'packets.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            p=json.loads(line);cell=p['Cell'];packets+=1
            assert p['StartingStep']==progress[cell] and p['CompletedStep']==min(STEPS,progress[cell]+partition)
            progress[cell]=p['CompletedStep']
            r=p['Receipt']
            assert r['PacketFingerprint']==p['Fingerprint'] and r['SourceCompletedStep']==progress[cell]
            assert r['SourceCompletedMs']==EPOCH+DT*progress[cell] and r['TargetSafeThroughMs']==EPOCH+DT*min(progress.values())+DELAY
            for event,delivery in zip(p['Events'],r['Deliveries'],strict=True):
                key=event['MessageId'];name,spike=saved[key]
                assert key==delivery['OriginalEventId'] and key not in seen and spike['CellId']==cell
                seen.add(key)
                assert p['StartingStep']<event['CompletedStep']<=p['CompletedStep']
                assert all(spike[k]==event[k] for k in ('Ordinal','CompletedStep','InitiatingClusterSize'))
                assert spike['TimeMs']==event['CrossingTimeMs']==delivery['SourceTimeMs']
                assert delivery['ScheduledArrivalMs']==spike['TimeMs']+DELAY
                assert delivery['TargetCell']==trials[name]['Target'] and delivery['ProjectionId']==PROJECTION
                assert contacts.setdefault(cell,delivery['ContactId'])==delivery['ContactId']
                assert delivery['DeliveryId'] not in admissions
                admissions[delivery['DeliveryId']]=(cell,delivery)
    assert packets==summary['packetCount']==7*math.ceil(STEPS/partition)
    assert set(progress.values())=={STEPS} and seen==set(saved) and len(set(contacts.values()))==len(contacts)==5
    delivered=rows('deliveries');learning=rows('contacts')
    assert len(delivered)==len(learning)==64 and {d['OriginalMessageId'] for d in delivered}==set(admissions)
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
    first={i:min(d['AppliedAtMs'] for d in delivered if d['ActualTargetIndex']==i) for i in peak}
    for k,t in enumerate(ticks,1):
        assert t['Tick']==k and t['TimeMs']==EPOCH+k*DT
        assert [q['Index'] for q in t['Targets']]==list(peak)
        for q in t['Targets']:
            i=q['Index']
            assert all(math.isfinite(q[key]) for key in ('Ampa','Nmda','VoltageMv','NetSynapticCurrent'))
            if t['TimeMs']<first[i]:assert q['Ampa']==q['Nmda']==0
            peak[i]=max(peak[i],q['Ampa'])
    assert min(peak.values())>0
    assert summary['QueuedEvents']==0 and summary['ReceivingContacts']==5 and summary['saved']==11192
    assert summary['Commands']==0 and summary['LiveBody'] is False
    assert summary['spikes']==summary['actual']==summary['admitted']==summary['learned']==64
    print(partition,packets,'packets, 64 original events applied, five contacts, four responsive targets.',flush=True)
    return dict(partition=partition,packets=packets,delivered=len(delivered),uniqueContacts=len(contacts),
                peakAmpa=peak,presynapticWeightChanges=weights,firstArrival=arrivals[0],lastArrival=arrivals[-1],
                receivingTicks=len(ticks),retainedOutgoing=summary['outCount'])

def analyse(pkg):
    results=[inspect(pkg,n) for n in [1,17]]
    matches={key:digest(pkg/('relay/batch-1/'+key+'.jsonl'))==digest(pkg/('relay/batch-17/'+key+'.jsonl'))
             for key in ['events','deliveries','contacts','targets']}
    passed=all(matches.values())
    write(pkg/'plantar-ingress.json',dict(results=results,byteMatches=matches,deliveryCriteriaPassed=passed,
        prescribedStress=True,liveBody=False,physiologicalTransferQualified=False,standingQualified=False))
    if not passed:raise RuntimeError('Inspect original two packet partitions. Preserve all events and bounds.')
    print('Both delivery orders retained identical source events, deliveries, contact updates and target observations.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':paired.check_tests})[a.stage](a.package.resolve())

"""Paired plantar and descending inputs to one isolated recurrent spinal population."""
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
import gzip

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='6b25aba9ea85166dd69378d6f616be44a72388a0'
FILES=[
    'Structures/_SharedRuntime/IsolatedProjectionObservation.cs',
    'Structures/_SharedRuntime/StructureEngine.cs',
    'tools/NativeMotorBridgeProbe/VestibularProjectionReceiver.cs',
    'tools/NativeMotorBridgeProbe/ReticulospinalCircuit.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/ReticulospinalMotorBranchTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/SharedSpinalInputTests.cs'
]
COUNTS=dict(v.profile(True,True)[0],VestibularConvergenceConnectionTests=19,PlantarIngressTests=15,
    MerkelFibreTests=18,PlantarImpulseTests=16,PlantarStressTests=16,SharedSpinalInputTests=13)
REVIEW='1D082ABE4825D28140D35C548117DF6114369C3781B72B0E5109F773CE7B6963'
INGRESS='3D17432B6AA670928407BF3A95838F3F6AAAC2D56D8F7D276B2A142BDF1C2D84'
PROJECTION=ingress.PROJECTION
HISTORIES=['cut-quiet','touch-quiet','cut-driven','touch-driven','touch-driven-split']
TOTAL=373
PEER_BASE='7b86696560b897cd0701a9a83829a1032aae4a28'
PEER_FILES=[
    'src/NRE.SimAvatar/AvatarPlantarImpulse.cs',
    'src/NRE.SimAvatar/AvatarPlantarStressInput.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NativeCanalMotorLoopTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NativePlantarFeedbackTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj',
    'tools/NativeMotorBridgeProbe/NativeActiveFeedbackStudy.cs',
    'tools/NativeMotorBridgeProbe/NativeArticulatedBody.cs',
    'tools/NativeMotorBridgeProbe/NativeCanalMotorLoop.cs',
    'tools/NativeMotorBridgeProbe/NativePlantarFeedback.cs',
    'tools/NativeMotorBridgeProbe/Program.cs',
    'tools/NativeMotorBridgeProbe/ReticulospinalCircuit.cs',
    'tools/NativeMotorBridgeProbe/VestibularProjectionReceiver.cs',
]
PEER_COUNTS=dict(COUNTS,NativePlantarFeedbackTests=16)
COST_BASE='4cf32c80bb58d5c590a9ddf93d0c877c454c77e5'
COST_FILES=[
    'UnityWorld/Assets/NRE/Runtime/ArticulatedTendonBridge.cs',
    'UnityWorld/Assets/NRE/Runtime/WorldController.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NativeFeedbackCostTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj',
    'tools/NativeMotorBridgeProbe/DescendingMotorPool.cs',
    'tools/NativeMotorBridgeProbe/NativeActiveFeedbackStudy.cs',
    'tools/NativeMotorBridgeProbe/NativeArticulatedBody.cs',
    'tools/NativeMotorBridgeProbe/NativeCanalMotorLoop.cs',
    'tools/NativeMotorBridgeProbe/NativeFeedbackCost.cs',
    'tools/NativeMotorBridgeProbe/NativeFeedbackKeepalive.cs',
    'tools/NativeMotorBridgeProbe/Program.cs',
    'tools/NativeMotorBridgeProbe/RecurrentMotorBodyConnection.cs',
    'tools/NativeMotorBridgeProbe/ReticulospinalCircuit.cs',
    'tools/NativeMotorBridgeProbe/VestibularConvergenceConnection.cs',
    'tools/NativeMotorBridgeProbe/VestibularProjectionReceiver.cs',
]
COST_COUNTS=dict(PEER_COUNTS,NativeFeedbackCostTests=7)
FAILED_PEER='plantar-peer-20261214-56aa59'
FAILED_MANIFEST='7CCF72E8A08FD06225F5A9F16D4057093516A0F9972548D02523C03D2C827ECE'
FAILED_REVIEW='81B59DCD8B2B7A5D376F8FA20F6C222BC0B93A7C4C23CB022B88B34F9679014C'

def check_failed_peer(pkg):
    review=pkg/'failed-review'
    original=pkg/'failed-peer'
    assert digest(review/'backup-manifest.json')==FAILED_REVIEW
    assert digest(original/'backup-manifest.json')==FAILED_MANIFEST
    r=read(review/'review.json')
    assert r['originalStatus']=='FAILED' and r['operatorReportedCompletion'] and r['passedCases']==389
    assert r['preservation']['manifestSha256']==FAILED_MANIFEST
    assert read(original/'window-status.json')['Status']=='FAILED'
    path=original/'plantar-peer/peer.jsonl.gz'
    assert digest(path)==r['preservation']['retainedPeerSha256']
    return path

def saved_peer(pkg):
    from analyse_plantar_peer import analyse_peer
    path=check_failed_peer(pkg)
    result=analyse_peer(path,PROJECTION)
    write(pkg/'saved-peer.json',dict(**result,originalSha256=digest(path),originalStatus='FAILED',modelRerun=False))

def specification(peer,cost):
    if cost:
        assert peer
        return COST_BASE,COST_FILES,COST_COUNTS,396,'feedback-cost-controls-'
    if peer:return PEER_BASE,PEER_FILES,PEER_COUNTS,389,'plantar-peer-'
    return BASE,FILES,COUNTS,TOTAL,'shared-spinal-'

def inventory(peer=False,cost=False):
    prior=h.COUNTS
    try:
        h.COUNTS=specification(peer,cost)[2]
        return h.inventory()
    finally:h.COUNTS=prior

def prepare(peer=False,cost=False):
    assert not h.git('status','--porcelain'),'Commit source first.'
    revision=h.git('rev-parse','HEAD')
    assert revision==h.git('rev-parse','origin/main')
    base,files,counts,total,prefix=specification(peer,cost)
    changed=h.git('diff','--name-only',base,revision,'--',*v.SCOPES).splitlines()
    assert sorted(changed)==sorted(files),changed
    tests=inventory(peer,cost)
    review=ROOT/'artifacts'/'recurrent-motor-20261204-2dd271-review'
    assert digest(review/'backup-manifest.json')==REVIEW
    route=ROOT/'artifacts'/'plantar-ingress-20261214-85ef65-review'
    assert digest(route/'backup-manifest.json')==INGRESS
    name=prefix+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=Path('D:/DNNE-build-work')/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    paired.archive_source(pkg,revision)
    paired.head.protected_copy(review,pkg/'review',['review.json','analysis.json'])
    paired.head.protected_copy(route,pkg/'route',['review.json','plantar-ingress.json'])
    if cost:
        paired.head.protected_copy(ROOT/'artifacts'/(FAILED_PEER+'-review'),pkg/'failed-review',['review.json'])
        paired.head.protected_copy(Path('D:/DNNE-build-work')/FAILED_PEER,pkg/'failed-peer',
            ['window-status.json','analyse.log','plantar-peer/peer.jsonl.gz','source/tools/analyse_plantar_peer.py'])
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'route.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=base,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,SharedSpinalStudy=True,Histories=HISTORIES,
        PlantarPeerStudy=peer,ExpectedPeerIntervals=22 if peer else 0,
        FeedbackCostControls=cost,PythonCostControls=8 if cost else 0,
        ExpectedTestCases=total,ExpectedTestMethods=tests,NewControls=7 if cost else 16 if peer else 13,
        ExistingControls=389 if cost else TOTAL if peer else TOTAL-13,
        TestFilter='|'.join('FullyQualifiedName~'+name for name in counts),
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg);print(pkg,flush=True)

def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    peer=cfg.get('PlantarPeerStudy',False)
    cost=cfg.get('FeedbackCostControls',False)
    base,files,counts,total,_=specification(peer,cost)
    assert cfg['NoLiveMonitoring'] and cfg['SharedSpinalStudy'] and cfg['BaseRevision']==base
    assert sorted(cfg['ChangedFiles'])==sorted(files) and cfg['ExpectedTestMethods']==inventory(peer,cost)
    assert cfg['ExpectedTestCases']==sum(counts.values())==total
    assert cfg.get('PythonCostControls',0)==(8 if cost else 0)
    if cost:check_failed_peer(pkg)
    assert cfg['Histories']==HISTORIES and cfg.get('ExpectedPeerIntervals',0)==(22 if peer else 0)
    assert digest(pkg/'review/backup-manifest.json')==REVIEW and read(pkg/'review/review.json')['originalReticularEvents']==527
    assert digest(pkg/'route/backup-manifest.json')==INGRESS and read(pkg/'route/plantar-ingress.json')['deliveryCriteriaPassed']
    tract=[c for p in read(pkg/'source/connectivity/dnne-connectivity.json') if p['source']=='SomaticAfferents'
           for c in p['connections'] if c['projectionType']=='cutaneous_reflex_afference']
    assert len(tract)==1 and tract[0]['target']=='SpinalCordMotor' and tract[0]['neurotransmitter']=='GLUTAMATE'
    assert tract[0]['synapseId']==PROJECTION
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Prior motor and touch reviews, spinal routes, frozen source changes and runtime preserved. No model or test executed by preflight.',flush=True)

def inspect(folder,name):
    # Consume to EOF so gzip integrity is checked on the original evidence too.
    with gzip.open(folder/(name+'-raw.json.gz'),'rb') as stream:
        size=0
        while block:=stream.read(1024*1024):size+=len(block)
    assert size>0
    with gzip.open(folder/(name+'.json.gz'),'rt',encoding='utf-8') as stream:
        trial=json.load(stream)
    touch=name.startswith('touch')
    driven='driven' in name
    group=1 if name.endswith('split') else 17
    assert (trial['touch'],trial['driven'],trial['group'],trial['BodyCommands'])==(touch,driven,group,0)
    spikes={}
    steps={'Left':0,'Right':0}
    for packet in trial['packets']:
        source=packet['Source'];side=source['Plantar']['Side']
        assert source['Plantar']['Region']=='HeelMedial' and source['EpochMs']==1000 and source['StepMs']==.25
        assert packet['StartingStep']==steps[side] and packet['CompletedStep']==min(200,steps[side]+group)
        steps[side]=packet['CompletedStep']
        for event in packet['Events']:
            key=event['MessageId']
            assert key not in spikes and event['Ordinal']==event['CompletedStep']==1
            assert 1000<event['CrossingTimeMs']<=1000.25
            spikes[key]=(source,event)
    assert all(k==200 for k in steps.values())
    assert len(spikes)==len(trial['admitted'])==(2 if touch else 0)
    result=trial['result']
    delivered={d['OriginalMessageId']:d for d in result['deliveries']}
    assert len(delivered)==len(result['deliveries'])
    learned={d['MessageId']:d for d in result['learned']}
    assert len(learned)==len(result['learned'])==len(spikes)
    routes={}
    for a in trial['admitted']:
        source,event=spikes[a['OriginalEventId']]
        target=8 if source['Plantar']['Side']=='Left' else 10
        d=delivered[a['DeliveryId']];l=learned[a['DeliveryId']]
        msg=json.loads(d['OriginalJson'])
        assert msg['SourceNeuronId']==source['NeuronId'] and msg['SourceInstanceKey']==source['InstanceKey']
        assert msg['ProjectionId']==a['ProjectionId']==PROJECTION
        assert a['SourceTimeMs']==event['CrossingTimeMs']==msg['TimestampMs']
        assert a['ScheduledArrivalMs']==a['SourceTimeMs']+2.5==d['ArrivalAtMs']==d['AppliedAtMs']==l['ProcessedMs']
        assert target==a['TargetCell']==d['ActualTargetIndex']==l['Target']
        assert a['ContactId']==d['ReceivingContactId']==l['ContactId']==msg['SynapseId']
        before={s['ContactId']:s for s in l['Before']}
        after={s['ContactId']:s for s in l['After']}
        key=l['ContactId']
        assert key in before and before.keys()==after.keys() and after[key]['Updates']==before[key]['Updates']+1
        assert all(v==after[k] for k,v in before.items() if k!=key)
        routes[target]=l['ProcessedMs']
    assert len(routes)==len(spikes)
    assert len(result['traces'])==len(result['SpinalSteps'])>0
    for i,row in enumerate(result['traces'],1):
        assert row['Tick']==i and row['TimeMs']==1000+.125*i
        assert [c['Index'] for c in row['Targets']]==[8,10]
        assert all(math.isfinite(c[k]) for c in row['Targets'] for k in ('Ampa','Nmda','VoltageMv','NetSynapticCurrent'))
    assert len(result['Motor'])==2
    motor_in=sum(c['Cell']['AdmittedEvents'] for c in result['Motor'])
    motor_arrived=sum(c['Cell']['DeliveredEvents'] for c in result['Motor'])
    assert all(not c['Faulted'] and not c['Cell']['Faulted'] for c in result['Motor'])
    if driven:assert motor_in>0
    timed={}
    for key in ('SpinalSteps','ReticularSteps'):
        canonical=[]
        for step in result[key]:
            decoded=json.loads(step)
            for e in decoded['OutboundSpikes']:
                assert uuid.UUID(e.pop('MessageId')).int
            canonical.append(decoded)
        timed[key]=[s['OutboundSpikes'] for s in canonical]
        result[key]=canonical
    for d in result['deliveries']:
        m=json.loads(d['OriginalJson'])
        assert m['MessageId']==d['OriginalMessageId'] and uuid.UUID(m['MessageId']).int
        if m['ProjectionId']!=PROJECTION:
            del m['MessageId'],d['OriginalMessageId']
        d['OriginalJson']=m
    timed['Motor']=[[(e['Ordinal'],e['FiredAtNeuralMs'],e['MessageId']) for e in c['Emissions']] for c in result['Motor']]
    counts={k:sum(map(len,v)) for k,v in timed.items()}
    summary=dict(plantarEvents=len(spikes),arrivalTimesMs=routes,totalSpinalDeliveries=len(delivered),
                 spinalOutbound=counts['SpinalSteps'],reticularOutbound=counts['ReticularSteps'],
                 admittedMotorEvents=motor_in,deliveredMotorEvents=motor_arrived,motorEmissions=counts['Motor'])
    print(name,summary,flush=True)
    return result,timed,summary

def analyse(pkg):
    folder=pkg/'shared-spinal'
    assert {p.name for p in folder.iterdir()}=={name+suffix for name in HISTORIES for suffix in ('.json.gz','-raw.json.gz')}
    observed={name:inspect(folder,name) for name in HISTORIES}
    assert observed['touch-driven']==observed['touch-driven-split']
    effects={}
    for drive in ('quiet','driven'):
        baseline,b_events,_=observed['cut-'+drive]
        active,a_events,info=observed['touch-'+drive]
        differences=[]
        for left,right in zip(baseline['traces'],active['traces'],strict=True):
            assert left['TimeMs']==right['TimeMs']
            for x,y in zip(left['Targets'],right['Targets'],strict=True):
                assert x['Index']==y['Index']
                if x!=y:
                    assert left['TimeMs']>=info['arrivalTimesMs'][x['Index']]
                    differences.append((left['TimeMs'],x['Index'],abs(x['VoltageMv']-y['VoltageMv']),abs(x['Ampa']-y['Ampa'])))
        effects[drive]=dict(firstTargetChangeMs=differences[0][0] if differences else None,
            peakVoltageDifferenceMv=max((d[2] for d in differences),default=0),
            peakAmpaDifference=max((d[3] for d in differences),default=0),
            changedTargets=sorted({d[1] for d in differences}),
            spinalOutboundChanged=a_events['SpinalSteps']!=b_events['SpinalSteps'],
            reticularOutboundChanged=a_events['ReticularSteps']!=b_events['ReticularSteps'],
            motorMembraneChanged=any(a['Cell']['MembraneState']!=b['Cell']['MembraneState']
                for a,b in zip(active['Motor'],baseline['Motor'],strict=True)),
            motorEmissionsChanged=a_events['Motor']!=b_events['Motor'])
        print(drive,'touch contribution',effects[drive],flush=True)
    write(pkg/'shared-spinal.json',dict(accountingPassed=True,partitionPreserved=True,
        histories={name:x[2] for name,x in observed.items()},effects=effects,
        prescribedStress=True,prescribedNucleus=True,liveWorld=False,standingQualified=False))
    if read(pkg/'configuration.json').get('PlantarPeerStudy'):
        from analyse_plantar_peer import analyse_peer
        write(pkg/'plantar-peer.json',analyse_peer(pkg/'plantar-peer/peer.jsonl.gz',PROJECTION))

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage in ('prepare','prepare-peer','prepare-cost'):prepare(a.stage!='prepare',a.stage=='prepare-cost')
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':paired.check_tests,'saved-peer':saved_peer})[a.stage](a.package.resolve())

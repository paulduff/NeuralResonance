"""Matched sensory step, two recorded Unity impact histories, no commands."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import gzip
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
import native_foot_load_study as load
import vestibular_convergence_study as v

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='0b737cca995a17cfceeb57496708780cac401df2'
INPUT=Path('D:/DNNE-build-work/foot-load-20261214-6f5d22')
MANIFEST='1E1A14326398E6048F9DFEC8AED6EE99B14BD642FEE0643423BBA964022E04F3'
REVIEW='B65E2F1A9371CCDD0C85ACF1F11202C6492713BCB0C3B4CFCED453D7B2F36E77'
ACTIVE=Path('D:/DNNE-build-work/active-vestibular-20261214-8f9390')
ACTIVE_MANIFEST='23011259DB423DA4B633CDCA7597BB0BD475D45B77201F3858D581E5871C11E5'
FILES=['tools/NativeMotorBridgeProbe/'+x+'.cs' for x in ('VestibularLoadReplay','Program','VestibularConvergenceConnection')]+[
    'tests/NeuralResonanceEngine.DNNE.Tests/VestibularConvergenceConnectionTests.cs',
    'Structures/_SharedRuntime/ConvergentAfferentIngress.cs','Structures/_SharedRuntime/ModelNeuron.cs']
COUNTS=dict(load.COUNTS,VestibularConvergenceConnectionTests=19)
SIGNAL=Path('D:/DNNE-build-work/native-feedback-signal-20261214-15951b')
SIGNAL_MANIFEST='EDA53760F1780E0E417C8CBABC86F5C265239975D24D4A265A090F3BA3F37844'
CASES={'sensory-8192':(8192,9),'sensory-16384':(16384,9),'drop':(8192,17),'half-step':(4096,34)}
TOL=1e-10
SENSITIVITY='Declared unit downward projection in nm per m/s^2 at each ear, zero offset. Diagnostic only.'
def selection():
    contacts=[]
    for idx,side in enumerate(('left','right')):
        cell=str(uuid.uuid5(uuid.NAMESPACE_URL,'urn:dnne:isolated-foot-load-down-v1:'+side))
        identity=dict(cellId=cell,instance='isolated-load-otolith-'+side,neuron='otolith-down-'+side)
        projection=dict(hairCellId=cell,parameterSource=SENSITIVITY,receptor='Otolith',canalNanometersPerRadianPerSecond=0,
            otolithNanometersPerMeterPerSecondSquared=dict(right=0,down=1,forward=0),offsetNanometers=0)
        contacts.append(dict(mount=dict(identity=identity,sensorId=side,projection=projection),targetCell=18+idx))
    return dict(version='native-active-mixed-vestibular-feedback-v1',parameterSource=SENSITIVITY,otoliths=contacts)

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
    # Allow only the two read-only method insertions inside the neuronal runtime.
    for path in FILES[-2:]:
        before=h.git('show',BASE+':'+path);after=h.git('show',revision+':'+path)
        lines=iter(after.splitlines())
        assert all(any(line==old for line in lines) for old in before.splitlines()),path
    review=ROOT/'artifacts'/(INPUT.name+'-review')
    assert digest(review/'backup-manifest.json')==REVIEW and digest(INPUT/'backup-manifest.json')==MANIFEST
    assert digest(load.OLD/'backup-manifest.json')==load.MANIFEST and digest(ACTIVE/'backup-manifest.json')==ACTIVE_MANIFEST
    name='vestibular-load-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=INPUT.parent/name;backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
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
    copy=load.head.protected_copy
    copy(review,pkg/'review',['review.json','foot-load.json'])
    copy(ACTIVE,pkg/'active',['window-status.json','analysis.json'])
    copy(load.OLD,pkg/'protocol',['inputs/sensory.json'])
    assert digest(SIGNAL/'backup-manifest.json')==SIGNAL_MANIFEST
    copy(SIGNAL,pkg/'reference',['window-status.json','saved-signal.json','sensory-8192-signal.jsonl.gz','sensory-16384-signal.jsonl.gz'])
    copy(load.OLD,pkg/'early',['native/'+k+'/'+f for k in list(CASES)[:2]
        for f in ('heads.jsonl','acknowledged.jsonl','initial.json','input.json')])
    receipts=['native/'+k+'/'+f for k in list(CASES)[2:] for f in ('heads.jsonl','acknowledged.jsonl','input.json','clock.json')]
    copy(INPUT,pkg/'saved',receipts+[k+'-samples.json' for k in list(CASES)[:2]]+['window-status.json','foot-load.json','drop-samples.json','half-step-samples.json'])
    for k in list(CASES)[:2]:shutil.copytree(pkg/'early/native'/k,pkg/'saved/native'/k)
    shutil.copyfile(pkg/'protocol/inputs/sensory.json',pkg/'saved/native/sensory.json')
    write(pkg/'saved/native/otoliths.json',selection())
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'observation-change.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,VestibularLoadStudy=True,VestibularFeedbackStudy=True,ActiveVestibularStudy=True,
        ExpectedTestCases=319,ExpectedTestMethods=inventory(),NewControls=2,ExistingControls=317,
        TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),Cases=list(CASES),PacketSteps=512,
        ExpectedSensorySteps=1851392,ThroughNominalMs=[45,45,85,85],HeldDisplacementToleranceNm=TOL,
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg);print(pkg,flush=True)

def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['VestibularLoadStudy'] and cfg['BaseRevision']==BASE and sorted(cfg['ChangedFiles'])==sorted(FILES)
    assert cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedTestCases']==sum(COUNTS.values())==319
    assert cfg['Cases']==list(CASES) and cfg['HeldDisplacementToleranceNm']==TOL and cfg['PacketSteps']==512
    assert cfg['ExpectedSensorySteps']==sum(4*n*(through-1) for n,through in CASES.values())==1851392
    for directory,sha in [('active',ACTIVE_MANIFEST),('protocol',load.MANIFEST),('review',REVIEW),('saved',MANIFEST)]:
        assert digest(pkg/directory/'backup-manifest.json')==sha
    assert digest(pkg/'reference/backup-manifest.json')==SIGNAL_MANIFEST and read(pkg/'reference/window-status.json')['SignalReviewPassed']
    for case in read(pkg/'reference/saved-signal.json')['cases']:
        assert digest(pkg/'reference'/case['trace'])==case['sha256']
    assert read(pkg/'review/review.json')['nativeContactVerified'] and read(pkg/'saved/foot-load.json')['checksPassed']
    assert read(pkg/'active/window-status.json')['PassedTests']==293 and read(pkg/'active/analysis.json')['activeMixedCells']==4
    assert read(pkg/'saved/native/otoliths.json')==selection()
    assert digest(pkg/'saved/native/sensory.json')==digest(pkg/'protocol/inputs/sensory.json')
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Reported head captures, actual cell protocol, explicit projections and numerical dependencies preserved. No model or test executed by preflight.',flush=True)

def rows(path):
    with gzip.open(path,'rt',encoding='utf-8') as stream:
        for line in stream:yield json.loads(line)

def observed(s):
    state=s['Neuronal'];site=s['Site']
    labels=state['StateLabels'];bath=state['PerilymphMv']
    keys=['hairMv','axon/'+site['CableNodeId']+'/potentialMv','p00/calyxMv']
    return [state['Values'][labels.index(k)]-bath for k in keys]+[state['Ledgers'][state['LedgerLabels'].index('metOutwardChargeFc')]]

def analyse_case(pkg,name):
    data=pkg/'replay'/name
    initial=read(data/'initial.json');final=read(data/'final.json')
    motion=read(pkg/'saved'/(name+'-samples.json'))
    n,through=CASES[name];total=n*(through-1)
    dt=initial['Clock']['PhysicsStepMs'];epoch=initial['SourceEpochMs']
    assert initial['Name']==final['Name']==name and initial['Steps']==n and initial['Through']==through
    assert initial['SourceStepMs']==dt/n and epoch==1000+dt and initial['ReceiverStepMs']==.125
    assert not final['LiveBrainAccessed'] and not final['MotorCommandsIssued'] and final['PrescribedFromSavedMotion']
    sources={s['Source']['CellId']:s for s in initial['Sources']}
    assert len(sources)==4 and [s['Source']['CellId'] for s in final['Sources']]==list(sources)
    mounts={c['mount']['identity']['cellId']:c for c in selection()['otoliths']}
    assert set(mounts)=={k for k,s in sources.items() if not s['IsCanal']}
    expected={};traces={};events={};contacts={};last={}
    for k,s in sources.items():
        assert s['Source']['EpochMs']==epoch and s['Site']['ThresholdMv']==0 and s['Source']['StepMs']==dt/n
        assert s['Neuronal']['CompletedSteps']==s['CompletedSteps']==s['AcknowledgedSteps']==0
        assert s['Source']['SessionId']==initial['Clock']['SessionId']
        route,=s['Contacts'];contacts[k]=route
        assert route['RemainingDelayMs']==.25 and route['ReleaseQuanta']==1 and route['ReuptakeRate']==8
        if k in mounts:
            assert route['TargetCell']==mounts[k]['targetCell'] and s['Sensor']==mounts[k]['mount']['sensorId']
            # Existing mechanics use a one-pole filter driven by the previous
            # measured vector. The previous *filtered* value feeds the cell.
            g=[r['head'][s['Sensor']]['rightDownForwardMps2'][1] for r in motion[1:through+1]]
            alpha=-math.expm1(-dt/80);state=g[0];expected[k]=[]
            for value in g[:-1]:
                expected[k].append(state)
                state+=(value-state)*alpha
        else:assert route['TargetCell']==17 and s['Sensor']=='right'
        last[k]=observed(s);events[k]=[]
        traces[k]=dict(sensor=s['Sensor'],canal=s['IsCanal'],steps=0,first=last[k],low=list(last[k]),high=list(last[k]),
            bundleLowNm=None,bundleHighNm=None,maximumProjectionErrorNm=0,firstPostContactBundleNm=None)
    unloaded=name.startswith('sensory-')
    first=next((r['step'] for r in motion if max(r['footNewtons'])>0),None)
    assert (first is None)==unloaded and (unloaded or first<through)
    reference=rows(pkg/'reference'/(name+'-signal.jsonl.gz')) if unloaded else None
    exact=0
    for k,i,time,nm,hair,axon,up,calyx,charge in rows(data/'sensory.jsonl.gz'):
        a=traces[k];values=[hair,axon,calyx,charge]
        assert all(map(math.isfinite,[time,nm,*values])) and i==a['steps']+1 and time==epoch+i*initial['SourceStepMs']
        assert up is (last[k][1]<0<=axon)
        if up:events[k].append(i)
        interval=(i-1)//n
        if k in expected:
            err=abs(nm-expected[k][interval])
            a['maximumProjectionErrorNm']=max(err,a['maximumProjectionErrorNm'])
            assert err<=TOL,(k,i,nm,expected[k][interval])
        if reference is not None and k not in expected:
            assert [k,i,time,nm,hair,axon,up]==next(reference),(name,k,i)
            exact+=1
        if first is not None and i==first*n+1:a['firstPostContactBundleNm']=nm
        if i==1:a['bundleLowNm']=a['bundleHighNm']=nm
        a['bundleLowNm']=min(nm,a['bundleLowNm']);a['bundleHighNm']=max(nm,a['bundleHighNm'])
        a['low']=list(map(min,a['low'],values));a['high']=list(map(max,a['high'],values))
        a['steps']=i;last[k]=values
    if reference is not None:
        assert next(reference,None) is None and exact==2*total
        print(name,exact,'original canal trace rows preserved exactly.',flush=True)
    for s in final['Sources']:
        k=s['Source']['CellId'];a=traces[k]
        assert s['Source']==sources[k]['Source'] and s['Fingerprint']==sources[k]['Fingerprint']
        assert s['Neuronal']['CompletedSteps']==s['CompletedSteps']==s['AcknowledgedSteps']==a['steps']==total
        assert s['Neuronal']['Failure'] is None and s['Events']==len(events[k]) and observed(s)==last[k]
        a.update(last=last[k],brackets=events[k],marginToZeroMv=-a['high'][1])
        print(name,k,'axon mV',a['low'][1],a['high'][1],'events',len(events[k]),flush=True)
    sequence=ticks=outgoing=0;received=set();scheduled={};targets={};ordinal=Counter()
    for row in rows(data/'receiver.jsonl.gz'):
        sequence+=1;frame=row['Frame']
        assert frame['Sequence']==sequence and frame['Sha256']==load.head.sha(frame['CanonicalJson'])
        c=json.loads(frame['CanonicalJson']);physical=2+(sequence-1)*512//n
        assert row['PhysicalStep']==physical and c['ObservedHeadThroughMs']==1000+physical*dt
        assert c['ReceiverTimePolicy']=='ObservedHeadEndpoint' and c['Failure'] is None and c['Fingerprint']==initial['Fingerprint']
        assert len(c['Packets'])==len(c['Admissions'])==4
        for k,p,a in zip(sources,c['Packets'],c['Admissions'],strict=True):
            assert p['Source']==sources[k]['Source'] and p['StartingStep']==(sequence-1)*512
            assert p['CompletedStep']==a['SourceCompletedStep']==sequence*512
            assert p['Fingerprint']==a['PacketFingerprint'] and p['EndMs']==a['SourceCompletedMs']==epoch+sequence*512*dt/n
            for e,d in zip(p['Events'],a['Deliveries'],strict=True):
                ordinal[k]+=1
                assert e['Ordinal']==ordinal[k] and e['CompletedStep']==events[k][ordinal[k]-1]
                assert d['OriginalEventId']==e['MessageId'] and d['ScheduledArrivalMs']==e['CrossingTimeMs']+.25
                assert d['ProjectionId']==contacts[k]['ProjectionId'] and d['TargetCell']==contacts[k]['TargetCell']
                assert d['DeliveryId'] not in scheduled
                scheduled[d['DeliveryId']]=d
        for raw,reading in zip(c['ReceiverStepJson'],row['Targets'],strict=True):
            tick=json.loads(raw);ticks+=1
            assert reading['Tick']==tick['Ack']['Tick']==ticks and reading['TimeMs']==epoch+.125*ticks<=c['ObservedHeadThroughMs']
            outgoing+=len(tick['OutboundSpikes'])
            assert [r['Index'] for r in reading['Targets']]==[17,18,19]
            for r in reading['Targets']:
                idx=r['Index'];v0=r['VoltageMv']
                assert all(math.isfinite(r[key]) for key in ('VoltageMv','NetSynapticCurrent','Ampa','Nmda'))
                t=targets.setdefault(idx,dict(neuron=r['NeuronId'],minimumMv=v0,maximumMv=v0,peakAmpa=0,peakNmda=0))
                assert t['neuron']==r['NeuronId']
                t.update(minimumMv=min(t['minimumMv'],v0),maximumMv=max(t['maximumMv'],v0),
                         peakAmpa=max(t['peakAmpa'],r['Ampa']),peakNmda=max(t['peakNmda'],r['Nmda']))
        assert ticks==c['ReceiverTicks'] and c['ReceiverThroughMs']==epoch+.125*ticks
        for d in c['ActualDeliveries']:
            key=d['OriginalMessageId'];a=scheduled[key]
            assert key not in received and d['ReceivingContactId']==a['ContactId'] and d['ActualTargetIndex']==a['TargetCell']
            assert d['ArrivalAtMs']==a['ScheduledArrivalMs']<=d['AppliedAtMs']<=c['ReceiverThroughMs']
            received.add(key)
    assert sequence==final['Frames']==total//512 and ticks==final['Ticks']>0
    assert epoch+ticks*.125==final['ReceiverThroughMs']<=1000+through*dt<epoch+(ticks+1)*.125
    assert all(ordinal[k]==len(events[k]) for k in sources)
    assert received=={key for key,a in scheduled.items() if a['ScheduledArrivalMs']<=final['ReceiverThroughMs']}
    return dict(name=name,neuralStepMs=dt/n,sourceEpochMs=epoch,lastPhysicalMs=through*dt,firstContactMs=None if unloaded else first*dt,exactOriginalTraceRows=exact,
        sensorySteps=total*4,sources=traces,recordedFrames=sequence,receiverTicks=ticks,targets=targets,contactsArrived=len(received),
        scheduledAfterLastTick=len(scheduled)-len(received),outgoingMessages=outgoing,sourceEvents=sum(ordinal.values()))

def analyse(pkg):
    assert read(pkg/'analysis.json')['passedCases']==319
    cases=[read(pkg/(k+'-summary.json')) for k in CASES]
    assert [c['name'] for c in cases]==list(CASES)
    assert cases[2]['neuralStepMs']==cases[3]['neuralStepMs'] and cases[2]['lastPhysicalMs']==cases[3]['lastPhysicalMs']
    assert cases[0]['lastPhysicalMs']==cases[1]['lastPhysicalMs'] and cases[0]['neuralStepMs']==2*cases[1]['neuralStepMs']
    assert sum(c['exactOriginalTraceRows'] for c in cases)==393216
    assert all(c['sources'].keys()==cases[0]['sources'].keys() for c in cases) and sum(c['sensorySteps'] for c in cases)==1851392
    write(pkg/'load-analysis.json',dict(cases=cases,columns=['hairMv','axonMv','calyxP00Mv','outwardMetChargeFc'],
        accountingPassed=True,samePhysicalInitialTime=True,differentPassiveIntervals=True,independentNeuronalAccuracyQualified=False,
        physiologicalFiringQualified=False,standingQualified=False))
    for c in cases:print(c['name'],'events',c['sourceEvents'],'arrivals',c['contactsArrived'],'outgoing messages',c['outgoingMessages'],flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    elif a.stage.startswith('analyse-'):
        k=a.stage[8:];assert k in CASES
        write(a.package/(k+'-summary.json'),analyse_case(a.package,k))
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':v.check_tests})[a.stage](a.package.resolve())

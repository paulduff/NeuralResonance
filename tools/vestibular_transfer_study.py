"""Replay the reviewed half-step displacements and measure local currents without an electrode."""
import argparse
import gzip
import hashlib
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
import afferent_current_study as prev
import plantar_observation_study as paired
import vestibular_convergence_study as v

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='53f22e01cf36915be9b7291fab4d9347670f7fa9'
FILES=[
    "src/NRE.SimAvatar/AvatarVestibularAfferentDynamics.cs",
    "tests/NeuralResonanceEngine.DNNE.Tests/VestibularAfferentDynamicsTests.cs",
    "tools/NativeMotorBridgeProbe/Program.cs",
    "tools/NativeMotorBridgeProbe/VestibularTransferStudy.cs"
]
COUNTS=dict(prev.COUNTS,VestibularAfferentDynamicsTests=20)
INPUT,MANIFEST,REVIEW=prev.INPUT,prev.MANIFEST,prev.REVIEW
CURRENT_REVIEW='E55EC8317612CD55361C31E740C05EE9BB216D0FAC6AE6E7924286FE256CF056'
CURRENT_MANIFEST='6C9385718BB4F4DB936C3D61AA192359040E951D122BD110BEA006F6C2824D76'
STEPS=4096*33
ROWS=4*STEPS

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
    current=ROOT/'artifacts'/'afferent-current-20261214-59dd02-review'
    assert digest(current/'backup-manifest.json')==CURRENT_REVIEW
    name='vestibular-transfer-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=INPUT.parent/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    paired.archive_source(pkg,revision)
    paired.head.protected_copy(review,pkg/'review',['review.json','load-analysis.json'])
    paired.head.protected_copy(current,pkg/'current-review',['review.json','current-analysis.json'])
    paired.head.protected_copy(INPUT,pkg/'input',['protocol/inputs/sensory.json','replay/half-step/initial.json',
        'replay/half-step/final.json','replay/half-step/sensory.jsonl.gz','half-step-summary.json',
        'load-analysis.json','window-status.json'])
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'probe.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,VestibularTransferStudy=True,ExpectedCases=4,ExpectedSensorySteps=ROWS,
        ExpectedTestCases=139,ExpectedTestMethods=tests,NewControls=5,ExistingControls=134,
        TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg);print(pkg,flush=True)

def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['VestibularTransferStudy'] and cfg['BaseRevision']==BASE
    assert sorted(cfg['ChangedFiles'])==sorted(FILES) and cfg['ExpectedTestMethods']==inventory()
    assert cfg['ExpectedTestCases']==sum(COUNTS.values())==139 and cfg['ExpectedCases']==4 and cfg['ExpectedSensorySteps']==ROWS
    assert digest(pkg/'review/backup-manifest.json')==REVIEW and digest(pkg/'input/backup-manifest.json')==MANIFEST
    assert read(pkg/'input/window-status.json')['SavedReplayAccountingPassed']
    assert read(pkg/'review/load-analysis.json')==read(pkg/'input/load-analysis.json')
    assert digest(pkg/'current-review/backup-manifest.json')==CURRENT_REVIEW
    assert read(pkg/'current-review/current-analysis.json')['selectivePa']==[100,400]
    assert read(pkg/'current-review/review.json')['preservation']['manifestSha256']==CURRENT_MANIFEST
    initial=read(pkg/'input/replay/half-step/initial.json')
    summary=read(pkg/'input/half-step-summary.json')
    assert initial['Steps']==4096 and initial['Through']==34 and len(initial['Sources'])==4
    assert summary['firstContactMs']==28*initial['Clock']['PhysicsStepMs'] and summary['sensorySteps']==ROWS
    p=read(pkg/'input/protocol/inputs/sensory.json')
    assert p['activationPolicy']=='EndpointHold' and p['observationNode']=='node2-000' and p['thresholdMv']==0
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Saved displacement, original neuronal states, current controls, source and dependencies verified. No model or test run by preflight.',flush=True)

def accumulate(group,ms,metrics):
    for key,x in metrics.items():
        assert math.isfinite(x), (key,ms,x)
        if key not in group:
            group[key]=dict(first=x,low=x,high=x,lowMs=ms,highMs=ms)
        d=group[key]
        if x<d['low']:d.update(low=x,lowMs=ms)
        if x>d['high']:d.update(high=x,highMs=ms)
        d['last']=x

def analyse(pkg):
    data=pkg/'input/replay/half-step'
    start=read(data/'initial.json')
    original=read(data/'final.json')
    finish=read(pkg/'transfer/final.json')
    protocol=read(pkg/'input/protocol/inputs/sensory.json')
    limits=protocol['ledgerResidualBounds']
    assert finish['Rows']==ROWS and finish['PacketsSent']==finish['MotorCommands']==0
    sources={s['Source']['CellId']:s for s in start['Sources']}
    replay={s['Id']:s for s in finish['Sources']}
    assert len(sources)==len(finish['Sources'])==len(original['Sources'])==4
    assert list(sources)==[s['Source']['CellId'] for s in original['Sources']] and set(replay)==set(sources)
    report={}
    for s in original['Sources']:
        k=s['Source']['CellId']
        assert s['Source']==sources[k]['Source'] and s['Site']==sources[k]['Site']
        n=replay[k]['Neuronal']
        assert n==s['Neuronal'] and n['PerilymphMv']==0 and n['Failure'] is None,k
        assert n['CompletedSteps']==s['AcknowledgedSteps']==replay[k]['Steps']==STEPS
        assert n['MaximumChargeResidualFc']<=limits['chargeFc'] and n['MaximumIonResidualAttomoles']<=limits['ionAttomoles']
        assert n['MaximumCableChargeResidualFc']<=limits['cableChargeFc'] and n['MaximumInterfaceChargeResidualFc']<=limits['interfaceChargeFc']
        o=replay[k]['Observer']
        assert o['Site']==s['Site'] and o['Fingerprint']==s['Source']['ObservationFingerprint'] and o['CellId']==k
        assert o['SessionId']==s['Source']['SessionId'] and o['ObservedThroughStep']==STEPS and o['EndpointEvaluations']==2*STEPS
        assert o['Failure'] is None and o['EventCount']==s['Events']==0
        report[k]=dict(sensor=s['Sensor'],canal=s['IsCanal'],neuron=s['Source']['NeuronId'],steps=0,events=0,
                       before={},contactInterval={},after={},allSteps={})

    f=protocol['fixture']
    hp=f['sensory']['hairParameters']
    denom=hp['specificCapacitancePfPerSquareMicrometer']*hp['cleftFacingAreaSquareMicrometers']
    fractions={p['id']:p['hairCleftPf']/denom for p in f['sensory']['topology']['compartments']}
    assert set(fractions)=={'p00','p01'} and all(abs(a-.5)<1e-15 for a in fractions.values())
    terminal,=[t for t in f['cableTopology']['terminals'] if t['id']=='calyx']
    assert terminal['nodeId']=='unmyelinated-000' and terminal['conductanceNs']>0
    eca=13*math.log(1.3/.001)
    errors={}
    def check(key,actual,expected):
        err=abs(actual-expected)
        assert math.isfinite(expected) and err<=1e-10+1e-12*abs(expected),(key,actual,expected)
        errors[key]=max(errors.get(key,0),err)

    hashes={k:hashlib.sha256() for k in sources if sources[k]['IsCanal']}
    assert len(hashes)==2 and all(sources[k]['Sensor']=='right' for k in hashes)
    assert sorted(s['Sensor'] for s in sources.values() if not s['IsCanal'])==['left','right']
    epoch,dt=start['SourceEpochMs'],start['SourceStepMs']
    count=0
    with gzip.open(data/'sensory.jsonl.gz','rt',encoding='utf-8-sig') as raw, \
         gzip.open(pkg/'transfer/transfer.jsonl.gz','rt',encoding='utf-8') as measured:
        for old,new in zip(raw,measured,strict=True):
            k,i,time,nm,hair,axon,up,calyx,charge=json.loads(old)
            q=json.loads(new)
            r=report[k]
            assert q.pop('Id')==k and q['CompletedSteps']==i==r['steps']+1 and q['TimeMs']==time==epoch+i*dt
            assert q['BundleDisplacementNanometers']==nm and q['HairMv']==hair and q['AxonMv']==axon
            assert q['MetChargeFc']==charge and q['Event'] is False and up is False
            assert [m['Id'] for m in q['Patches']]==['p00','p01'] and q['Patches'][0]['CalyxMv']==calyx
            if k in hashes:
                hashes[k].update(json.dumps(q,separators=(',',':'),allow_nan=False).encode()+b'\n')
            scaled=nm/1000+.2
            prob=1/((1+math.exp(-4.05*(scaled-.39)))*(1+math.exp(-14.5*(scaled-.25))))
            check('metPa',q['MetCurrentPa'],hp['metMaximumNs']*prob*(hair-hp['metReversalMv']-hp['endolymphPotentialMv']))
            check('axialPa',q['CalyxToCablePa'],terminal['conductanceNs']*(calyx-q['CableEntryMv']))
            metrics=dict(bundleNm=nm,hairMv=hair,axonMv=axon,entryMv=q['CableEntryMv'],axialPa=q['CalyxToCablePa'],
                         metInwardPa=-q['MetCurrentPa'],calciumInwardPa=0.)
            for m in q['Patches']:
                p=m['Id']
                v=hair-m['CleftMv']
                gate=m['Gate']
                assert 0<=gate<=1 and m['PotassiumMm']>0
                check('localMv',m['HairMembraneVoltageMv'],v)
                check('gatePerMs',m['CalciumPerMs'],(1/(1+math.exp(-(v+44)/5.8))-gate)/.6)
                check('calciumPa',m['CalciumPa'],(v-eca)*gate*hp['calciumMaximumNs']*fractions[p])
                metrics['calciumInwardPa']-=m['CalciumPa']
                metrics[p+'/localMv']=v
                for key in ('CalyxMv','CleftMv','Gate','PotassiumMm','CalciumPa'):
                    metrics[p+'/'+key]=m[key]
            # Interval 1 precedes the source epoch. The first nonzero foot
            # load is sampled at the END of physical interval 28.
            part='before' if i<=26*4096 else ('contactInterval' if i<=27*4096 else 'after')
            accumulate(r[part],time-1000,metrics)
            accumulate(r['allSteps'],time-1000,metrics)
            r['steps']=i
            count+=1
            if count%65536==0:print('Checked',count,'/',ROWS,flush=True)
    assert count==ROWS and all(r['steps']==STEPS for r in report.values())
    checksum={k:v.hexdigest() for k,v in hashes.items()}
    assert len(set(checksum.values()))==1,'Different responses to duplicated right canal input.'
    write(pkg/'transfer-analysis.json',dict(steps=count,sources=report,endpointMaxAbsoluteErrors=errors,
        rightCanalTraceSha256=checksum,accountingPassed=True,originalFinalStatesExact=True,
        firstContactMs=read(pkg/'input/half-step-summary.json')['firstContactMs'],
        releaseAssessed=False,independentTrajectoryQualified=False,naturalFiringQualified=False,standingQualified=False))
    for r in report.values():
        a=r['allSteps']
        print(r['neuron'],'inward calcium pA',a['calciumInwardPa']['low'],a['calciumInwardPa']['high'],
              'axial pA',a['axialPa']['low'],a['axialPa']['high'],'remote mV peak',a['axonMv']['high'],flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':paired.check_tests})[a.stage](a.package.resolve())

"""Isolated proximal current with the preserved coupled nerve and a remote observer."""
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

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='fe30c17535399abcafd425501a348804d5126e74'
FILES=[
    "src/NRE.SimAvatar/AvatarVestibularAfferentDynamics.cs",
    "src/NRE.SimAvatar/AvatarAfferentEventObserver.cs",
    "tests/NeuralResonanceEngine.DNNE.Tests/VestibularAfferentDynamicsTests.cs",
    "tests/NeuralResonanceEngine.DNNE.Tests/AfferentCurrentTests.cs",
    "tools/NativeMotorBridgeProbe/Program.cs",
    "tools/NativeMotorBridgeProbe/AfferentCurrentStudy.cs",
    "tools/NativeMotorBridgeProbe/NativeActiveCanalSource.cs"
]
COUNTS=dict(AfferentEventObserverTests=20,VestibularAfferentDynamicsTests=15,VestibularAfferentMembraneTests=16,
    VestibularAfferentCableTests=10,VestibularCleftAfferentTests=8,AfferentCurrentTests=12,
    CanalAfferentInputTests=25,OtolithAfferentInputTests=20,CanalAfferentMidpointTests=8)
INPUT=Path('D:/DNNE-build-work/vestibular-load-20261214-9e7771')
MANIFEST='11DB58B39A8623EFAF4CE4FFAC7D212FFE92262E653AA01B9EAF71A9F1D4C1B5'
REVIEW='1E4CD2F03A49CB87CFCD9D429A63A0B2E03F0BEBA28ACE88E21595E8EB1BB695'

def schedule(original):
    cases=[]
    for pa in (0,100,400,1600):
        for scale in (1,2):
            for block in (False,True):
                name=f'i{pa}-s{scale}-'+('blocked' if block else 'active')
                ident=lambda prefix:str(uuid.uuid5(uuid.NAMESPACE_URL,'urn:dnne:isolated-electrode:'+prefix+name))
                cases.append(dict(Name=name,Scale=scale,Pa=pa,Block=block,Session=ident('trial:'),Cell=ident('nerve:')))
    return dict(Cases=cases,EpochMs=original['SourceEpochMs'],ReferenceStepMs=original['SourceStepMs'])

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
    name='afferent-current-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=INPUT.parent/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    paired.archive_source(pkg,revision)
    paired.head.protected_copy(review,pkg/'review',['review.json','load-analysis.json'])
    paired.head.protected_copy(INPUT,pkg/'input',['protocol/inputs/sensory.json','replay/drop/initial.json',
        'load-analysis.json','window-status.json'])
    write(pkg/'schedule.json',schedule(read(pkg/'input/replay/drop/initial.json')))
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'probe.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*v.SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,AfferentCurrentStudy=True,ExpectedCases=16,ExpectedSensorySteps=122880,
        ExpectedTestCases=134,ExpectedTestMethods=tests,NewControls=12,ExistingControls=122,
        TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg);print(pkg,flush=True)

def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['AfferentCurrentStudy'] and cfg['BaseRevision']==BASE
    assert sorted(cfg['ChangedFiles'])==sorted(FILES) and cfg['ExpectedTestMethods']==inventory()
    assert cfg['ExpectedTestCases']==sum(COUNTS.values())==134 and cfg['ExpectedCases']==16
    assert digest(pkg/'review/backup-manifest.json')==REVIEW and digest(pkg/'input/backup-manifest.json')==MANIFEST
    assert read(pkg/'input/window-status.json')['SavedReplayAccountingPassed']
    assert read(pkg/'review/load-analysis.json')==read(pkg/'input/load-analysis.json')
    assert read(pkg/'schedule.json')==schedule(read(pkg/'input/replay/drop/initial.json'))
    p=read(pkg/'input/protocol/inputs/sensory.json')
    assert p['activationPolicy']=='EndpointHold' and p['observationNode']=='node2-000' and p['thresholdMv']==0
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    print('Saved resting state, cable, remote observation, source and dependencies verified. No model or test run by preflight.',flush=True)

def analyse(pkg):
    schedule_data=read(pkg/'schedule.json')
    prior=read(pkg/'input/replay/drop/initial.json')['Sources'][0]['Neuronal']
    p=read(pkg/'input/protocol/inputs/sensory.json')
    nodes={n['id']:n for n in p['fixture']['cableTopology']['nodes']}
    limits=p['ledgerResidualBounds']
    results={};count=0
    for case in schedule_data['Cases']:
        name=case['Name'];folder=pkg/'current'/name
        initial=read(folder/'initial.json');end=read(folder/'final.json')
        start=initial['Initial'];stop=end['Final'];scale=case['Scale']
        dt=schedule_data['ReferenceStepMs']/scale;epoch=schedule_data['EpochMs']
        assert case==initial['Case'] and initial['Pulse']==dict(NodeId='heminode-000',FirstStep=512*scale,
            EndExclusive=1536*scale,InwardPa=case['Pa'])
        assert start['SessionId']==stop['SessionId']==case['Session'] and start['CellId']==stop['CellId']==case['Cell']
        assert start['InitialStateFingerprint']==prior['InitialStateFingerprint']
        assert start['Values']==prior['Values'] and start['StateLabels']==prior['StateLabels']
        assert start['Settings']==dict(prior['Settings'],StepMs=dt)
        assert start['LedgerLabels']==prior['LedgerLabels']+['test-electrode/heminode-000/inwardChargeFc']
        assert start['Fingerprint']==stop['Fingerprint'] and start['EpochMs']==epoch
        assert initial['Site']['CableNodeId']=='node2-000' and initial['Site']['ThresholdMv']==0
        assert not stop['Failure'] and not end['Observer']['Failure'] and end['PacketsSent']==end['MotorCommands']==0
        assert stop['MaximumChargeResidualFc']<=limits['chargeFc'] and stop['MaximumIonResidualAttomoles']<=limits['ionAttomoles']
        assert stop['MaximumCableChargeResidualFc']<=limits['cableChargeFc'] and stop['MaximumInterfaceChargeResidualFc']<=limits['interfaceChargeFc']
        ids=[n['Id'] for n in initial['Nodes']]
        assert ids==sorted(nodes)
        for n in initial['Nodes']:
            expected=nodes[n['Id']]['membrane']['sodiumMaximumNsPerSquareMicrometer']
            assert n['Membrane']['SodiumMaximumNsPerSquareMicrometer']==(0 if case['Block'] else expected)
        ix=ids.index('node2-000')
        volts=lambda state:[state['Values'][state['StateLabels'].index('axon/'+k+'/potentialMv')]-state['PerilymphMv'] for k in ids]
        prev=volts(start);maximum=prev[:];events=[];peak=-math.inf
        with (folder/'samples.jsonl').open(encoding='utf8') as stream:
            for step,row in enumerate(map(json.loads,stream),1):
                assert row['CompletedSteps']==step and row['TimeMs']==epoch+dt*step
                expected=max(0,min(step,1536*scale)-512*scale)*dt*case['Pa']
                assert abs(expected-row['ChargeFc'])<=1e-9
                v=row['VoltageMv'];interval=row['Interval']
                assert len(v)==len(ids) and all(map(math.isfinite,v))
                assert interval['StartMs']==epoch+dt*(step-1) and interval['EndMs']==row['TimeMs']
                assert interval['StartMv']==prev[ix] and interval['EndMv']==v[ix]
                event=row['Event'];assert (event is not None)==(prev[ix]<0<=v[ix])
                if event:
                    t=event['Crossing']['TimeMs']
                    assert interval['StartMs']<=t<=interval['EndMs'] and event['Ordinal']==len(events)+1
                    assert event['CompletedStep']==step and event['CableNodeId']==ids[ix] and event['CellId']==case['Cell']
                    assert abs(event['Crossing']['ResidualMv'])<=1e-8
                    events.append(t-epoch)
                if step>=1536*scale:peak=max(peak,v[ix])
                maximum=list(map(max,maximum,v));prev=v
        assert step==5120*scale==stop['CompletedSteps']==end['Observer']['ObservedThroughStep']
        assert len(events)==end['Observer']['EventCount'] and prev==volts(stop)
        count+=step
        results[name]=dict(peakMv=dict(zip(ids,maximum)),remotePeakMv=maximum[ix],postPulsePeakMv=peak,
             crossingsMs=events,finalRemoteMv=prev[ix],chargeFc=stop['Ledgers'][-1],maxCableResidualFc=stop['MaximumCableChargeResidualFc'])
        print(name,'remote peak mV',maximum[ix],'observed crossings',events,flush=True)
    assert count==122880
    selective=[]
    for pa in (100,400,1600):
        def at(scale,key):return results[f'i{pa}-s{scale}-'+key]['crossingsMs']
        if all(at(k,'active') and not at(k,'blocked') and not results[f'i0-s{k}-active']['crossingsMs']
               and not results[f'i0-s{k}-blocked']['crossingsMs'] for k in (1,2)) and len(at(1,'active'))==len(at(2,'active')):
            selective.append(pa)
    write(pkg/'current-analysis.json',dict(cases=results,steps=count,accountingPassed=True,selectiveCrossingObserved=bool(selective),
        selectivePa=selective,naturalFiringQualified=False,standingQualified=False))
    print('Remote crossing with sodium present only, at both steps (pA):',selective,flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':paired.check_tests})[a.stage](a.package.resolve())

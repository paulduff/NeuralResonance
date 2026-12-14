"""Freeze the shared vestibular source or its extension to the recurrent circuit."""
import json
import math
import argparse
from collections import Counter
from datetime import datetime,timezone
import importlib.util
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
h=module('vestibular_connection_helpers',ROOT/'tools/native_avatar_tendon_study.py')
epoch=module('vestibular_connection_runtime',ROOT/'tools/fresh_motor_epoch_study.py')
read,write,digest=h.read,h.write,h.digest
BASE='dd7ec7a'
COUNTS=dict(OtolithAfferentInputTests=20,CanalAfferentInputTests=25,ClockedVestibularMechanicsTests=16,
    VestibularBundleInputTests=25,SkullKinematicsTests=12,AfferentEventObserverTests=20,ObservedAfferentIngressTests=20)
COUNTS.update(VestibularConvergenceConnectionTests=17,ConvergentAfferentIngressTests=14,
    CanalConvergenceConnectionTests=12,CanalObservedHeadBoundaryTests=6,CanalNucleusProjectionTests=3,
    VestibularProjectionOutboxTests=11,VestibularProjectionReceiverTests=11,ReticulospinalCircuitTests=16,
    ReticulospinalMotorBranchTests=13,NativeCanalMotorLoopTests=7,NativeFeedbackSetupTests=7,NativeFeedbackKeepaliveTests=6)
TOTAL=261
FEEDBACK_BASE='7545766b1f236be275dd6fcada775238a7bceff6'
FEEDBACK_TESTS=14
ACTIVE_BASE='ac9b5730d5420c3b6393cdd425f92b0c11946cf5'
ACTIVE_TESTS=18
ACTIVE_FILES=[
    'tools/NativeMotorBridgeProbe/NativeActiveCanalSource.cs',
    'tools/NativeMotorBridgeProbe/NativeActiveVestibularInputs.cs',
    'tools/NativeMotorBridgeProbe/NativeActiveFeedbackStudy.cs',
    'tools/NativeMotorBridgeProbe/Program.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj',
    'tests/NeuralResonanceEngine.DNNE.Tests/ActiveVestibularInputsTests.cs']
FEEDBACK_FILES=[
    'tools/NativeMotorBridgeProbe/CanalConvergenceConnection.cs',
    'tools/NativeMotorBridgeProbe/VestibularConvergenceConnection.cs',
    'tools/NativeMotorBridgeProbe/CanalNucleusProjection.cs',
    'tools/NativeMotorBridgeProbe/NativeCanalMotorLoop.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NativeCanalMotorLoopTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/VestibularFeedbackTests.cs']
SCOPES=['src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','connectivity','tools/NativeMotorBridgeProbe','tests']
EXPECTED=[
    'tools/NativeMotorBridgeProbe/CanalConvergenceConnection.cs',
    'tools/NativeMotorBridgeProbe/VestibularConvergenceConnection.cs',
    'tools/NativeMotorBridgeProbe/OwnedVestibularAfferentSource.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj',
    'tests/NeuralResonanceEngine.DNNE.Tests/VestibularConvergenceConnectionTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/References/OriginalCanalConvergenceReference.cs']
ORIGINAL='tools/NativeMotorBridgeProbe/CanalConvergenceConnection.cs'
REFERENCE='tests/NeuralResonanceEngine.DNNE.Tests/References/OriginalCanalConvergenceReference.cs'
ORIGINAL_SHA='C74F642AFEF10841DD3978812D4B04BA0D148CDE8A4C2A92723F83B458074D03'

def reference_source(original,revision):
    header=original[:original.index('internal enum CanalReceiverTimePolicy')]
    body=original[original.index('// Owns actual peripheral'):].replace('CanalConvergenceConnection','OriginalCanalConvergenceReference')
    return header+'// Frozen '+revision+' '+ORIGINAL+'\n// SHA256 '+ORIGINAL_SHA+'; class-name-only adaptation, shared original record declarations.\n'+body


def profile(feedback,active):
    counts=dict(COUNTS)
    if feedback:counts['VestibularFeedbackTests']=FEEDBACK_TESTS
    if active:
        assert feedback
        counts['ActiveVestibularInputsTests']=ACTIVE_TESTS
        return counts,ACTIVE_FILES,ACTIVE_TESTS
    return counts,FEEDBACK_FILES if feedback else EXPECTED,FEEDBACK_TESTS if feedback else 17

def inventory(feedback=False,active=False):
    prior=h.COUNTS
    try:
        h.COUNTS=profile(feedback,active)[0]
        return h.inventory()
    finally:h.COUNTS=prior

def prepare(feedback=False,active=False):
    assert not h.git('status','--porcelain'),'Commit a clean candidate first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    reference_base=h.git('rev-parse',BASE)
    counts,expected,added=profile(feedback,active)
    base=ACTIVE_BASE if active else FEEDBACK_BASE if feedback else reference_base
    changed=h.git('diff','--name-only',base,revision,'--',*SCOPES).splitlines()
    assert sorted(changed)==sorted(expected),changed
    if active:
        # The active profile may only add the new source link to the project.
        test=ACTIVE_FILES[-2]
        prior=subprocess.check_output(['git','show',base+':'+test],cwd=ROOT).decode()
        current=subprocess.check_output(['git','show',revision+':'+test],cwd=ROOT).decode()
        extra=[line for line in current.splitlines(keepends=True) if 'NativeActiveVestibularInputs.cs' in line]
        assert len(extra)==1 and current.replace(extra[0],'')==prior
    elif feedback:
        # The only edit in the legacy rig exposes the original inputs and fresh canal factory.
        test=FEEDBACK_FILES[-2]
        prior=subprocess.check_output(['git','show',base+':'+test],cwd=ROOT).decode()
        actual=subprocess.check_output(['git','show',revision+':'+test],cwd=ROOT).decode()
        assert prior[prior.index('    [Fact]'):]==actual[actual.index('    [Fact]'):]
    name=('active-vestibular-' if active else 'vestibular-feedback-' if feedback else 'vestibular-convergence-')+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    package=Path('D:/DNNE-build-work')/name;backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not package.exists() and not backup.exists();package.mkdir()
    subprocess.run(['git','archive','--format=zip','--output='+str(package/'source.zip'),revision],cwd=ROOT,check=True)
    with ZipFile(package/'source.zip') as archive:
        for entry in archive.infolist():
            path=PurePosixPath(entry.filename);assert not path.is_absolute() and '..' not in path.parts and ':' not in entry.filename and '\\' not in entry.filename
            assert ((entry.external_attr>>16)&0o170000)!=0o120000
            target=package/'source'/path
            if entry.is_dir():target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream:stream.write(archive.read(entry))
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    original=subprocess.check_output(['git','show',reference_base+':'+ORIGINAL],cwd=ROOT)
    (package/'original-canal-owner.cs').write_bytes(original)
    assert digest(package/'original-canal-owner.cs')==ORIGINAL_SHA
    assert reference_source(original.decode('utf-8-sig'),reference_base)==(package/'source'/REFERENCE).read_text(encoding='utf-8-sig')
    write(package/'source-declaration.json',dict(baseRevision=base,candidateRevision=revision,changedFiles=changed,
        originalBiologicalKernelsUnchanged=True,originalNativeBodyUnchanged=True,existingTestMethodsUnchanged=True,
        sharedReceivingOwner=True,originalCanalReferencePreserved=True,pendingCaptureAccessed=False,
        modelParameters=('Loaded original hair/cleft/calyx/cable with explicit diagnostic projections. The native selector is compiled only.'
            if active else 'Original neuronal kernels; passive analytic crossing controls and diagnostic otolith gains; no anatomical calibration or native mixed selection.')))
    (package/'owner-change.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--',*SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=base,ReferenceRevision=reference_base,
        VestibularConvergenceStudy=True,VestibularFeedbackStudy=feedback,ActiveVestibularStudy=active,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=sum(counts.values()),ExpectedClassCounts=counts,
        ExpectedTestMethods=inventory(feedback,active),TestFilter='|'.join('FullyQualifiedName~'+c for c in counts),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        NewControls=added,ExistingControls=sum(counts.values())-added,NativeUnityExecuted=False,PhysiologicalCalibrationQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json');assert cfg['VestibularConvergenceStudy'] and cfg['NoLiveMonitoring']
    feedback=cfg.get('VestibularFeedbackStudy',False)
    active=cfg.get('ActiveVestibularStudy',False)
    counts,expected,added=profile(feedback,active)
    assert cfg['ExpectedTestCases']==sum(counts.values()) and cfg['ExpectedClassCounts']==counts
    assert cfg['ExpectedTestMethods']==inventory(feedback,active)
    assert cfg['TestFilter']=='|'.join('FullyQualifiedName~'+c for c in counts)
    assert (cfg['NewControls'],cfg['ExistingControls'])==(added,sum(counts.values())-added)
    if active:assert cfg['BaseRevision']==ACTIVE_BASE
    elif feedback:assert cfg['BaseRevision']==FEEDBACK_BASE
    for entry in cfg['PackageFiles']:assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    d=read(package/'source-declaration.json')
    assert d['candidateRevision']==cfg['Revision'] and d['baseRevision']==cfg['BaseRevision'] and sorted(d['changedFiles'])==sorted(expected)
    assert all(d[k] for k in ('originalBiologicalKernelsUnchanged','originalNativeBodyUnchanged','existingTestMethodsUnchanged','sharedReceivingOwner','originalCanalReferencePreserved'))
    assert not d['pendingCaptureAccessed']
    assert digest(package/'original-canal-owner.cs')==ORIGINAL_SHA
    original=(package/'original-canal-owner.cs').read_text(encoding='utf-8-sig')
    assert reference_source(original,cfg.get('ReferenceRevision',cfg['BaseRevision']))==(package/'source'/REFERENCE).read_text(encoding='utf-8-sig')
    print('Original biological kernels, canal reference and declared shared-owner changes preserved; runtime verified. No model/test or pending capture accessed by preflight.',flush=True)

def check_feedback(package):
    summaries=[]
    for count in (16,32):
        for mode in ('quiet','crossing'):
            path=package/'mixed-evidence'/f'feedback-{count}-{mode}.jsonl'
            rows=[json.loads(line) for line in path.read_text('utf-8-sig').splitlines()]
            chunks=count//4
            assert len(rows)==chunks*3 and len(set(r['Sha256'] for r in rows))==len(rows)
            targets=None
            for i,r in enumerate(rows):
                assert r['Sequence']==i+1 and r['PhysicsStep']==2+i//chunks
                assert r['IntervalComplete']==((i+1)%chunks==0)
                assert 32.42<=r['HeldDisplacementNanometers']<=32.44
                assert r['CompletedThroughMs']<=r['HeadThroughMs']
                packets={p['TargetInstance']:p for p in r['Packets']}
                receipts={v['TargetInstance']:v for v in r['Receipts']}
                if targets is None:targets=set(packets)
                assert len(packets)==len(r['Packets'])==len(receipts)==len(r['Receipts'])==2
                assert set(packets)==set(receipts)==targets
                for target,p in packets.items():
                    v=receipts[target]
                    assert (v['PacketSha256'],v['SourceFrameSha256'],v['SourceSequence'],v['AcceptedEvents'])==(
                        p['Sha256'],r['Original'],i+1,p['EventCount'])
                assert len(r['Arrived'])<=len(r['Observed'])<=int(mode=='crossing')
                if i:
                    for key in ('Observed','Arrived'):
                        prior=rows[i-1][key]
                        assert r[key][:len(prior)]==prior
            assert len(rows[-1]['Observed'])==int(mode=='crossing')
            assert rows[-1]['Arrived']==[t+.25 for t in rows[-1]['Observed']]
            summaries.append(dict(steps=count,control=mode,frames=len(rows),recipientReceipts=2*len(rows),
                sourceCrossings=rows[-1]['Observed'],contactDeliveries=rows[-1]['Arrived'],
                projectedEvents=sum(p['EventCount'] for r in rows for p in r['Packets']),sha256=digest(path)))
    return summaries

def check_active(package):
    root=package/'active-evidence'
    cases={'supported':9.81,'free':0,'roll-positive':-4.905,'roll-negative':4.905,'translation':-2}
    assert {p.name for p in root.iterdir()}=={name+'.json' for name in (*cases,'mixed')}
    saved=read(package/'source/tests/NeuralResonanceEngine.DNNE.Tests/Fixtures/NativeActiveCanalSource.json')
    protocol=saved['protocol']
    summaries=[]
    for name,expected in cases.items():
        path=root/(name+'.json')
        case=read(path)
        assert case['Motion']==name and case['DirectStateIdentical'] and not case['PhysiologicalCalibrationQualified']
        start=case['Initial'];state=case['Final'];zero=case['Zero'];site=case['Site']
        assert site['ThresholdMv']==protocol['thresholdMv'] and site['CableNodeId']==protocol['observationNode']
        assert start['Values']==saved['originalInitial']['neuronal']['values']==state['InitialValues']==zero['InitialValues']
        assert start['CompletedSteps']==0 and state['CompletedSteps']==zero['CompletedSteps']==256
        assert start['Fingerprint']==state['Fingerprint']==zero['Fingerprint']
        assert state['Failure'] is None and zero['Failure'] is None
        assert abs(case['HeldNm']-expected)<=1e-12
        assert state['MostRecentHeldInput']['BundleDisplacementNanometers']==case['HeldNm']
        assert zero['MostRecentHeldInput']['BundleDisplacementNanometers']==0
        rows=case['Intervals'];label='axon/'+site['CableNodeId']+'/potentialMv'
        k=state['StateLabels'].index(label);j=state['LedgerLabels'].index('metOutwardChargeFc')
        t=start['EpochMs'];v=start['Values'][k]-start['PerilymphMv'];crossed=[];observed=[v]
        assert len(rows)==256
        for i,interval in enumerate(rows,1):
            assert interval['StartMs']==t<interval['EndMs'] and interval['StartMv']==v
            t=interval['EndMs'];v=interval['EndMv'];assert math.isfinite(v)
            if observed[-1]<site['ThresholdMv']<=v:crossed.append(i)
            observed.append(v)
        assert state['TimeMs']==t and v==state['Values'][k]-state['PerilymphMv']
        assert case['Packet']['CompletedStep']==256 and [e['CompletedStep'] for e in case['Packet']['Events']]==crossed
        delta=state['Ledgers'][j]-zero['Ledgers'][j]
        assert math.isfinite(delta) and (not expected or delta!=0)
        summaries.append(dict(motion=name,heldNm=case['HeldNm'],chargeDifferenceFc=delta,
            observedNode=label,maximumObservedMv=max(observed),minimumObservedMv=min(observed),
            thresholdMv=site['ThresholdMv'],events=len(crossed),sha256=digest(path)))
    mixed=read(root/'mixed.json')
    assert mixed['PrescribedPeer'] and not mixed['NativeUnityExecuted'] and mixed['CompletedIntervals']==1
    cells=mixed['Sources'];assert len(cells)==len({c['CellId'] for c in cells})==4
    assert all(c['State']['CellId']==c['CellId'] and c['State']['CompletedSteps']==256 and c['State']['Failure'] is None for c in cells)
    assert sorted(c['Routes'][0]['TargetCell'] for c in cells)==[17,17,18,19]
    return dict(physicalControls=summaries,activeMixedCells=4,activeMixedSteps=1024,peerIntervals=1,
                measuredGravityPhysiologyQualified=False,unityPlayerExecuted=False)

def check_tests(package):
    cfg=read(package/'configuration.json');ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'}
    tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)};counts=Counter()
    results=tree.findall('.//t:UnitTestResult',ns)
    for row in results:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];counts[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(results)==cfg['ExpectedTestCases'] and dict(counts)==cfg['ExpectedTestMethods']
    if cfg.get('VestibularFeedbackStudy',False):
        summaries=check_feedback(package)
        active=cfg.get('ActiveVestibularStudy',False)
        details=check_active(package) if active else {}
        if active:
            for case in details['physicalControls']:
                print(case['motion'],'held nm',case['heldNm'],'MET charge difference fC',case['chargeDifferenceFc'],
                      'highest sampled mV',case['maximumObservedMv'],'events',case['events'],flush=True)
        write(package/'analysis.json',dict(completed=True,passedCases=len(results),newControls=cfg['NewControls'],
            existingRegressions=cfg['ExistingControls'],prescribedPeer=True,passiveSensoryControls=True,mixedCases=summaries,**details,
            originalCanalEquivalenceCases=6,directProjectionCases=4,componentOwnershipPassed=True,
            nativeUnityExecuted=False,physiologicalCalibrationQualified=False,independentCoupledAccuracyQualified=False,
            liveBrainAuthorityQualified=False,standingQualified=False))
        print(f'{len(results)} component cases, 72 mixed frames and 144 actual recipient receipts reconciled. Prescribed head motion only.',flush=True)
        return
    write(package/'analysis.json',dict(completed=True,passedCases=TOTAL,newMixedControls=17,existingRegressions=244,originalCanalEquivalenceCases=6,
        componentOwnershipPassed=True,physiologicalCalibrationQualified=False,independentCoupledAccuracyQualified=False,
        actualNativeGravityIntegrationQualified=False,liveBrainAuthorityQualified=False,standingQualified=False))
    print('All 261 component cases passed, including six exact original-canal comparisons. Mixed source contact delivery is separate from physiological firing, native coupling and standing.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','prepare-feedback','prepare-active','preflight','runtime','check-tests']);p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage.startswith('prepare'):prepare(a.stage!='prepare',a.stage=='prepare-active')
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[a.stage](a.package.resolve())

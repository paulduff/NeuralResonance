"""Freeze original recurrent motor-to-muscle connection; no pending study access."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
import re
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path); result=importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result
h=module('recurrent_package_helpers',ROOT/'tools/native_avatar_tendon_study.py')
epoch=module('recurrent_runtime_helpers',ROOT/'tools/fresh_motor_epoch_study.py')
COUNTS=dict(epoch.COUNTS,ReticulospinalCircuitTests=16,ReticulospinalMotorBranchTests=13,
    SharedMotorAnatomyTests=9,VestibularProjectionOutboxTests=11,VestibularProjectionReceiverTests=11,RoutingFanOutTests=4)
COUNTS.update(RecurrentMotorBodyConnectionTests=9,ClosedLoopMotorScheduleTests=14,CausalMotorPlantTests=27,DynamicMuscleTests=16)
h.COUNTS=COUNTS
read,write,digest=h.read,h.write,h.digest
TOTAL=285
BASE='2304c86'

def inventory():
    result={}
    for cls,count in COUNTS.items():
        code=(ROOT/'tests/NeuralResonanceEngine.DNNE.Tests'/f'{cls}.cs').read_text(encoding='utf-8-sig')
        # Allow comments between xUnit attributes and after InlineData. Keep the
        # declared method multiplicity fixed; discovery omissions must fail.
        code=re.sub(r'(?m)^\s*//[^\n]*|(?<=\])\s*//[^\n]*','',code)
        methods=re.findall(r'((?:\s*\[[^\n]+\])+\s*)public\s+(?:async\s+)?(?:void|Task)\s+(\w+)\(',code)
        found={name:(1 if '[Fact]' in attrs else attrs.count('[InlineData(')) for attrs,name in methods if '[Fact]' in attrs or '[Theory]' in attrs}
        assert sum(found.values())==count and all(found.values()),(cls,found)
        result.update({'NeuralResonanceEngine.DNNE.Tests.'+cls+'.'+name:n for name,n in found.items()})
    return result

def prepare():
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD'); assert revision==h.git('rev-parse','origin/main'),'Push first.'
    base=h.git('rev-parse',BASE)
    assert not h.git('diff','--name-only',base,revision,'--','src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','connectivity')
    changes=h.git('diff','--name-only',base,revision,'--','tools/NativeMotorBridgeProbe','tests').splitlines()
    expected=['tests/NeuralResonanceEngine.DNNE.Tests/'+name for name in
        ('NeuralResonanceEngine.DNNE.Tests.csproj','ReticulospinalMotorBranchTests.cs','RecurrentMotorBodyConnectionTests.cs')]+[
        'tools/NativeMotorBridgeProbe/DescendingMotorPool.cs','tools/NativeMotorBridgeProbe/RecurrentMotorBodyConnection.cs']
    assert sorted(changes)==sorted(expected),changes
    fixture='tests/NeuralResonanceEngine.DNNE.Tests/ReticulospinalMotorBranchTests.cs'
    original=h.git('show',base+':'+fixture)
    visible=original.replace('private static ReticulospinalMotorBranch Branch()','internal static ReticulospinalMotorBranch Branch()').replace('private sealed class Fixture : IDisposable','internal sealed class Fixture : IDisposable')
    assert visible==h.git('show',revision+':'+fixture),'Only fixture visibility may change.'
    methods=inventory(); assert sum(methods.values())==TOTAL
    name='recurrent-body-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    package=Path('D:/DNNE-build-work')/name; backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not package.exists() and not backup.exists(); package.mkdir()
    subprocess.run(['git','archive','--format=zip','--output='+str(package/'source.zip'),revision],cwd=ROOT,check=True)
    with ZipFile(package/'source.zip') as archive:
        for entry in archive.infolist():
            path=PurePosixPath(entry.filename)
            assert not path.is_absolute() and '..' not in path.parts and ':' not in entry.filename and '\\' not in entry.filename
            assert ((entry.external_attr>>16)&0o170000)!=0o120000
            target=package/'source'/path
            if entry.is_dir(): target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream: stream.write(archive.read(entry))
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    reviews=[]
    for name in ('recurrent-motor-20261204-2dd271-review','routed-finer-20261204-9daba5-review'):
        source=ROOT/'artifacts'/name; protected=Path('D:/DNNE-desktop-runs/UnityWorld')/name
        manifest=read(source/'backup-manifest.json'); assert digest(source/'backup-manifest.json')==digest(protected/'backup-manifest.json')
        for entry in manifest['Files']:
            assert digest(source/entry['Path'])==digest(protected/entry['Path'])==entry['Sha256']
        target=package/'completed-reviews'/name;shutil.copytree(source,target)
        reviews.append(dict(name=name,files=len(manifest['Files']),manifestSha256=digest(source/'backup-manifest.json')))
    write(package/'source-declaration.json',dict(baseRevision=base,candidateRevision=revision,changedOwnerAndTestFiles=changes,
        biologicalKernelsChanged=False,existingFixtureVisibilityChanged=True,existingTestLogicChanged=False,
        liveHostSelected=False,pendingRunsAccessed=False,completedReviews=reviews))
    (package/'owner-change.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--','tools/NativeMotorBridgeProbe','tests'],cwd=ROOT))
    dotnet=Path(shutil.which('dotnet')); python=Path(sys.executable)
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=base,RecurrentMotorBodyStudy=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=methods,TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        UpstreamInputsPrescribed=True,ReferenceMotorUnitsPerMuscle=1,NativeUnityExecuted=False,LiveBrainAccessed=False,OldSavesLoaded=False,
        IndependentCoupledAccuracyQualified=False,PhysiologicalFiringQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json')
    assert cfg['RecurrentMotorBodyStudy'] and cfg['NoLiveMonitoring'] and cfg['UpstreamInputsPrescribed']
    assert cfg['ReferenceMotorUnitsPerMuscle']==1
    assert cfg['ExpectedTestCases']==TOTAL and cfg['ExpectedClassCounts']==COUNTS and cfg['ExpectedTestMethods']==inventory()
    for key in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert cfg[key] is False,key
    for entry in cfg['PackageFiles']: assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'): assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    declaration=read(package/'source-declaration.json')
    assert declaration['candidateRevision']==cfg['Revision'] and declaration['baseRevision']==cfg['BaseRevision']
    assert declaration['existingFixtureVisibilityChanged']
    assert not any(declaration[k] for k in ('biologicalKernelsChanged','existingTestLogicChanged','liveHostSelected','pendingRunsAccessed'))
    print('Original neuronal/muscle equations, declared owner changes, completed reviews and dependencies preserved; no model/test executed by preflight.',flush=True)

def branch_checks(package):
    preflight(package); cfg=read(package/'configuration.json'); epoch.runtime(package)
    ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'}
    tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)}
    rows=tree.findall('.//t:UnitTestResult',ns); actual=Counter()
    for row in rows:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']]; actual[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(rows)==TOTAL and dict(actual)==cfg['ExpectedTestMethods']
    partition=read(package/'partition-evidence/comparison.json')
    assert all(partition[k] for k in ('ReticularEqual','SpinalEqual','CanonicalDeliveriesEqual','CanonicalWaitingEqual','OriginalIdentifiersVerifiedWithinEachExecution'))
    assert partition['NumericalTolerance']==0
    evidence=package/'recurrent-motor-evidence'
    expected={'two-recipient-release.json','body-receipt-barrier.json','raw-recurrent-source.json','actual-recurrent-motor.json'}
    assert {p.name for p in evidence.glob('*.json')}==expected
    active=read(evidence/'actual-recurrent-motor.json'); source=json.loads(active['WithBranch']['CanonicalJson'])
    total=0
    for transfer in source['Transfers']:
        original=transfer['Original']; projection=transfer['Projection']
        import hashlib
        def text_hash(value): return hashlib.sha256(value.encode()).hexdigest().upper()
        assert text_hash(original['CanonicalJson'])==original['Sha256']==projection['SourceFrameSha256']
        events={e['MessageId']:e for step in json.loads(original['CanonicalJson'])['ReceiverStepJson'] for e in json.loads(step)['OutboundSpikes']}
        assert len(projection['Packets'])==len(transfer['Receipts'])
        for packet in projection['Packets']:
            assert text_hash(packet['CanonicalJson'])==packet['Sha256']
            rows=json.loads(packet['CanonicalJson'])['Events']; assert len(rows)==packet['EventCount']
            for row in rows:
                event=json.loads(row['OriginalEventJson']); assert events[event['MessageId']]==event
                routed=json.loads(row['RoutedEventJson'])
                for k in ('SourceNeuronId','TargetNeuronId','SourceInstanceKey','SynapseId','TimestampMs','Neurotransmitter','VesicleQuanta','ReuptakeRate'):
                    assert routed[k]==event[k],k
            if packet['TargetInstance']=='isolated-recurrent-motor-pool': total+=len(rows)
    assert total==active['OriginalReticularEvents'] and total>0
    assert sum(c['Cell']['AdmittedEvents'] for c in active['MotorState']['Cells'])==total
    assert sum(c['Cell']['DeliveredEvents'] for c in active['MotorState']['Cells'])>0
    for key in ('PhysiologicalFiringQualified','LiveBrainAuthorityQualified','StandingAssessed'): assert active[key] is False
    write(package/'branch-analysis.json',dict(completed=True,componentChecksPassed=True,passedCases=TOTAL,newBranchCases=13,
        originalReticularEvents=total,observedMotorEmissions=active['MotorEmissions'],originalRecurrentPartitionPreserved=True,
        upstreamInputsPrescribed=True,independentCoupledAccuracyQualified=False,physiologicalFiringQualified=False,standingQualified=False))
    print(f'All {TOTAL} component/regression cases passed; {total} original recurrent events accounted into actual motor contacts. Motor firing and standing require separate assessment.',flush=True)

def check_tests(package):
    import gzip
    import hashlib
    branch_checks(package)
    evidence=package/'recurrent-body-evidence';summary=read(evidence/'comparison.json')
    assert {p.name for p in evidence.iterdir()}=={'comparison.json','quiet.jsonl.gz','driven.jsonl.gz','driven-retry.jsonl.gz'}
    assert summary['RetryPhysiologyExact'] and summary['ObservedNeuronalMuscleResponse']
    assert summary['UpstreamInputPrescribed'] and summary['ReferenceMotorUnitsPerMuscle']==1
    for key in ('NativeUnityExecuted','IndependentCoupledAccuracyQualified','PhysiologicalRecruitmentQualified','StandingQualified'): assert summary[key] is False
    results=[]
    def hash_text(text): return hashlib.sha256(text.encode()).hexdigest().upper()
    for name,key in [('quiet','Quiet'),('driven','Driven'),('driven-retry','Retry')]:
        expected=summary[key];original={e['MessageId']:e for c in expected['Cells'] for e in c['Emissions']}
        published={};delivered={};sequence=0;physical=0;last=None;final=None;batches=0;actual_receipts=0
        with gzip.open(evidence/(name+'.jsonl.gz'),'rt',encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line)
                if 'Final' in row:
                    assert final is None;final=row['Final'];continue
                assert final is None and row['Sequence']==sequence+1;sequence+=1
                assert hash_text(row['CanonicalJson'])==row['Sha256'];frame=json.loads(row['CanonicalJson'])
                assert frame['Failure'] is None and frame['Input']['CompletedThroughMs']<=1000+(physical+1)*.125
                outputs=[]
                for motor in frame['MotorFrames']:
                    assert hash_text(motor['CanonicalJson'])==motor['Sha256']
                    native=json.loads(motor['CanonicalJson']);assert native['MotorBatches']==motor['MotorBatches']
                    known={e['MessageId']:e for c in native['Cells'] for e in c['Emissions']}
                    for batch in motor['MotorBatches']:
                        outputs.append(batch);batches+=1
                        for spike in batch['Spikes']:
                            identifier=spike['MessageId'];assert identifier not in published
                            event=known[identifier];assert event==original[identifier]
                            for field in ('MessageId','Ordinal','FiredAtNeuralMs','SourceNeuronId','ProjectionId','SourceSynapseId'): assert spike[field]==event[field],field
                            assert batch['SourceInstanceKey']==event['SourceInstanceKey']
                            assert not spike['IsSyntheticBackground'] and not spike['IsFeedback']
                            published[identifier]=spike
                assert len(outputs)==len(frame['BodyReceipts'])
                for batch,receipt in zip(outputs,frame['BodyReceipts']):
                    assert receipt['Original']==batch;actual_receipts+=1
                    for field in ('Version','SessionId','SourceInstanceKey','AnatomyFingerprint','Sequence'): assert receipt['Actual'][field]==batch[field]
                    assert len(receipt['Actual']['BatchSha256'])==64
                assert row['ClosedStep']==frame['ClosedStep'] and row['Outcome']==frame['Outcome'] and row['MoreKnownWork']==frame['MoreKnownWork']
                closed=row['ClosedStep']
                if closed is None:
                    assert row['MoreKnownWork'];continue
                physical+=1;assert not row['MoreKnownWork'] and row['Outcome']==2
                assert closed['Before']['PhysicsStep']==physical-1 and closed['After']['PhysicsStep']==physical
                assert closed['Before']['PhysicalTimeMs']==(physical-1)*.125 and closed['After']['PhysicalTimeMs']==physical*.125
                if last is not None:
                    assert closed['Before']==last['After']
                    for tension in closed['Effort']['Tensions']: assert tension['AxialNewtons']==last['Muscles'][tension['MuscleId']]['Forces']['TendonAxialForceNewtons']
                for arrival in closed['Arrivals']:
                    identifier=arrival['MessageId'];assert identifier in published and identifier not in delivered
                    event=original[identifier]
                    for field in ('MessageId','Ordinal','FiredAtNeuralMs','SourceInstanceKey','SourceNeuronId','ProjectionId','SourceSynapseId'): assert arrival[field]==event[field]
                    assert arrival['ArrivalAtBodyMs']==event['FiredAtNeuralMs']-1000+2.0625
                    assert closed['Before']['PhysicalTimeMs']<arrival['ArrivalAtBodyMs']<=closed['After']['PhysicalTimeMs']
                    delivered[identifier]=arrival
                assert frame['Body']['CompletedPhysicsStep']==physical and frame['Body']['DeliveredEvents']==len(delivered)
                assert sum(u['Arrivals'] for m in closed['Muscles'].values() for u in m['Units'])==len(delivered)
                last=closed
        assert final==expected and physical==320 and sequence==expected['PublishedFrames']
        assert published.keys()==original.keys()
        assert {e['MessageId'] for e in original.values() if e['FiredAtNeuralMs']-1000+2.0625<=40}==delivered.keys()
        assert list(delivered.values())==expected['Arrivals']
        results.append(dict(name=name,frames=sequence,physicalSteps=physical,originalMotorEmissions=len(original),
            originalBatches=batches,actualBodyReceipts=actual_receipts,arrivals=len(delivered),maximumActivation=expected['MaximumActivation'],
            maximumActiveForceNewtons=expected['MaximumActiveForce'],angles=expected['Angles'],speeds=expected['Speeds']))
    write(package/'analysis.json',dict(completed=True,componentChecksPassed=True,passedCases=TOTAL,newConnectionCases=9,
        originalEventAndBodyAccountingPassed=True,retryPhysiologyExact=True,observedNeuronalMuscleResponse=True,cases=results,
        upstreamInputPrescribed=True,referenceMotorUnitsPerMuscle=1,nativeUnityExecuted=False,
        independentCoupledAccuracyQualified=False,physiologicalRecruitmentQualified=False,standingQualified=False))
    print('Three original neuronal/muscle/analytic-body cases reconciled. Native body feedback, physiology and standing remain separate.',flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must remain enabled.')
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','preflight','runtime','check-tests']);parser.add_argument('package',nargs='?',type=Path);args=parser.parse_args()
    if args.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[args.stage](args.package.resolve())

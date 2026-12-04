"""Freeze the combined owner controls; the body peer is explicitly not Unity physics."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import uuid
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
motor=module('feedback_motor_controls',ROOT/'tools/recurrent_body_study.py')
boundary=module('feedback_boundary_controls',ROOT/'tools/canal_boundary_study.py')
h,epoch=motor.h,motor.epoch
read,write,digest=h.read,h.write,h.digest
COUNTS=dict(motor.COUNTS,**{k:v for k,v in boundary.COUNTS.items() if k not in motor.COUNTS})
COUNTS.update(DescendingArborTests=6,DeferredMotorBodyTests=4,NativeCanalMotorLoopTests=7,NativeArticulatedHeadInputTests=16,
    ArticulatedTendonBridgeTests=34,MuscleHingeClockTests=18)
assert all(COUNTS[k]==v for k,v in boundary.COUNTS.items())
TOTAL=415
BASE='88c442e'
REVIEWS=('recurrent-body-20261204-0a23db-review','canal-boundary-20261204-3015e5-review',
    'native-feedback-20261204-ac5cba-review')
EXPECTED=[
    'Structures/_SharedRuntime/IsolatedDescendingProjection.cs',
    'Structures/_SharedRuntime/StructureEngine.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/DescendingArborTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/DeclaredDescendingProjectionTests.cs',
    *('tools/NativeMotorBridgeProbe/'+n for n in ('DescendingMotorPool.cs','ReticulospinalCircuit.cs',
        'ReticulospinalMotorBranch.cs','VestibularProjectionReceiver.cs')),
    'src/NRE.SimAvatar/AvatarCanalAfferentInput.cs',
    *('tests/NeuralResonanceEngine.DNNE.Tests/'+n for n in ('DeferredMotorBodyTests.cs','NativeCanalMotorLoopTests.cs',
        'NativeArticulatedHeadInputTests.cs','NeuralResonanceEngine.DNNE.Tests.csproj',
        'RecurrentMotorBodyConnectionTests.cs','ReticulospinalMotorBranchTests.cs')),
    *('tools/NativeMotorBridgeProbe/'+n for n in ('CanalConvergenceConnection.cs','CanalNucleusProjection.cs',
        'NativeArticulatedHeadInput.cs','NativeCanalMotorLoop.cs','RecurrentMotorBodyConnection.cs')),
]

def inventory():
    prior=motor.COUNTS
    try:
        motor.COUNTS=COUNTS;result=motor.inventory()
        assert sum(result.values())==TOTAL
        return result
    finally:motor.COUNTS=prior

def source_scope(base,revision):
    scopes=['src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','connectivity','tools/NativeMotorBridgeProbe','tests']
    changes=h.git('diff','--name-only',base,revision,'--',*scopes).splitlines()
    assert sorted(changes)==sorted(EXPECTED),changes
    rules={
        'tests/NeuralResonanceEngine.DNNE.Tests/DeclaredDescendingProjectionTests.cs':[
            ('    private sealed class Fixture : IDisposable','    internal sealed class Fixture : IDisposable'),
            ('        internal Fixture(bool mapped=true)','        internal Fixture(bool mapped=true,IsolatedDescendingProjection? anatomy=null)'),
            ('declaredOutput:mapped?Map():null','declaredOutput:mapped?anatomy??Map():null'),
            ('    private static SpikeMessage[] Emissions(','    internal static SpikeMessage[] Emissions(')],
        'src/NRE.SimAvatar/AvatarCanalAfferentInput.cs':[
            ('    public string Fingerprint { get; }','    public string Fingerprint { get; }\n    public int MaximumPacketSteps => _maximumPacketSteps;')],
        'tests/NeuralResonanceEngine.DNNE.Tests/NativeArticulatedHeadInputTests.cs':[
            ('    static Peer Prepared()','    internal static Peer Prepared()')],
        'tests/NeuralResonanceEngine.DNNE.Tests/ReticulospinalMotorBranchTests.cs':[
            ('    private static SynapticConnection[] Catalog(','    internal static SynapticConnection[] Catalog(')],
        'tests/NeuralResonanceEngine.DNNE.Tests/RecurrentMotorBodyConnectionTests.cs':[
            ('    static CausalMuscleDefinition[] Definitions()','    internal static CausalMuscleDefinition[] Definitions()'),
            ('    sealed class Body(','    internal sealed class Body('),
            ('    sealed class Rig:IDisposable','    internal sealed class Rig:IDisposable')],
    }
    for name,replacements in rules.items():
        expected=h.git('show',base+':'+name)
        for old,new in replacements:
            assert expected.count(old)==1,(name,old)
            expected=expected.replace(old,new)
        assert expected==h.git('show',revision+':'+name),name
    return changes,scopes

def prepare():
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    base=h.git('rev-parse',BASE);changes,scopes=source_scope(base,revision);methods=inventory()
    # Require separately completed, operator-reported reviews. Never inspect an
    # unreported study merely to decide whether a dependent launch is possible.
    reviews=[]
    for name in REVIEWS:
        source=ROOT/'artifacts'/name;backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
        manifest=read(source/'backup-manifest.json');assert digest(source/'backup-manifest.json')==digest(backup/'backup-manifest.json')
        for entry in manifest['Files']:assert digest(source/entry['Path'])==digest(backup/entry['Path'])==entry['Sha256']
        review=read(source/'review.json');assert review['operatorReportedCompletion']
        if name=='native-feedback-20261204-ac5cba-review':
            assert review['originalStatus']=='FAILED' and review['totalCases']==408 and review['passedCases']==407
            assert len(review['failedCases'])==1 and review['savedFrameHashesVerified']==8
            assert review['originalCompleteAnalyzerExecuted'] is False and review['originalBoundsChanged'] is False
        else:assert review['savedArithmeticReproducedExactly']
        assert review['newModelsExecuted'] is False and review['newTestsExecuted'] is False
        reviews.append(dict(name=name,manifestSha256=digest(source/'backup-manifest.json'),files=len(manifest['Files'])))
    name='native-feedback-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    package=Path('D:/DNNE-build-work')/name;backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not package.exists() and not backup.exists();package.mkdir()
    subprocess.run(['git','archive','--format=zip','--output='+str(package/'source.zip'),revision],cwd=ROOT,check=True)
    with ZipFile(package/'source.zip') as archive:
        for entry in archive.infolist():
            path=PurePosixPath(entry.filename)
            assert not path.is_absolute() and '..' not in path.parts and ':' not in entry.filename and '\\' not in entry.filename
            assert ((entry.external_attr>>16)&0o170000)!=0o120000
            target=package/'source'/path
            if entry.is_dir():target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream:stream.write(archive.read(entry))
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    for name in REVIEWS:shutil.copytree(ROOT/'artifacts'/name,package/'completed-reviews'/name)
    write(package/'source-declaration.json',dict(baseRevision=base,candidateRevision=revision,changedFiles=changes,
        readOnlyAvatarPacketCapacityAdded=True,existingFixtureVisibilityChanged=True,existingTestLogicChanged=False,
        declaredSourceAxonBranchesAdded=True,explicitMotorPoolCapacityAdded=True,
        originalFeedbackStatus='FAILED',faultInjectionNowTargetsStep=True,preStepLossRetainedSeparately=True,
        biologicalEquationsChanged=False,liveHostSelected=False,completedReviews=reviews,pendingRunsAccessed=False))
    (package/'owner-change.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--',*scopes],cwd=ROOT))
    dotnet=Path(shutil.which('dotnet'));python=Path(sys.executable)
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=base,NativeFeedbackStudy=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=methods,TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        PrescribedProtocolPeer=True,PassiveSensoryControl=True,ReferenceMotorUnitsPerMuscle=1,
        NativeUnityExecuted=False,LiveBrainAccessed=False,OldSavesLoaded=False,
        IndependentCoupledAccuracyQualified=False,PhysiologicalFiringQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json')
    assert cfg['NativeFeedbackStudy'] and cfg['NoLiveMonitoring'] and cfg['PrescribedProtocolPeer'] and cfg['PassiveSensoryControl']
    assert cfg['ReferenceMotorUnitsPerMuscle']==1
    assert cfg['ExpectedTestCases']==TOTAL and cfg['ExpectedClassCounts']==COUNTS and cfg['ExpectedTestMethods']==inventory()
    for key in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert cfg[key] is False,key
    for entry in cfg['PackageFiles']:assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    d=read(package/'source-declaration.json')
    assert d['candidateRevision']==cfg['Revision'] and d['baseRevision']==cfg['BaseRevision'] and sorted(d['changedFiles'])==sorted(EXPECTED)
    assert d['readOnlyAvatarPacketCapacityAdded'] and d['existingFixtureVisibilityChanged']
    assert d['declaredSourceAxonBranchesAdded'] and d['explicitMotorPoolCapacityAdded']
    assert d['originalFeedbackStatus']=='FAILED' and d['faultInjectionNowTargetsStep'] and d['preStepLossRetainedSeparately']
    assert not any(d[k] for k in ('existingTestLogicChanged','biologicalEquationsChanged','liveHostSelected','pendingRunsAccessed'))
    assert {r['name'] for r in d['completedReviews']}==set(REVIEWS)
    print('Completed prerequisite reviews, original biological equations, explicit owner changes and dependencies preserved. No model/test executed by preflight.',flush=True)

def check_tests(package):
    preflight(package)
    # Reconcile existing saved evidence with its original assertions. All tests
    # run against this one candidate assembly; retain each analysis separately.
    for prior,name in ((motor,'motor-body-analysis.json'),(boundary,'head-boundary-analysis.json')):
        prior.preflight=preflight;prior.COUNTS=COUNTS;prior.TOTAL=TOTAL
        prior.write=lambda path,value,n=name:write(package/n if Path(path).name=='analysis.json' else path,value)
        prior.check_tests(package)
    path=package/'native-feedback-evidence'
    assert {p.name for p in path.iterdir()}=={'peer-loop.jsonl.gz','lost-step.json','lost-inspection.json'}
    def checked(frame):
        assert hashlib.sha256(frame['CanonicalJson'].encode()).hexdigest().upper()==frame['Sha256']
        return json.loads(frame['CanonicalJson'])
    frames=[];final=None;steps=Counter();motor_batches=0;last_head={}
    with gzip.open(path/'peer-loop.jsonl.gz','rt',encoding='utf-8') as stream:
        for line in stream:
            row=json.loads(line)
            if 'Final' in row:
                assert final is None;final=row;continue
            assert final is None
            ordinal=len(frames);interval,chunk=divmod(ordinal,4)
            assert row['Sequence']==ordinal+1 and row['IntervalComplete']==(chunk==3)
            f=checked(row);assert f['Failure'] is None and f['IntervalComplete']==row['IntervalComplete']
            assert f['CompletedIntervals']==interval and len(f['SensorySteps'])==8
            native=json.loads(f['NativeReplyJson']);head=f['ObservedHead']
            assert native['physicsStep']==head['PhysicsStep']==interval+2
            assert native['stateHash']==head['BodyStateSha256'] and native['observationsHash']==head['ObservationsSha256']
            if interval in last_head:assert head==last_head[interval]
            last_head[interval]=head
            for s in f['SensorySteps']:
                cell=s['CellId'];actual=s['Original']
                assert actual['Start']['SourceStep']==steps[cell] and actual['End']['SourceStep']==steps[cell]+1
                steps[cell]+=1;assert s['State']['CompletedSteps']==steps[cell]
            nucleus=checked(f['OriginalNucleus']);projected=f['Projected']
            assert nucleus['ReceiverTimePolicy']=='ObservedHeadEndpoint'
            assert nucleus['ReceiverThroughMs']<=nucleus['ObservedHeadThroughMs']==head['NeuralMs']
            assert projected['SourceFrameSha256']==f['OriginalNucleus']['Sha256']
            assert projected['CompletedThroughMs']==nucleus['ReceiverThroughMs']
            packets={p['TargetInstance']:p for p in projected['Packets']}
            assert len(packets)==len(f['ActualSourceReceipts'])==2
            for receipt in f['ActualSourceReceipts']:
                packet=packets[receipt['TargetInstance']];checked(packet)
                assert receipt['SourceSequence']==packet['SourceSequence']==projected['Sequence']
                assert receipt['SourceFrameSha256']==packet['SourceFrameSha256']==projected['SourceFrameSha256']
                assert receipt['PacketSha256']==packet['Sha256'] and receipt['AcceptedEvents']==packet['EventCount']
            motor_frame=f['MotorFrame'];m=checked(motor_frame)
            assert m['Failure'] is None and m['Input']==projected and m['SourceReceipts']==f['ActualSourceReceipts']
            assert motor_frame['CloseBodyIntervalRequested']==m['CloseBodyIntervalRequested']==(chunk==3)
            assert not motor_frame['MoreKnownWork']
            original_batches=[]
            for output in m['MotorFrames']:
                inner=checked(output);assert inner['MotorBatches']==output['MotorBatches']
                original_batches.extend(output['MotorBatches'])
            assert len(original_batches)==len(m['BodyReceipts'])
            for batch,receipt in zip(original_batches,m['BodyReceipts']):
                assert receipt['Original']==batch
                for field in ('Version','SessionId','SourceInstanceKey','AnatomyFingerprint','Sequence'):
                    assert receipt['Actual'][field]==batch[field]
            motor_batches+=len(original_batches)
            assert (motor_frame['ClosedStep'] is not None)==(chunk==3)
            if chunk==3:
                assert motor_frame['ClosedStep']['After']==f['PhysicalStep']['After']
            for source in f['SensoryState']['Sources']:
                assert source['CompletedSteps']==source['AcknowledgedSteps']==steps[source['CellId']]
                if chunk==3:assert source['Actual']['Mechanical']['PendingTrace'] is None
            frames.append(row['Sha256'])
    assert len(frames)==8 and len(steps)==2 and set(steps.values())=={32}
    assert final is not None and final['PrescribedProtocolPeer'] and final['PassiveSensoryControl']
    assert final['Final']['CompletedIntervals']==2 and final['Final']['Failure'] is None and final['Final']['Pending'] is None
    assert not any(final[k] for k in ('NativeUnityExecuted','PhysiologicalFeedbackQualified','StandingQualified'))
    for name,operation,physical in [('lost-step','step',2),('lost-inspection','inspect',1)]:
        failure=read(path/(name+'.json'));commands=json.loads(failure['CommandsJson'])
        assert failure['PrescribedFault'] and failure['NativeFaulted'] and failure['NativeAcknowledgedStep']==1
        assert failure['PeerPhysicalSteps']==physical and commands[-1]['operation']==operation
        assert sum(c['operation']=='step' for c in commands)==physical-1
        assert failure['State']['Failure'] is not None and failure['NativeUnityExecuted'] is False and failure['StandingQualified'] is False
        retained=json.loads(failure['State']['RetainedEvidenceJson'])
        assert all(s['CompletedSteps']==s['AcknowledgedSteps']==0 for s in retained['SensoryState']['Sources'])
    check_arbor(package)
    write(package/'analysis.json',dict(completed=True,componentChecksPassed=True,passedCases=TOTAL,newOwnerCases=17,
        declaredAxonBranchChecksPassed=True,
        feedbackFrames=len(frames),physicalFeedbackIntervals=2,passivePreludeIntervals=1,
        originalPeripheralCells=2,originalSensorySteps=sum(steps.values()),originalMotorBatches=motor_batches,
        originalPacketAndBodyAccountingPassed=True,prescribedProtocolPeer=True,passiveSensoryControl=True,
        nativeUnityExecuted=False,independentCoupledAccuracyQualified=False,physiologicalFiringQualified=False,standingQualified=False))
    print('Two peer body intervals, eight feedback publications and 64 original sensory steps reconciled. Actual Unity feedback, physiology and standing remain unqualified.',flush=True)


def check_arbor(package):
    directory=package/'arbor-evidence'
    assert {p.name for p in directory.iterdir()}=={'source.json','contacts.json','population.json'}
    source=read(directory/'source.json');receiving=read(directory/'contacts.json');population=read(directory/'population.json')
    def checked(frame):
        assert hashlib.sha256(frame['CanonicalJson'].encode()).hexdigest().upper()==frame['Sha256']
        return json.loads(frame['CanonicalJson'])
    def events(frame):
        return [e for step in checked(frame)['ReceiverStepJson'] for e in json.loads(step)['OutboundSpikes']]
    original=events(source['Original']);branched=events(source['Candidate'])
    assert original and len(branched)==2*len(original)
    assert source['OriginalState']['Actual']['CellStateJson']==source['CandidateState']['Actual']['CellStateJson']
    assert source['NumericalTolerance']==0 and source['UpstreamInputPrescribed']
    contacts={(c['SourceNeuron'],c['TargetNeuron']):c for c in source['Contacts']}
    assert len(contacts)==512 and len({c['SourceSynapse'] for c in contacts.values()})==512
    assert len({e['MessageId'] for e in branched})==len(branched)
    def omit(value,names):return {k:v for k,v in value.items() if k not in names}
    for i,prior in enumerate(original):
        primary,collateral=branched[2*i:2*i+2]
        assert omit(prior,{'MessageId'})==omit(primary,{'MessageId'})
        assert omit(primary,{'MessageId','SynapseId','ProjectionId','TargetNeuronId'})==omit(collateral,{'MessageId','SynapseId','ProjectionId','TargetNeuronId'})
        assert primary['TargetNeuronId']=='motor-0' and collateral['TargetNeuronId']=='motor-1'
        for emitted in (primary,collateral):
            contact=contacts[(emitted['SourceNeuronId'],emitted['TargetNeuronId'])]
            assert contact['SourceSynapse']==emitted['SynapseId'] and contact['Projection']==emitted['ProjectionId']
            assert not emitted['IsFeedback'] and not emitted['IsSyntheticBackground']
    source_events={e['MessageId']:e for e in events(receiving['OriginalSource'])}
    output=receiving['Output'];assert output['SourceFrameSha256']==receiving['OriginalSource']['Sha256']
    assert len(output['Packets'])==1;packet=output['Packets'][0];rows=checked(packet)['Events']
    assert len(rows)==packet['EventCount']==len(source_events)
    for row in rows:
        e=json.loads(row['OriginalEventJson']);r=json.loads(row['RoutedEventJson'])
        assert e==source_events[e['MessageId']]
        for field in ('TargetNeuronId','SynapseId','TimestampMs','SourceNeuronId','VesicleQuanta','Neurotransmitter'):
            assert e[field]==r[field]
    receipt=receiving['Receipt'];assert receipt['PacketSha256']==packet['Sha256'] and receipt['AcceptedEvents']==len(rows)
    cells=receiving['Motor']['Cells'];assert len(cells)==2 and sum(c['Cell']['AdmittedEvents'] for c in cells)==len(rows)
    assert all(c['Cell']['AdmittedEvents']>0 and c['Cell']['DeliveredEvents']>0 and not c['Faulted'] for c in cells)
    assert cells[0]['Cell']['AdmittedEvents']==cells[1]['Cell']['AdmittedEvents']
    for frame in receiving['MotorFrames']:checked(frame)
    full=population['Motor']['Cells'];assert len(full)==294 and population['MaximumCells']==294
    assert len(population['DeclaredContacts'])==294 and len({c['TargetNeuron'] for c in population['DeclaredContacts']})==294
    assert all(c['CompletedSamples']==0 and not c['Emissions'] and c['Cell']['AdmittedEvents']==0 for c in full)
    assert population['NeuronalTrajectoryAdvanced'] is False and population['PopulationIsAnatomicallyCalibrated'] is False
    for result in (source,receiving,population):assert result['StandingQualified'] is False
    write(package/'arbor-analysis.json',dict(completed=True,originalCellTrajectoryExact=True,originalPrimaryOutputExact=True,
        sourceEmissions=len(original),collateralEvents=len(original),distinctDeclaredBoutons=512,
        detailedMotorContactEvents=len(rows),freshFullPopulationOwners=294,capacityExplicit=True,
        upstreamInputPrescribed=True,physiologyQualified=False,standingQualified=False))
    print('Original neuronal firing and separate axon boutons reconciled; all 294 motor owners explicitly retained. Physiology and standing remain unqualified.',flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must remain enabled.')
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','preflight','runtime','check-tests']);parser.add_argument('package',nargs='?',type=Path);args=parser.parse_args()
    if args.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[args.stage](args.package.resolve())

"""Prepare paired visible Unity sessions after both prerequisite reviews are complete."""
import argparse
from datetime import datetime,timezone
import gzip
import json
from pathlib import Path
import re
import shutil
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import feedback_storage_study as storage
import native_active_feedback_study as motor
import native_plantar_analysis as analysis
import native_floor_input as floor
from native_plantar_receipts import CentralRoutes,unique
import plantar_point_study as point
import shared_spinal_study as neural
import sole_start_study as sole

read,write,digest=point.read,point.write,point.digest
protect=point.paired.head.protected_copy
WORK=Path('D:/DNNE-build-work')
PROTECTED=Path('D:/DNNE-desktop-runs/UnityWorld')
BASE='9d5a573d2393e9965d26e89d0bc0e0592f43116a'
# Freeze the original-height timing control independently of later floor
# attachment development. The runner, probe, Unity and tests come together.
DROP_REVISION='6beb649433fba82c60fe79dbdd87d84b02f7a003'
FLOOR_REVISION='e9e6dd0158ad79c8140a456b5a2faabd9139e153'
REQUIRED={
    'timing':('feedback-cost-controls-20261214-73a1d6','5563bab79dc16123f2f4ff117a2d0391b2e06780'),
    'storage':('feedback-storage-20261214-90f2d9',BASE)
}
INPUTS=['mapping.json','binding.json','quiet.jsonl','population.json','sensory.json']
COUNTS=sole.COUNTS|motor.COUNTS|neural.COST_COUNTS
FILTER='|'.join('FullyQualifiedName~'+name for name in COUNTS)
PROTOCOL=dict(version=analysis.VERSION,bodyIntervals=analysis.INTERVALS,cases=analysis.CASES)
MODES=('plain','profile')
FLOOR_COUNTS=dict(COUNTS,MuscleInitialBalanceTests=20,NativeFloorAttachmentTests=13)
FLOOR_FILTER='|'.join('FullyQualifiedName~'+name for name in FLOOR_COUNTS)
GATE_COUNTS={k:FLOOR_COUNTS[k] for k in ('NativeFeedbackSetupTests','MuscleInitialBalanceTests','NativeFloorAttachmentTests')}
GATE_FILTER='|'.join('FullyQualifiedName~'+name for name in GATE_COUNTS)
STANDING_COUNTS=dict(StandingBalanceEvidenceTests=12,UnityStandingTrialTests=9,UnityStandingWindowTests=14)
STANDING_FILTER='|'.join('FullyQualifiedName~'+name for name in STANDING_COUNTS)
FLOOR_FILES={
    'tests/NeuralResonanceEngine.DNNE.Tests/NativeFloorAttachmentTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj',
    'tools/NativeMotorBridgeProbe/NativeFloorAttachment.cs',
    'tools/NativeMotorBridgeProbe/NativeActiveFeedbackStudy.cs',
    'tools/NativeMotorBridgeProbe/Program.cs'}


def inventory(on_floor=False):
    assert all(COUNTS[k]==n for group in (sole.COUNTS,motor.COUNTS,neural.COST_COUNTS) for k,n in group.items())
    result=point.inventory(COUNTS)
    assert len(COUNTS)==45 and len(result)==513 and sum(result.values())==690
    if on_floor:
        extended=point.inventory(FLOOR_COUNTS)
        assert sum(extended.values())==723 and all(extended[k]==v for k,v in result.items())
        return extended
    return result


def checked_subset(folder,manifest,names):
    assert digest(folder/'backup-manifest.json')==manifest
    files=read(folder/'backup-manifest.json')['Files']
    by_name={f['Path'].replace('\\','/'):f for f in files}
    assert len(by_name)==len(files)
    for name in names:
        f=folder/name
        assert f.stat().st_size==by_name[name]['Bytes'] and digest(f)==by_name[name]['Sha256'],name


def reviewed(folder,key,manifest):
    name,revision=REQUIRED[key]
    checked_subset(folder,manifest,['review.json','window-status.json'])
    proof=read(folder/'review.json')
    status=read(folder/'window-status.json')
    assert proof['operatorReportedCompletion'] and proof['originalStatus']==status['Status']=='DIAGNOSTICS_COMPLETE'
    assert status['ExitCode']==0 and status['Revision']==revision and status['ComponentChecksPassed']
    assert status['FrozenSourceAndBinariesPreserved'] and status['ManagedRuntimePreserved']
    assert not status['NativeUnityExecuted'] and not status['LiveBrainAccessed']
    record=proof['preservation']
    assert record['sourceRevision']==revision and Path(record['capture'])==WORK/name
    assert Path(record['backup'])==PROTECTED/name and record['verifiedGitFiles']>0
    data=proof['measurements']
    if key=='timing':
        assert proof['passedCases']==396 and data['pythonControls']==8
        assert data['original']['originalStatus']=='FAILED' and not data['original']['modelRerun']
        for arm in ('original','fresh'):
            trace=data[arm]
            assert trace['accountingPassed'] and trace['prescribedPeer'] and not trace['nativeUnity']
            assert trace['intervals']==22 and trace['packets']==176 and trace['spikes']==trace['received']==1
    else:
        assert status['OriginalArchivesPreserved'] and status['BytesReproduced']
        assert data['complete'] and data['exactBytes'] and data['largeRecords']==388
        assert data['originalUtf8Bytes']==50833360389 and 0<data['packedBytes']
        assert data['scenarioBytesAtOldPackedBytesPerPacketWithBackup']==32*data['packedBytes']
    return data


def freeze_inputs(pkg,manifests,attachment):
    for key,(name,_) in REQUIRED.items():
        review=ROOT/'artifacts'/(name+'-review')
        assert digest(review/'backup-manifest.json')==manifests[key]
        protect(review,pkg/key,['review.json','window-status.json'])
        reviewed(pkg/key,key,manifests[key])
    # Take the five original immutable inputs only. The old eight-interval
    # protocol, historical connectivity and failed analysis stay untouched.
    storage.signal.prerequisite(storage.original.ORIGINAL)
    protect(storage.original.ORIGINAL,pkg/'original',['inputs/'+name for name in INPUTS]+['window-status.json'])
    protect(storage.signal.REVIEW,pkg/'accounting',['window-status.json','original-preservation-after.json'])
    inputs=pkg/'inputs'
    inputs.mkdir()
    for name in INPUTS:
        if not attachment or name not in floor.REPLACED:shutil.copyfile(pkg/'original/inputs'/name,inputs/name)
    if attachment:floor.freeze(pkg,attachment,sys.modules[__name__])
    shutil.copyfile(pkg/'source/connectivity/dnne-connectivity.json',inputs/'connectivity.json')
    write(inputs/'otoliths.json',analysis.selection())
    write(inputs/'protocol.json',PROTOCOL)


def check_inputs(pkg,attachment):
    checked_subset(pkg/'original',storage.signal.CAPTURE,['inputs/'+name for name in INPUTS]+['window-status.json'])
    checked_subset(pkg/'accounting',storage.signal.MANIFEST,['window-status.json','original-preservation-after.json'])
    assert read(pkg/'original/window-status.json')['Status']=='FAILED'
    assert read(pkg/'accounting/window-status.json')['OriginalFeedbackAccountingPassed']
    assert read(pkg/'accounting/original-preservation-after.json')['manifestSha256']==storage.signal.CAPTURE
    inputs=pkg/'inputs'
    names=set(INPUTS)|{'connectivity.json','otoliths.json','protocol.json'}
    if attachment:
        names.add('floor-reference.json')
        floor.check(pkg,attachment,checked_subset)
    assert {p.name for p in inputs.iterdir()}==names
    for name in INPUTS:
        if not attachment or name not in floor.REPLACED:assert digest(inputs/name)==digest(pkg/'original/inputs'/name)
    assert digest(inputs/'connectivity.json')==digest(pkg/'source/connectivity/dnne-connectivity.json')
    assert read(inputs/'otoliths.json')==analysis.selection() and read(inputs/'protocol.json')==PROTOCOL


def prepare(manifests,attachment=None):
    assert set(manifests)==REQUIRED.keys() and all(re.fullmatch('[0-9A-F]{64}',v) for v in manifests.values())
    assert not point.h.git('status','--porcelain'),'Commit the candidate first.'
    head=point.h.git('rev-parse','HEAD')
    assert head==point.h.git('rev-parse','origin/main')
    revision=FLOOR_REVISION if attachment else DROP_REVISION
    assert point.h.git('merge-base',head,revision)==revision
    # Only ignored Avatar assets come from today's checkout. The entire
    # player, including reporting code, comes from the selected Git archive.
    assert not point.h.git('diff','--name-only',revision,head,'--','UnityWorld/Assets/Avatar')
    changes=set(point.h.git('diff','--name-only',BASE,revision,'--',*point.v.SCOPES).splitlines())
    assert changes==(FLOOR_FILES if attachment else set()),changes
    tests=inventory(bool(attachment))
    for key,(name,_) in REQUIRED.items():reviewed(ROOT/'artifacts'/(name+'-review'),key,manifests[key])
    if attachment:
        assert re.fullmatch(r'sole-population-\d{8}-[0-9a-f]{6}',attachment['name'])
        floor.proof(ROOT/'artifacts'/(attachment['name']+'-review'),attachment,checked_subset)
    prefix='native-floor-' if attachment else 'native-plantar-'
    name=prefix+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=WORK/name
    backup=PROTECTED/name
    workspace=WORK/(name+'-unity-build')
    assert not any(d.exists() for d in (pkg,backup,workspace))
    pkg.mkdir()
    point.paired.archive_source(pkg,revision)
    project=pkg/'source/UnityWorld'
    write(pkg/'unity-avatar-inputs.json',point.metadata.freeze_avatar_assets(ROOT/'UnityWorld',project))
    write(pkg/'unity-metadata.json',point.metadata.validate(project))
    freeze_inputs(pkg,manifests,attachment)
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    python=Path(sys.executable)
    dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,BackupDestination=str(backup),
        NativePlantarStudy=True,NoLiveMonitoring=True,VisibleNativePlayer=True,WorldStartsPaused=True,
        RequiredReviews=manifests,Protocol=PROTOCOL,RecordingModes=MODES,Limits=analysis.LIMITS,
        FloorAttachment=attachment,ExpectedTestMethods=tests,ExpectedTestCases=sum(tests.values()),
        TestFilter=FLOOR_FILTER if attachment else FILTER,
        ExpectedReceiptControls=26,ExpectedTimingControls=8,ExpectedAvatarBuildInputChecks=8,
        UnityExecutable=str(point.UNITY),UnityExecutableSha256=digest(point.UNITY),UnityVersion='6000.3.19f1',
        UnityBuildWorkspace=str(workspace),PythonExecutable=str(python),PythonExecutableSha256=digest(python),
        PythonRuntime=storage.dependencies(),DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg)
    print(pkg,flush=True)


def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    if cfg.get('PlantarReaderStudy'):return reader_preflight(pkg)
    if cfg.get('FloorControlStudy') or cfg.get('StandingControlStudy'):return control_preflight(pkg)
    assert pkg.parent==WORK and Path(cfg['BackupDestination'])==PROTECTED/pkg.name
    assert cfg['NativePlantarStudy'] and cfg['NoLiveMonitoring'] and cfg['VisibleNativePlayer'] and cfg['WorldStartsPaused']
    assert cfg['BaseRevision']==BASE and cfg['Protocol']==PROTOCOL and cfg['Limits']==analysis.LIMITS
    assert tuple(cfg['RecordingModes'])==MODES
    attachment=cfg.get('FloorAttachment')
    assert cfg['TestFilter']==(FLOOR_FILTER if attachment else FILTER)
    assert cfg['ExpectedTestMethods']==inventory(bool(attachment)) and cfg['ExpectedTestCases']==(723 if attachment else 690)
    assert [cfg[k] for k in ('ExpectedReceiptControls','ExpectedTimingControls','ExpectedAvatarBuildInputChecks')]==[26,8,8]
    assert cfg['UnityVersion']=='6000.3.19f1' and cfg['UnityExecutable']==str(point.UNITY)
    assert Path(cfg['UnityBuildWorkspace'])==pkg.with_name(pkg.name+'-unity-build')
    assert point.metadata.validate(pkg/'source/UnityWorld')==read(pkg/'unity-metadata.json')
    assert point.metadata.avatar_assets(pkg/'source/UnityWorld')==read(pkg/'unity-avatar-inputs.json')
    for key in REQUIRED:reviewed(pkg/key,key,cfg['RequiredReviews'][key])
    check_inputs(pkg,attachment)
    for f in cfg['PackageFiles']:assert digest(pkg/f['Path'])==f['Sha256'],f['Path']
    for key in ('Python','Dotnet','Unity'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==storage.dependencies()
    print('Verified frozen candidate, completed reviews, original inputs, Unity assets and runtime. Preflight executes no model or test.',flush=True)


def prepare_controls(standing=False):
    assert not point.h.git('status','--porcelain')
    head=point.h.git('rev-parse','HEAD')
    assert head==point.h.git('rev-parse','origin/main')
    revision=head if standing else FLOOR_REVISION
    assert point.h.git('merge-base',head,revision)==revision
    if not standing:
        assert set(point.h.git('diff','--name-only',BASE,revision,'--',*point.v.SCOPES).splitlines())==FLOOR_FILES
    tests=point.inventory(STANDING_COUNTS if standing else GATE_COUNTS)
    assert sum(tests.values())==(35 if standing else 40)
    name=('standing-controls-' if standing else 'floor-controls-')+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=WORK/name
    backup=PROTECTED/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    point.paired.archive_source(pkg,revision)
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BackupDestination=str(backup),
        FloorControlStudy=not standing,StandingControlStudy=standing,
        NoLiveMonitoring=True,ExpectedTestMethods=tests,ExpectedTestCases=sum(tests.values()),
        TestFilter=STANDING_FILTER if standing else GATE_FILTER,
        PythonExecutable=sys.executable,PythonExecutableSha256=digest(sys.executable),PythonRuntime=storage.dependencies(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    control_preflight(pkg)
    print(pkg,flush=True)


def control_preflight(pkg):
    cfg=read(pkg/'configuration.json')
    standing=cfg.get('StandingControlStudy',False)
    assert cfg['FloorControlStudy']!=standing and cfg['NoLiveMonitoring']
    assert cfg['ExpectedTestCases']==(35 if standing else 40)
    assert pkg.parent==WORK and Path(cfg['BackupDestination'])==PROTECTED/pkg.name
    assert cfg['ExpectedTestMethods']==point.inventory(STANDING_COUNTS if standing else GATE_COUNTS)
    assert cfg['TestFilter']==(STANDING_FILTER if standing else GATE_FILTER)
    assert cfg['PythonRuntime']==storage.dependencies()
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    for entry in cfg['PackageFiles']:assert digest(pkg/entry['Path'])==entry['Sha256'],entry['Path']
    print('Verified embedded fixtures, source, declared methods and runtime. No tests or external recordings accessed by preflight.',flush=True)


SHARED='shared-spinal-20261214-5201af'
SHARED_MANIFEST='4B0A31AB6AE1290D80D5996F24DEE7292CAD1128C9D82A027B9C6894B810193C'
SHARED_REVIEW='4A90271229AA06CCDE7FECC60EA7257283AC273AC76FAF6F04D1D108B8A326E9'
RECORDS=['shared-spinal/'+name+'-raw.json.gz' for name in neural.HISTORIES]+[
    'shared-spinal.json','window-status.json','source/connectivity/dnne-connectivity.json']


def prepare_reader():
    assert not point.h.git('status','--porcelain')
    revision=point.h.git('rev-parse','HEAD')
    assert revision==point.h.git('rev-parse','origin/main')
    original=WORK/SHARED
    review=ROOT/'artifacts'/(SHARED+'-review')
    assert digest(original/'backup-manifest.json')==SHARED_MANIFEST and digest(review/'backup-manifest.json')==SHARED_REVIEW
    name='plantar-reader-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=WORK/name
    backup=PROTECTED/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    point.paired.archive_source(pkg,revision)
    protect(original,pkg/'prior',RECORDS)
    protect(review,pkg/'prior-review',['review.json','shared-spinal.json'])
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    write(pkg/'configuration.json',dict(Revision=revision,BackupDestination=str(backup),PlantarReaderStudy=True,
        NativeUnityExecuted=False,NoLiveMonitoring=True,ExpectedReceiptControls=26,ExpectedSpinalRecords=5,
        PythonExecutable=sys.executable,PythonExecutableSha256=digest(sys.executable),PythonRuntime=storage.dependencies(),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    reader_preflight(pkg)
    print(pkg,flush=True)


def reader_preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert cfg['PlantarReaderStudy'] and cfg['NoLiveMonitoring'] and not cfg['NativeUnityExecuted']
    assert cfg['ExpectedReceiptControls']==26 and cfg['ExpectedSpinalRecords']==len(neural.HISTORIES)==5
    assert Path(cfg['BackupDestination'])==PROTECTED/pkg.name and pkg.parent==WORK
    assert cfg['PythonRuntime']==storage.dependencies() and digest(cfg['PythonExecutable'])==cfg['PythonExecutableSha256']
    for entry in cfg['PackageFiles']:assert digest(pkg/entry['Path'])==entry['Sha256'],entry['Path']
    checked_subset(pkg/'prior',SHARED_MANIFEST,RECORDS)
    checked_subset(pkg/'prior-review',SHARED_REVIEW,['review.json','shared-spinal.json'])
    proof=read(pkg/'prior-review/review.json')
    assert proof['operatorReportedCompletion'] and proof['passedCases']==373 and proof['originalStatus']=='DIAGNOSTICS_COMPLETE'
    assert proof['preservation']['manifestSha256']==SHARED_MANIFEST and read(pkg/'prior/window-status.json')['SharedSpinalAccountingPassed']
    assert digest(pkg/'prior/shared-spinal.json')==digest(pkg/'prior-review/shared-spinal.json')
    assert digest(pkg/'prior/source/connectivity/dnne-connectivity.json')==digest(pkg/'source/connectivity/dnne-connectivity.json')
    print('Verified the five saved raw histories, original review, connectivity and frozen sources. No test or model executed by preflight.',flush=True)


def check_fixture(folder,name,catalog):
    """Exercise the central packet reader on the two-cell spinal control."""
    with gzip.open(folder/(name+'-raw.json.gz'),'rt',encoding='utf-8') as stream:
        trial=json.load(stream)
    assert trial['BodyCommands']==0 and trial['driven']==('driven' in name)
    source='isolated-recurrent-motor-source'
    pool='isolated-recurrent-motor-pool'
    routes=CentralRoutes(catalog,nucleus=source,pool=pool)
    # This upstream volley is explicitly prescribed. The two projections
    # must carry the same originals. Recurrent events below have independent
    # source steps so compare every outgoing packet to those steps.
    vn=trial['vn']
    first=analysis.checked(vn['Packets'][0])
    upstream=unique([json.loads(r['OriginalEventJson']) for r in first['Events']],'MessageId')
    assert len(upstream)==(32 if trial['driven'] else 0)
    routes.publish(source,upstream,vn,analysis.checked)
    network=analysis.checked(trial['recurrent'])
    assert network['Input']==vn and network['Failure'] is None
    motor_packets={}
    for transfer in network['Transfers']:
        record=analysis.checked(transfer['Original'])
        routes.receive(record)
        original=unique([event for raw in record['ReceiverStepJson']
                         for event in json.loads(raw)['OutboundSpikes']],'MessageId')
        projection=transfer['Projection']
        assert transfer['Original']['Sha256']==projection['SourceFrameSha256']
        routes.publish(record['SourceInstance'],original,projection,analysis.checked)
        for packet in projection['Packets']:
            if packet['TargetInstance']==pool:
                assert packet['Sha256'] not in motor_packets
                motor_packets[packet['Sha256']]=packet
    result=routes.finish({k:network[k]['Source'] for k in ('Reticular','Spinal')})
    received=unique([a['Original'] for m in trial['output'] for a in analysis.checked(m)['Admissions']],'Sha256')
    assert received==motor_packets and received
    return dict(nonMotorRouted=result['nonMotorRouted'],received=len(result['received']),
        waiting=len(result['waiting']),motorPackets=len(received),
        admittedMotorEvents=sum(p['EventCount'] for p in received.values()))


def check_tests(pkg):
    point.paired.check_tests(pkg)
    cfg=read(pkg/'configuration.json')
    if cfg.get('FloorControlStudy') or cfg.get('StandingControlStudy'):return
    neural.analyse(pkg)
    check_recordings(pkg)


def check_recordings(pkg):
    prior=pkg/'prior' if read(pkg/'configuration.json').get('PlantarReaderStudy') else pkg
    saved=read(prior/'shared-spinal.json')
    assert saved['accountingPassed'] and saved['partitionPreserved']
    catalog=read(prior/'source/connectivity/dnne-connectivity.json')
    records={}
    for name in neural.HISTORIES:
        print('Checking original central packets from',name,flush=True)
        rec=check_fixture(prior/'shared-spinal',name,catalog)
        assert rec['admittedMotorEvents']==saved['histories'][name]['admittedMotorEvents']
        records[name]=rec
    write(pkg/'central-controls.json',records)
    print('Five shared spinal controls reconciled through the native packet reader.',flush=True)


def bytes_used(root):
    # Windows long paths can occur in generated MSBuild output.
    if sys.platform=='win32':root=Path('\\\\?\\'+str(root.resolve()))
    return sum(f.stat().st_size for f in root.rglob('*') if f.is_file())


def space(pkg,mode):
    # A boundary between complete processes, outside all measured intervals.
    # Estimate the next recording and its backup from the larger of the
    # historical scale estimate and the completed uninstrumented recording.
    assert mode in MODES and not (pkg/mode).exists()
    cfg=read(pkg/'configuration.json')
    data=reviewed(pkg/'storage','storage',cfg['RequiredReviews']['storage'])
    expected=data['scenarioBytesAtOldPackedBytesPerPacketWithBackup']//4
    used=bytes_used(pkg)
    prior=0
    if mode=='profile':
        first=read(pkg/'plain/result.json')
        assert first['completed'] and first['completedCases']==4
        prior=bytes_used(pkg/'plain')
    remaining=2 if mode=='plain' else 1
    # Reserve one more full copy of all current results. Both directories
    # are on D. The backup already contains the original package.
    reserve=max(0,used-bytes_used(Path(cfg['BackupDestination'])))
    forecast=2*remaining*max(prior,expected)+reserve
    available=shutil.disk_usage(pkg).free
    write(pkg/('capacity-'+mode+'.json'),dict(recording=mode,availableBytes=available,
        historicalBytesPerMode=expected,plainBytes=prior,additionalBackupBytes=reserve,
        estimatedAdditionalBytes=forecast,spaceGuaranteed=False))
    print('Space check before',mode,'estimated additional bytes',forecast,'available',available,flush=True)
    if available<=forecast:raise RuntimeError('Insufficient D drive space for projected recordings and full backup.')


def analyse(pkg):
    output=pkg/'accounted'
    analysis.analyse(pkg,output)
    report=read(output/'result.json')
    assert report['complete'] and report['originalDeliveryReconciled'] and report['profileSignalsMatched']
    assert report['measuredSessions']==8 and not report['standingQualified']
    rows=[read(output/(mode+'-'+c['name']+'.json')) for mode in MODES for c in analysis.CASES]
    attachment=read(pkg/'configuration.json').get('FloorAttachment')
    for row in rows:
        if attachment:
            item=row['floorAttachment']
            assert item['placement']['passed'] and item['checkedMuscles']==2
            assert item['initialForceMatched'] and item['originalVelocitiesRetained']
        else:assert 'floorAttachment' not in row
    totals={key:sum(r[key] for r in rows) for key in ('physicalIntervals','nativePointForces','originalHeadReceipts','sensorySteps')}
    totals['solePackets']=sum(r['evidence']['sole']['packets'] for r in rows)
    assert totals==dict(physicalIntervals=128,nativePointForces=1024,originalHeadReceipts=432,
                        sensorySteps=6340608,solePackets=1024),totals
    costs={}
    for record in report['profile']:
        name=record['condition']['name']
        assert name not in costs
        plain=report['plainElapsedSeconds'][name]
        exclusive=record['hostExclusiveMs']
        costs[name]=dict(plainElapsedSeconds=plain,profileElapsedSeconds=record['elapsedSeconds'],
            profileToPlainElapsedRatio=record['elapsedSeconds']/plain,
            plainBiologicalSecondsPerWallSecond=record['physicalMs']/(1000*plain),
            largestExclusiveHostPhase=max(exclusive,key=exclusive.get))
    assert costs.keys()==report['plainElapsedSeconds'].keys()
    write(pkg/'feedback-summary.json',dict(totals=totals,pairedEffects=report['effects'],costs=costs,
        floorAttachment=attachment,verifiedFloorSessions=len(rows) if attachment else 0,
        recordedSignalsMatched=True,wholeBrainMeasured=False,speedupMeasured=False,
        physiologicalRecruitmentQualified=False,standingQualified=False))
    print('Verified all eight sessions. Timing similarity, useful motor response and standing need separate interpretation.',flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['prepare','prepare-reader','prepare-floor-controls','prepare-standing-controls','preflight','runtime','check-tests','saved-controls','space-plain','space-profile','analyse'])
    parser.add_argument('package',type=Path,nargs='?')
    parser.add_argument('--timing-review')
    parser.add_argument('--storage-review')
    parser.add_argument('--floor-review',nargs=2,metavar=('COMPLETED_PACKAGE','REVIEW_SHA256'))
    args=parser.parse_args()
    if args.floor_review and args.stage!='prepare':parser.error('Floor selection belongs to preparation only.')
    if args.stage in ('prepare-floor-controls','prepare-standing-controls'):
        if args.package or args.timing_review or args.storage_review:parser.error('Use only embedded control fixtures.')
        prepare_controls(standing=args.stage=='prepare-standing-controls')
    elif args.stage=='prepare-reader':
        if args.package or args.timing_review or args.storage_review:parser.error('Reader preparation uses the completed 5201af fixture only.')
        prepare_reader()
    elif args.stage=='prepare':
        if not args.timing_review or not args.storage_review or args.package:
            parser.error('Preparation needs the two reviewed manifest SHA256 values.')
        spec=None if not args.floor_review else dict(name=args.floor_review[0],manifest=args.floor_review[1].upper())
        prepare(dict(timing=args.timing_review.upper(),storage=args.storage_review.upper()),spec)
    else:
        if not args.package or args.timing_review or args.storage_review:
            parser.error('Supply the frozen package only.')
        pkg=args.package.resolve()
        if args.stage.startswith('space-'):space(pkg,args.stage[6:])
        else:
            stages={'preflight':preflight,'runtime':point.v.epoch.runtime,'check-tests':check_tests,
                    'saved-controls':check_recordings,'analyse':analyse}
            stages[args.stage](pkg)

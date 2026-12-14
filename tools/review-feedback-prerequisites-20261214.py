"""Read a reported completed prerequisite only. Never discover or poll live jobs."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import plantar_observation_study as checks

def module(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/'tools'/file)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

common=module('completed_files','review-olive-and-motor-20261109.py')
archive=module('completed_archive','review-spindle-root-and-causal-motor-20261113.py')
read,digest=common.read,common.digest


def timing(pkg,status,proof):
    import shared_spinal_study as peer
    assert status['PassedTests']==396
    for key in ('SavedPeerAccountingPassed','TimingControlsPassed','SharedSpinalAccountingPassed','PlantarPeerAccountingPassed'):
        assert status[key] is True
    checks.check_tests(pkg)
    log=(pkg/'timing-controls.log').read_text(encoding='utf-8-sig')
    assert 'Ran 8 tests' in log and 'OK' in log.splitlines()
    old=read(pkg/'saved-peer.json')
    fresh=read(pkg/'plantar-peer.json')
    assert old['originalStatus']=='FAILED' and old['modelRerun'] is False
    assert old['originalSha256']==digest(peer.check_failed_peer(pkg))
    for rec in (old,fresh):
        assert rec['accountingPassed'] and rec['prescribedPeer'] and not rec['nativeUnity']
        assert rec['intervals']==22 and rec['packets']==176 and rec['endingSteps']==704
        assert rec['spikes']==rec['received']==1 and rec['sourceTimeMs']+2.5==rec['arrivalMs']
        assert not rec['standingQualified']
    shared=read(pkg/'shared-spinal.json')
    assert shared['accountingPassed'] and shared['partitionPreserved'] and len(shared['histories'])==5
    assert len(list((pkg/'shared-spinal').glob('*.json.gz')))==10
    return dict(pythonControls=8,original=old,fresh=fresh,spinal=shared['effects']),[
        'timing-controls.log','saved-peer.json','plantar-peer.json','shared-spinal.json','analyse.log']


def storage(pkg,status,proof):
    from feedback_storage_study import EXPECTED,signal
    assert status['BytesReproduced'] and status['OriginalArchivesPreserved']
    prior=read(pkg/'original-preservation-before.json')
    assert prior==read(pkg/'original-preservation-after.json') and prior['manifestSha256']==signal.CAPTURE
    assert prior['passedOriginalComponentCases']==64
    controls=read(pkg/'controls.json')
    assert controls['exactStrings']==6 and controls['corruptionsRejected']==10
    data=read(pkg/'storage.json')
    assert data['complete'] and data['exactBytes'] and not data['modelsExecuted']
    assert data['largeRecords']==388 and data['originalUtf8Bytes']==50833360389
    assert len(data['cases'])==len(EXPECTED)==2
    assert {r['name']:(r['exactTextBlobs'],r['originalUtf8Bytes']) for r in data['cases']}==EXPECTED
    for k in ('originalUtf8Bytes','previousBytes','packedBytes'):
        assert sum(r[k] for r in data['cases'])==data[k]
    for r in data['cases']:
        directory=pkg/'packed'/r['name']/'text-evidence'
        assert sum(f.stat().st_size for f in directory.iterdir())==r['packedBytes']
    assert data['storageReduced']==status['StorageReduced']==(data['packedBytes']<data['previousBytes'])
    assert data['scenarioBytesAtOldPackedBytesPerPacketWithBackup']==32*data['packedBytes']
    assert not any(data[k] for k in ('capacityGuaranteed','performanceQualified','standingQualified'))
    return data,['storage.json','controls.json','original-preservation-before.json','original-preservation-after.json']


def reader(pkg,status,proof):
    import native_plantar_study as study
    cfg=read(pkg/'configuration.json')
    assert cfg['PlantarReaderStudy'] and not cfg['NativeUnityExecuted']
    assert status['TestExecutionAttempted'] and status['PassedReceiptControls']==cfg['ExpectedReceiptControls']==26
    assert status['SharedSpinalReaderChecks']==cfg['ExpectedSpinalRecords']==5
    study.checked_subset(pkg/'prior',study.SHARED_MANIFEST,study.RECORDS)
    study.checked_subset(pkg/'prior-review',study.SHARED_REVIEW,['review.json','shared-spinal.json'])
    assert digest(pkg/'prior/shared-spinal.json')==digest(pkg/'prior-review/shared-spinal.json')
    saved=read(pkg/'prior/shared-spinal.json')
    records=read(pkg/'central-controls.json')
    assert saved['accountingPassed'] and saved['partitionPreserved']
    assert set(records)==set(saved['histories'])==set(study.neural.HISTORIES)
    log=(pkg/'response-controls.log').read_text(encoding='utf-8-sig')
    assert 'Ran 26 tests in ' in log and log.strip().endswith('OK')
    for name,item in records.items():
        assert item['nonMotorRouted']==item['received']+item['waiting'] and min(item.values())>0
        assert item['admittedMotorEvents']==saved['histories'][name]['admittedMotorEvents']
    assert records['cut-quiet']==records['touch-quiet']
    assert records['cut-driven']==records['touch-driven']==records['touch-driven-split']
    return dict(pythonControls=26,histories=records,originalManifest=study.SHARED_MANIFEST),[
        'response-controls.log','saved-controls.log','central-controls.json','prior/shared-spinal.json']


def attachment(pkg,status,proof):
    from sole_population_start import HISTORIES,SIDES,BODY_HASH,MUSCLE_HASH
    assert status['PassedTests']==321 and status['PassiveBalancePassed'] and status['CheckedRoots']==20
    checks.check_tests(pkg)
    assert digest(pkg/'body/backup-manifest.json')==BODY_HASH
    assert digest(pkg/'population/backup-manifest.json')==MUSCLE_HASH
    data=read(pkg/'attachment-summary.json')
    assert data['passed'] and data['repeatExact'] and data['staleFloorRejected']
    assert data['measuredPathVelocityRetained'] and data['initialFiberSpeedAssumedZero']
    assert not any(data[k] for k in ('activeMotionSimulated','physiologicalRestQualified','standingQualified'))
    assert data['controls']==read(pkg/'input-controls.json')
    assert data['controls']==dict(verifiedReceipts=5,rejected=['swap','reset','stale','thrust','lost'])
    assert tuple(data['histories'])==HISTORIES
    original=read(pkg/'population/population-input.json')
    sessions=set()
    summary={}
    for name,history in data['histories'].items():
        folder=pkg/'initial'/name
        record=read(folder/'attachment.json')
        assert record['history']==name and record['physicalStep']==1
        assert record['sessionId'] not in sessions
        sessions.add(record['sessionId'])
        candidate=read(folder/'population.json')
        solved=read(folder/'solve/result.json')
        assert history['passed'] and history['unitsPerMuscle']==147 and history['originalLimitsRetained']
        assert solved['completed'] and solved['passed'] and len(solved['cases'])==len(history['cases'])==4
        assert candidate['parameterRows']==original['parameterRows'] and candidate['parameterSha256']==original['parameterSha256']
        assert [entry['key'] for entry in candidate['cases']]==['left-mixed','right-mixed']
        legs={}
        for index,side in enumerate(SIDES):
            measured=record['paths'][side]
            entry=candidate['cases'][index]
            row=solved['cases'][2*index+1]
            metric=history['cases'][2*index+1]
            state=row['result']['candidate']
            assert row['key']==metric['key']==side+'-source-dimensions'
            assert row['geometry']==entry['geometry']==original['cases'][2*index+1]['geometry']
            assert entry['initialTimeMs']==state['timeMs']==record['timeMs']
            assert entry['initialMusculotendonLengthMeters']==state['musculotendonLengthMeters']==measured['lengthMeters']
            assert entry['initialFiberLengthMeters']==state['fiberLengthMeters']
            assert metric['axialTendonForceNewtons']==state['forces']['tendonAxialForceNewtons']
            legs[side]=dict(lengthMeters=measured['lengthMeters'],velocityMetersPerSecond=measured['velocityMetersPerSecond'],
                initialFiberMeters=state['fiberLengthMeters'],initialTensionNewtons=metric['axialTendonForceNewtons'],
                oldFiberResidualNewtons=metric['oldFiberAtMeasuredLength']['residualNewtons'])
        assert all(c['passed'] for c in history['cases'])
        summary[name]=dict(bodyTimeMs=record['timeMs'],legs=legs,
            receiptSha256=digest(folder/'attachment.json'),populationSha256=digest(folder/'population.json'))
    assert summary['floor']['populationSha256']==summary['floor-repeat']['populationSha256']
    return dict(starts=summary,roots=20,sourceBodyManifest=BODY_HASH,sourceMuscleManifest=MUSCLE_HASH),[
        'input-controls.json','attachment-summary.json']


def floor_controls(pkg,status,proof):
    from native_active_feedback_analysis import checked_population_plan
    assert status['PassedTests']==40 and status['PassedAttachmentControls']==13
    cfg=read(pkg/'configuration.json')
    assert cfg['FloorControlStudy'] and cfg['ExpectedTestCases']==40
    counts={}
    for name,count in cfg['ExpectedTestMethods'].items():
        group=name.split('.')[-2]
        counts[group]=counts.get(group,0)+count
    assert counts==dict(NativeFloorAttachmentTests=13,NativeFeedbackSetupTests=7,MuscleInitialBalanceTests=20)
    checks.check_tests(pkg)
    motor=read(pkg/'fixture-evidence/population.json')
    sensory=read(pkg/'fixture-evidence/sensory.json')
    plan=checked_population_plan({k:motor[k] for k in ('canonicalJson','fingerprint')})
    assert motor['distinctMotorOwners']==len(plan['Bindings'])==294 and motor['originalRowsPerMuscle']==147
    assert not motor['neuronalTrajectoryAdvanced'] and not motor['standingQualified']
    assert sensory['originalInitialStateExact'] and sensory['originalFingerprint']==sensory['fingerprint']
    assert not sensory['sensoryTrajectoryAdvanced'] and not sensory['standingQualified']
    return dict(groups=counts,planSha256=motor['fingerprint'],sourceSha256=sensory['fingerprint'],
                embeddedFixturesOnly=True),['fixture-evidence/population.json','fixture-evidence/sensory.json']


def standing_controls(pkg,status,proof):
    cfg=read(pkg/'configuration.json')
    assert cfg['StandingControlStudy'] and not cfg['FloorControlStudy']
    assert status['PassedTests']==cfg['ExpectedTestCases']==35 and status['PassedStandingWindowControls']==14
    assert len(cfg['ExpectedTestMethods'])==27 and not status['IndependentCoupledAccuracyQualified']
    counts={}
    for name,count in cfg['ExpectedTestMethods'].items():
        group=name.split('.')[-2]
        counts[group]=counts.get(group,0)+count
    assert counts==dict(StandingBalanceEvidenceTests=12,UnityStandingTrialTests=9,UnityStandingWindowTests=14)
    checks.check_tests(pkg)
    return dict(groups=counts,fixtureControlsOnly=True,standingDemonstrated=False,
                recoveryDemonstrated=False),['test-results/focused.trx','focused-tests.log']


def ankle(pkg,status,proof):
    import ankle_moment_study as study
    cfg=read(pkg/'configuration.json')
    assert cfg['AnkleMomentStudy'] and status['TestExecutionAttempted']
    assert cfg['ExpectedAnkleControls']==status['PassedAnkleControls']==17
    log=(pkg/'ankle-controls.log').read_text(encoding='utf-8-sig')
    assert 'Ran 17 tests in ' in log and log.strip().endswith('OK')
    for key,(_,manifest,_,_) in study.SOURCES.items():
        study.p.checked_subset(pkg/key,manifest,study.inputs(key))
    result=read(pkg/'ankle-moments.json')
    assert result['controlsAndAccountingPassed'] and result['recordedPullSteps']==84
    assert result['passivePoses']==355 and result['pointApplications']==3696
    assert not any(result[k] for k in ('directGeneralizedTorqueQualified','activePullsInPassiveTrials',
        'neuronalRecruitmentQualified','physiologicalCalibrationQualified','standingQualified'))
    assert [r['muscle'] for r in result['responses']]==study.NAMES
    pulls=read(pkg/'projected-pulls.json')
    assert set(pulls)==set(study.PULLS) and pulls['quiet']==pulls['quiet-inspected']
    assert all(len(records)==7 for records in pulls.values())
    assert all(len(r['paths'])==10 for records in pulls.values() for r in records)
    assert result['commonPrePullGeometry']==pulls['quiet'][0]['directions']
    assert all(len(r['appliedXZNm'])==7 and len(r['signedDeltaSlots01Radians'])==9 for r in result['responses'])
    passive=read(pkg/'passive-geometry.json')
    assert {k:len(v)-1 for k,v in passive.items()}==study.PASSIVE
    assert passive['floor']==passive['floor-repeat']
    assert set(result['passiveResolvedCounts'])==set(passive)
    for case,groups in result['passiveResolvedCounts'].items():
        assert set(groups)=={'l1','l2','l5','r1','r2','r5'}
        for directions in groups.values():
            assert set(directions)=={'+X','-X','+Z','-Z'}
            assert all(0<=v<=len(passive[case]) for v in directions.values())
    return dict(pythonControls=17,pullSteps=84,passivePoses=355,
                projectedPullsSha256=digest(pkg/'projected-pulls.json'),
                passiveGeometrySha256=digest(pkg/'passive-geometry.json'),
                signedResponses=result['responses'],passiveCounts=result['passiveResolvedCounts']),[
        'ankle-controls.log','analyse.log','ankle-moments.json','projected-pulls.json','passive-geometry.json']


RUNS={
    'fbfc4a':('ankle-moments-20261214-fbfc4a','3a5fa5ea45e512d46c238f0fb7bd94785ba74727',ankle),
    '76a7dd':('standing-controls-20261214-76a7dd','58cf60b6b31671f77e3532d3ccbe5cc9233f99aa',standing_controls),
    'ac895c':('floor-controls-20261214-ac895c','ef5f4e0c59ee0629f5808e1133e92166972a56f5',floor_controls),
    '7aaee4':('sole-population-20261214-7aaee4','416c1bc9eb9b011d6d5679abc19953b29a35823d',attachment),
    'f730ad':('plantar-reader-20261214-f730ad','a1aae116e75433a8e08f65bd327a1f261cd66f4e',reader),
    '73a1d6':('feedback-cost-controls-20261214-73a1d6','5563bab79dc16123f2f4ff117a2d0391b2e06780',timing),
    '90f2d9':('feedback-storage-20261214-90f2d9','9d5a573d2393e9965d26e89d0bc0e0592f43116a',storage)
}


def review(key,manifest):
    name,revision,inspect=RUNS[key]
    pkg=Path('D:/DNNE-build-work')/name
    out=ROOT/'artifacts'/(name+'-review')
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists() and digest(pkg/'backup-manifest.json')==manifest
    assert Path(read(pkg/'backup-manifest.json')['Destination'])==backup.parent/name
    managed=['test-binaries.json','probe-binaries.json']
    binaries=[] if inspect in (reader,ankle) else ['probe-binaries.json'] if inspect is storage else managed
    proof=common.verify(pkg,binaries,revision)
    proof['verifiedGitFiles']=archive.source_archive(common,pkg,revision)
    assert proof['manifestSha256']==manifest
    status=read(pkg/'window-status.json')
    if binaries:
        assert status['ManagedRuntimePreserved'] and digest(pkg/'managed-runtime-before.json')==digest(pkg/'managed-runtime-after.json')
    for field in ('NoLiveMonitoring','ComponentChecksPassed','FrozenSourceAndBinariesPreserved'):
        assert status[field] is True
    for field in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','PhysiologicalFiringQualified','StandingQualified'):
        assert status[field] is False
    details,files=inspect(pkg,status,proof)
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
        originalStatus=status['Status'],passedCases=status.get('PassedTests'),measurements=details,standingQualified=False,
        physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for f in ['window-status.json',*files]:shutil.copyfile(pkg/f,out/Path(f).name)
    shutil.copyfile(__file__,out/Path(__file__).name)
    backup.mkdir();entries=[]
    for path in sorted(out.iterdir()):
        shutil.copyfile(path,backup/path.name);assert digest(path)==digest(backup/path.name)
        entries.append(dict(Path=path.name,Bytes=path.stat().st_size,Sha256=digest(path),LogByteSnapshot=False))
    report=json.dumps(dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries),indent=2)+'\n'
    for folder in (out,backup):(folder/'backup-manifest.json').write_text(report,encoding='utf-8')
    assert digest(out/'backup-manifest.json')==digest(backup/'backup-manifest.json')
    print(json.dumps(dict(name=name,verified=len(read(pkg/"backup-manifest.json")["Files"]),files=len(entries),reviewManifest=digest(out/'backup-manifest.json'))))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4 or sys.argv[1]!='--operator-reported-complete':
        raise SystemExit('Require a confirmed completed run suffix and its final manifest SHA256.')
    review(sys.argv[2],sys.argv[3].upper())

"""Freeze the actual active sensory / full motor population / Unity feedback run."""
import argparse
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import uuid
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
setup=module('native_active_setup',ROOT/'tools/native_feedback_setup_study.py')
previous=setup.previous;h,epoch=setup.h,setup.epoch
read,write,digest=h.read,h.write,h.digest
protect=module('native_active_protection',ROOT/'tools/native_articulated_head_study.py').protected_copy
BASE='35816a044d9d49370ebf6a557b43294a88712b8d'
REVIEW='native-feedback-setup-20261204-80b501-review'
FAILURE_REVIEW='native-active-feedback-20261204-ca873d-review'
FAILED_REVISION='03aed0ba014cc0663231770c9eddb6f3042957fa'
PLAYER=Path('D:/DNNE-build-work/named-muscle-native-20261123-998900')
POPULATION=Path('D:/DNNE-build-work/muscle-population-active-20261123-a212b5')
SENSORY=Path('D:/DNNE-build-work/native-canal-20261123-184323')
COUNTS=dict(setup.COUNTS,NativeFeedbackKeepaliveTests=6,NamedMuscleBridgeTests=28,NativeEvidenceTextArchiveTests=6);TOTAL=64
CASES=[dict(name='sensory-'+str(n),sensorySteps=n,muscleSubsteps=160) for n in (8192,16384)]
LIMITS=dict(nativePointMeters=2e-6,pathLengthMeters=2e-12,forceNewtons=1e-10)
EXPECTED=['tools/NativeMotorBridgeProbe/'+n+'.cs' for n in ('NativeActiveFeedbackStudy','NativeFeedbackKeepalive','NativeCanalMotorLoop','Program','NativeEvidenceTextArchive')]+[
    'tests/NeuralResonanceEngine.DNNE.Tests/'+n for n in ('NativeFeedbackKeepaliveTests.cs','NativeCanalMotorLoopTests.cs','NativeEvidenceTextArchiveTests.cs','NeuralResonanceEngine.DNNE.Tests.csproj')]
SCOPES=setup.SCOPES

def inventory():
    old=previous.motor.COUNTS
    try:
        previous.motor.COUNTS=COUNTS;result=previous.motor.inventory();assert sum(result.values())==TOTAL;return result
    finally:previous.motor.COUNTS=old

def source_scope(revision):
    changed=h.git('diff','--name-only',BASE,revision,'--',*SCOPES).splitlines();assert sorted(changed)==sorted(EXPECTED),changed
    project='tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj'
    addition='    <Compile Include="..\\..\\tools\\NativeMotorBridgeProbe\\NativeFeedbackKeepalive.cs" Link="NativeFeedbackKeepalive.cs" />\n'
    addition2=addition.replace('NativeFeedbackKeepalive','NativeEvidenceTextArchive')
    assert h.git('show',revision+':'+project).replace(addition,'').replace(addition2,'')==h.git('show',BASE+':'+project)
    changed_after=h.git('diff','--name-only',FAILED_REVISION,revision,'--',*SCOPES).splitlines()
    assert sorted(changed_after)==sorted(['tools/NativeMotorBridgeProbe/NativeActiveFeedbackStudy.cs',
        'tools/NativeMotorBridgeProbe/NativeEvidenceTextArchive.cs',
        'tests/NeuralResonanceEngine.DNNE.Tests/NativeEvidenceTextArchiveTests.cs',project]),changed_after
    fixture='tests/NeuralResonanceEngine.DNNE.Tests/NativeCanalMotorLoopTests.cs'
    text=h.git('show',BASE+':'+fixture)
    for old,new in (
        ('    sealed class Rig:IDisposable','    internal sealed class Rig:IDisposable'),
        ('internal NativeCanalMotorLoop Connect(NativeArticulatedHeadInput? head=null)=>new(Body,head??Head,Attachment,Sensory,Circuit,"L",Muscles,2,4);',
         'internal NativeCanalMotorLoop Connect(NativeArticulatedHeadInput? head=null,NativeFeedbackKeepalive? keepalive=null)=>new(Body,head??Head,Attachment,Sensory,Circuit,"L",Muscles,2,4,keepalive);')):
        assert text.count(old)==1;text=text.replace(old,new)
    assert text==h.git('show',revision+':'+fixture),'Existing test methods changed.'
    return changed

def prepare():
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    changed=source_scope(revision);methods=inventory()
    reviews=[REVIEW,FAILURE_REVIEW,'muscle-population-active-20261123-a212b5-review','shared-motor-anatomy-20261123-5001cd-review',
        'named-muscle-native-20261123-998900-review','native-canal-reanalysis-20261123-8dd5a0-review']
    for name in reviews:
        proof=read(ROOT/'artifacts'/name/'review.json');assert proof['operatorReportedCompletion']
    active=read(ROOT/'artifacts/muscle-population-active-20261123-a212b5-review/review.json')
    shared=read(ROOT/'artifacts/shared-motor-anatomy-20261123-5001cd-review/review.json')
    named=read(ROOT/'artifacts/named-muscle-native-20261123-998900-review/review.json')
    sensory=read(ROOT/'artifacts/native-canal-reanalysis-20261123-8dd5a0-review/review.json')
    assert active['activePopulationNumericalCriteriaPassed'] and active['candidateTraces']==active['independentReferences']==24
    assert shared['sharedMotorAnatomyChecksPassed'] and shared['fullPopulationPerSide']==147
    assert named['namedNativeForceAccountingPassed'] and named['verifiedPlayerFiles']==144
    assert sensory['savedAccountingPassed'] and sensory['originalFailurePreserved']
    failure=read(ROOT/'artifacts'/FAILURE_REVIEW/'review.json')
    assert failure['revision']==FAILED_REVISION and failure['originalStatus']=='FAILED' and failure['passedCases']==58
    assert failure['actualUnityExecuted'] and not failure['fullFeedbackAccountingQualified']
    prerequisite=read(ROOT/'artifacts'/REVIEW/'review.json')
    assert prerequisite['passedCases']==24 and prerequisite['savedArithmeticReproducedExactly'] and prerequisite['revision']==BASE
    assert prerequisite['initialization']['originalLoadedSensoryStateExact'] and prerequisite['initialization']['distinctDeclaredMotorCells']==294
    name='native-active-feedback-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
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
    for name in reviews:
        source=ROOT/'artifacts'/name;protect(source,package/'completed-reviews'/name,[e['Path'].replace('\\','/') for e in read(source/'backup-manifest.json')['Files']])
    names=[Path(e['Path']).relative_to(PLAYER).as_posix() for e in read(PLAYER/'player-files.json')]
    assert len(names)==144 and all(n.startswith('player/') for n in names)
    # Use the original qualified player, not a rebuild of newer Unity features.
    # Its host and shared wire decoder are unchanged; new optional loop owners
    # do not select the separate routed-knee candidate.
    compatible=['UnityWorld/Assets/NRE/Runtime/ArticulatedTendonWire.cs','UnityWorld/Assets/NRE/Runtime/MuscleHingeWire.cs',
        'tools/NativeMotorBridgeProbe/NativeArticulatedBody.cs']
    for name in compatible:assert (ROOT/name).read_text(encoding='utf-8-sig')==(PLAYER/'source'/name).read_text(encoding='utf-8-sig'),name
    player_source=[p.relative_to(PLAYER).as_posix() for p in (PLAYER/'source/UnityWorld/Assets/NRE').rglob('*.cs')]
    protect(PLAYER,package/'qualified-player',names+['player-files.json']+player_source+['source/tools/NativeMotorBridgeProbe/NativeArticulatedBody.cs'])
    protect(PLAYER,package/'original-input',['frame-review/mapped-lower-leg-paths.json','anatomical-input/binding-input.json','native/quiet/acknowledged.jsonl'])
    protect(POPULATION,package/'population-input',['population-dynamics-input.json'])
    protect(SENSORY,package/'sensory-input',['connected-input.json'])
    inputs=package/'inputs';inputs.mkdir()
    for source,target in [('original-input/frame-review/mapped-lower-leg-paths.json','mapping.json'),('original-input/anatomical-input/binding-input.json','binding.json'),
        ('original-input/native/quiet/acknowledged.jsonl','quiet.jsonl'),('population-input/population-dynamics-input.json','population.json'),('sensory-input/connected-input.json','sensory.json')]:
        shutil.copyfile(package/source,inputs/target)
    shutil.copyfile(package/'source/connectivity/dnne-connectivity.json',inputs/'connectivity.json')
    write(inputs/'protocol.json',dict(version='native-active-full-population-feedback-v1',bodyIntervals=8,cases=CASES))
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    write(package/'source-declaration.json',dict(baseRevision=BASE,candidateRevision=revision,changedFiles=changed,
        originalBiologicalKernelsUnchanged=True,existingTestMethodsUnchanged=True,keepaliveOptIn=True,
        readOnlyInitialMusclesExposed=True,populationRowsPerMuscle=147,distinctMotorOwners=294,
        qualifiedPlayerRevision=read(PLAYER/'configuration.json')['Revision'],unchangedNativeHostAndWire=compatible,
        losslessTextArchive=True,failedRevision=FAILED_REVISION,originalFailurePreserved=True,actualUnityFeedbackRequested=True,liveHostSelected=False,pendingRunsAccessed=False,completedReviews=reviews))
    (package/'owner-change.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=BASE,NativeActiveFeedbackStudy=True,LosslessTextArchive=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=methods,TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        PlayerRelativePath='qualified-player/player/DNNE Unity World.exe',VisibleNativePlayer=True,Cases=CASES,NativeLimits=LIMITS,
        BodyIntervalsPerCase=8,ExpectedNativeCases=2,ExpectedSensorySteps=393216,ExpectedNativePointForces=128,
        PrescribedNeuronalEvents=False,PrescribedTendonForces=False,LiveBrainAccessed=False,OldSavesLoaded=False,
        IndependentCoupledAccuracyQualified=False,PhysiologicalControlQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json')
    assert cfg['LosslessTextArchive'] and cfg['NativeActiveFeedbackStudy'] and cfg['NoLiveMonitoring'] and cfg['BaseRevision']==BASE
    assert cfg['ExpectedTestCases']==TOTAL and cfg['ExpectedClassCounts']==COUNTS and cfg['ExpectedTestMethods']==inventory()
    assert cfg['Cases']==CASES and cfg['NativeLimits']==LIMITS and cfg['VisibleNativePlayer']
    assert [cfg[k] for k in ('BodyIntervalsPerCase','ExpectedNativeCases','ExpectedSensorySteps','ExpectedNativePointForces')]==[8,2,393216,128]
    for key in ('PrescribedNeuronalEvents','PrescribedTendonForces','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalControlQualified','StandingQualified'):
        assert cfg[key] is False,key
    for entry in cfg['PackageFiles']:assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    declaration=read(package/'source-declaration.json')
    assert declaration['candidateRevision']==cfg['Revision'] and declaration['baseRevision']==BASE and sorted(declaration['changedFiles'])==sorted(EXPECTED)
    assert declaration['originalBiologicalKernelsUnchanged'] and declaration['existingTestMethodsUnchanged'] and declaration['keepaliveOptIn']
    assert declaration['readOnlyInitialMusclesExposed'] and declaration['populationRowsPerMuscle']==147 and declaration['distinctMotorOwners']==294
    assert declaration['losslessTextArchive'] and declaration['originalFailurePreserved'] and declaration['failedRevision']==FAILED_REVISION
    assert read(package/'completed-reviews'/FAILURE_REVIEW/'review.json')['originalStatus']=='FAILED'
    assert declaration['actualUnityFeedbackRequested'] and not declaration['liveHostSelected'] and not declaration['pendingRunsAccessed']
    assert read(package/'completed-reviews'/REVIEW/'review.json')['initialization']['originalLoadedSensoryStateExact']
    assert read(package/'inputs/protocol.json')==dict(version='native-active-full-population-feedback-v1',bodyIntervals=8,cases=CASES)
    print('Original player, complete muscle rows, active sensory state, actual neuronal kernels and fixed limits preserved. No model/test executed by preflight.',flush=True)

def check_tests(package):
    setup.preflight=preflight;setup.TOTAL=TOTAL;setup.COUNTS=COUNTS
    def capture(path,value):
        if Path(path).name=='analysis.json':
            value=dict(value,keepaliveCases=6,namedNativeHostCases=28)
            write(package/'setup-analysis.json',value)
        else:write(path,value)
    setup.write=capture;setup.check_tests(package)
    directory=package/'keepalive-evidence';assert {p.name for p in directory.iterdir()}=={'unchanged.jsonl','repeated.jsonl','lost.jsonl','loop.jsonl','loop-lost.jsonl'}
    expected={'unchanged':1,'repeated':3,'loop':4};checks=0
    for name,count in expected.items():
        records=[json.loads(line) for line in (directory/(name+'.jsonl')).read_text().splitlines()];assert len(records)==count
        for i,r in enumerate(records,1):
            assert r['Ordinal']==i and r['EndpointUnchanged'] and r['CommandResent'] is False
            a=json.loads(r['BeforeJson']);b=json.loads(r['AfterJson'])
            assert b['operation']=='inspect' and b['sequence']==a['sequence']+1
            for key in ('physicsStep','physicalTimeMs','stateJson','observationsJson','geometryJson'):assert a[key]==b[key],key
            checks+=1
    for name in ('lost','loop-lost'):
        records=[json.loads(line) for line in (directory/(name+'.jsonl')).read_text().splitlines()]
        assert len(records)==1 and records[0]['Failure'] and records[0]['InspectionCount']==0 and not records[0]['CommandResent']
    archive_controls=module('active_archive_controls',ROOT/'tools/native_evidence_text_controls.py').check(package)
    write(package/'analysis.json',dict(completed=True,passedCases=TOTAL,exactInitialStateControlsPassed=True,
        exactTextArchiveControlsPassed=True,archiveCases=6,archiveRejectionCases=len(archive_controls['independentRejections']),
        keepaliveCases=6,unchangedEndpointInspections=checks,lostReplyPrefixes=2,nativeUnityExecuted=False,standingQualified=False))
    print('All 64 component controls and independent text-archive readback passed; eight unchanged read-only inspections and two unretried losses retained. Actual Unity feedback is the next stage.',flush=True)

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','preflight','runtime','check-tests','native-analysis']);parser.add_argument('package',nargs='?',type=Path);args=parser.parse_args()
    if args.stage=='prepare':prepare()
    elif args.stage=='native-analysis':module('actual_feedback_analysis',ROOT/'tools/native_active_feedback_analysis.py').compare(args.package.resolve())
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[args.stage](args.package.resolve())

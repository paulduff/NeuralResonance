"""Freeze original-population/active-cell initialization checks; no live Unity run."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import gzip
import hashlib
import importlib.util
import json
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
previous=module('setup_previous_feedback',ROOT/'tools/native_feedback_study.py')
h,epoch=previous.h,previous.epoch
read,write,digest=h.read,h.write,h.digest
BASE='1b6689fd56166404f84ee2ddad37bd11f204430a'
REVIEW='native-feedback-20261204-6d9bfa-review'
COUNTS=dict(NativeFeedbackSetupTests=7,DescendingArborTests=6,NativeCanalMotorLoopTests=7,DeferredMotorBodyTests=4)
TOTAL=24
EXPECTED=['tools/NativeMotorBridgeProbe/'+name+'.cs' for name in ('NativeFeedbackPopulation','NativeActiveCanalSource')]+[
    'tests/NeuralResonanceEngine.DNNE.Tests/'+name for name in ('NeuralResonanceEngine.DNNE.Tests.csproj',
    'NativeFeedbackSetupTests.cs','Fixtures/NativeFeedbackPopulationSource.json','Fixtures/NativeActiveCanalSource.json')]
SCOPES=['src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','connectivity','tools/NativeMotorBridgeProbe','tests']

def inventory():
    old=previous.motor.COUNTS
    try:
        previous.motor.COUNTS=COUNTS;result=previous.motor.inventory();assert sum(result.values())==TOTAL;return result
    finally:previous.motor.COUNTS=old

def source_scope(revision):
    changed=h.git('diff','--name-only',BASE,revision,'--',*SCOPES).splitlines();assert sorted(changed)==sorted(EXPECTED),changed
    project='tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj'
    original=h.git('show',BASE+':'+project);candidate=h.git('show',revision+':'+project)
    added=[f'    <Compile Include="..\\..\\tools\\NativeMotorBridgeProbe\\{n}.cs" Link="{n}.cs" />' for n in ('NativeFeedbackPopulation','NativeActiveCanalSource')]
    added += [f'    <EmbeddedResource Include="Fixtures\\{n}.json" LogicalName="{n}.json" />' for n in ('NativeFeedbackPopulationSource','NativeActiveCanalSource')]
    for line in added:assert candidate.count(line)==1;candidate=candidate.replace(line+'\n','')
    assert candidate==original,'Existing test project changed beyond the four declared new inclusions.'
    return changed

def prepare():
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    changed=source_scope(revision);methods=inventory()
    review=ROOT/'artifacts'/REVIEW;mirror=Path('D:/DNNE-desktop-runs/UnityWorld')/REVIEW
    assert digest(review/'backup-manifest.json')==digest(mirror/'backup-manifest.json')
    for entry in read(review/'backup-manifest.json')['Files']:
        assert digest(review/entry['Path'])==digest(mirror/entry['Path'])==entry['Sha256']
    proof=read(review/'review.json')
    assert proof['operatorReportedCompletion'] and proof['passedCases']==415 and proof['savedArithmeticReproducedExactly']
    assert proof['revision']==BASE and proof['nativeUnityExecuted'] is False and proof['standingQualified'] is False
    name='native-feedback-setup-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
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
    shutil.copytree(review,package/'completed-review')
    write(package/'source-declaration.json',dict(baseRevision=BASE,candidateRevision=revision,changedFiles=changed,
        originalBiologicalKernelsUnchanged=True,existingTestsUnchanged=True,populationRowsPerMuscle=147,
        distinctMotorOwners=294,activeSensoryInitializationOnly=True,liveHostSelected=False,pendingRunsAccessed=False,
        completedReviewManifestSha256=digest(review/'backup-manifest.json')))
    (package/'owner-change.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=BASE,NativeFeedbackSetupStudy=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=methods,TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        NativeUnityExecuted=False,ActiveSensoryTrajectoryExecuted=False,FullPopulationTrajectoryExecuted=False,
        LiveBrainAccessed=False,OldSavesLoaded=False,PhysiologicalFiringQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json')
    assert cfg['NativeFeedbackSetupStudy'] and cfg['NoLiveMonitoring'] and cfg['BaseRevision']==BASE
    assert cfg['ExpectedTestCases']==TOTAL and cfg['ExpectedClassCounts']==COUNTS and cfg['ExpectedTestMethods']==inventory()
    for key in ('NativeUnityExecuted','ActiveSensoryTrajectoryExecuted','FullPopulationTrajectoryExecuted','LiveBrainAccessed','OldSavesLoaded','PhysiologicalFiringQualified','StandingQualified'):
        assert cfg[key] is False,key
    for entry in cfg['PackageFiles']:assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    declaration=read(package/'source-declaration.json')
    assert declaration['candidateRevision']==cfg['Revision'] and declaration['baseRevision']==BASE
    assert sorted(declaration['changedFiles'])==sorted(EXPECTED)
    assert declaration['originalBiologicalKernelsUnchanged'] and declaration['existingTestsUnchanged']
    assert declaration['populationRowsPerMuscle']==147 and declaration['distinctMotorOwners']==294 and declaration['activeSensoryInitializationOnly']
    assert not declaration['liveHostSelected'] and not declaration['pendingRunsAccessed']
    assert digest(package/'completed-review/backup-manifest.json')==declaration['completedReviewManifestSha256']
    print('Completed 415-case review, original parameter rows, loaded sensory state and numerical/runtime inputs preserved. No model/test executed by preflight.',flush=True)

def check_tests(package):
    preflight(package);cfg=read(package/'configuration.json')
    ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'};tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)}
    results=tree.findall('.//t:UnitTestResult',ns);counts=Counter()
    for row in results:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];counts[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(results)==TOTAL and dict(counts)==cfg['ExpectedTestMethods']
    previous.check_arbor(package)
    population=read(package/'setup-evidence/population.json');sensory=read(package/'setup-evidence/sensory.json')
    assert hashlib.sha256(population['canonicalJson'].encode()).hexdigest().upper()==population['fingerprint']
    plan=json.loads(population['canonicalJson'])
    assert len(plan['Rows'])==147 and len(plan['Bindings'])==294 and len(plan['Muscles'])==2
    assert [m['MuscleId'] for m in plan['Muscles']]==['tibant_l','tibant_r']
    assert all(len(m['Units'])==147 for m in plan['Muscles'])
    assert len({b['Motor']['Instance'] for b in plan['Bindings']})==294
    assert population['distinctMotorOwners']==294 and population['originalRowsPerMuscle']==147
    assert population['neuronalTrajectoryAdvanced'] is False and population['standingQualified'] is False
    assert sensory['fingerprint']==sensory['originalFingerprint'] and sensory['originalInitialStateExact']
    assert sensory['initialState']['completedSteps']==0 and sensory['sensoryTrajectoryAdvanced'] is False
    fixture=read(package/'source/tests/NeuralResonanceEngine.DNNE.Tests/Fixtures/NativeActiveCanalSource.json')
    assert sensory['initialState']==fixture['originalInitial']['neuronal']
    with gzip.open(package/'native-feedback-evidence/peer-loop.jsonl.gz','rt',encoding='utf-8') as stream:frames=[json.loads(line) for line in stream]
    assert len(frames)==9 and frames[-1]['Final']['CompletedIntervals']==2 and frames[-1]['Final']['Failure'] is None
    for row in frames[:-1]:assert hashlib.sha256(row['CanonicalJson'].encode()).hexdigest().upper()==row['Sha256']
    write(package/'analysis.json',dict(completed=True,passedCases=TOTAL,newInitializationCases=7,retainedOwnerCases=17,
        originalRowsPerMuscle=147,distinctDeclaredMotorCells=294,originalLoadedSensoryStateExact=True,
        originalSensoryFingerprintExact=True,activeSensoryTrajectoryExecuted=False,fullPopulationTrajectoryExecuted=False,
        nativeUnityExecuted=False,physiologicalFiringQualified=False,standingQualified=False))
    print('All 24 controls passed; 294 distinct motor declarations retain every source muscle row, and active sensory initialization matches the original native capture. No full-population trajectory or Unity feedback qualification.',flush=True)

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','preflight','runtime','check-tests']);parser.add_argument('package',nargs='?',type=Path);args=parser.parse_args()
    if args.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[args.stage](args.package.resolve())

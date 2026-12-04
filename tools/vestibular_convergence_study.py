"""Freeze mixed vestibular source ownership; no pending capture access."""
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


def inventory():
    prior=h.COUNTS
    try:h.COUNTS=COUNTS;return h.inventory()
    finally:h.COUNTS=prior

def prepare():
    assert not h.git('status','--porcelain'),'Commit a clean candidate first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    base=h.git('rev-parse',BASE);changed=h.git('diff','--name-only',base,revision,'--',*SCOPES).splitlines()
    assert sorted(changed)==sorted(EXPECTED),changed
    name='vestibular-convergence-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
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
    original=subprocess.check_output(['git','show',base+':'+ORIGINAL],cwd=ROOT)
    (package/'original-canal-owner.cs').write_bytes(original)
    assert digest(package/'original-canal-owner.cs')==ORIGINAL_SHA
    assert reference_source(original.decode('utf-8-sig'),base)==(package/'source'/REFERENCE).read_text(encoding='utf-8-sig')
    write(package/'source-declaration.json',dict(baseRevision=base,candidateRevision=revision,changedFiles=changed,
        originalBiologicalKernelsUnchanged=True,originalNativeBodyUnchanged=True,existingTestMethodsUnchanged=True,
        sharedReceivingOwner=True,originalCanalReferencePreserved=True,pendingCaptureAccessed=False,
        modelParameters='Original neuronal kernels; passive analytic crossing controls and diagnostic otolith gains; no anatomical calibration or native mixed selection.'))
    (package/'owner-change.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--',*SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=base,VestibularConvergenceStudy=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=inventory(),TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        NewControls=17,ExistingControls=244,NativeUnityExecuted=False,PhysiologicalCalibrationQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json');assert cfg['VestibularConvergenceStudy'] and cfg['NoLiveMonitoring'] and cfg['ExpectedTestCases']==TOTAL
    assert cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedClassCounts']==COUNTS
    assert (cfg['NewControls'],cfg['ExistingControls'])==(17,244)
    for entry in cfg['PackageFiles']:assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    d=read(package/'source-declaration.json')
    assert d['candidateRevision']==cfg['Revision'] and sorted(d['changedFiles'])==sorted(EXPECTED)
    assert all(d[k] for k in ('originalBiologicalKernelsUnchanged','originalNativeBodyUnchanged','existingTestMethodsUnchanged','sharedReceivingOwner','originalCanalReferencePreserved'))
    assert not d['pendingCaptureAccessed']
    assert digest(package/'original-canal-owner.cs')==ORIGINAL_SHA
    original=(package/'original-canal-owner.cs').read_text(encoding='utf-8-sig')
    assert reference_source(original,cfg['BaseRevision'])==(package/'source'/REFERENCE).read_text(encoding='utf-8-sig')
    print('Original biological kernels, canal reference and declared shared-owner changes preserved; runtime verified. No model/test or pending capture accessed by preflight.',flush=True)

def check_tests(package):
    cfg=read(package/'configuration.json');ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'}
    tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)};counts=Counter()
    results=tree.findall('.//t:UnitTestResult',ns)
    for row in results:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];counts[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(results)==TOTAL and dict(counts)==cfg['ExpectedTestMethods']
    write(package/'analysis.json',dict(completed=True,passedCases=TOTAL,newMixedControls=17,existingRegressions=244,originalCanalEquivalenceCases=6,
        componentOwnershipPassed=True,physiologicalCalibrationQualified=False,independentCoupledAccuracyQualified=False,
        actualNativeGravityIntegrationQualified=False,liveBrainAuthorityQualified=False,standingQualified=False))
    print('All 261 component cases passed, including six exact original-canal comparisons. Mixed source contact delivery is separate from physiological firing, native coupling and standing.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','preflight','runtime','check-tests']);p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[a.stage](a.package.resolve())

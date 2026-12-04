"""Freeze opt-in measured-head/otolith sensory controls; no pending capture access."""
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
h=module('otolith_component_helpers',ROOT/'tools/native_avatar_tendon_study.py')
epoch=module('otolith_runtime_helpers',ROOT/'tools/fresh_motor_epoch_study.py')
read,write,digest=h.read,h.write,h.digest
BASE='19d229e'
COUNTS=dict(OtolithAfferentInputTests=20,CanalAfferentInputTests=25,ClockedVestibularMechanicsTests=16,
    VestibularBundleInputTests=25,SkullKinematicsTests=12,AfferentEventObserverTests=20,ObservedAfferentIngressTests=20)
TOTAL=138
SCOPES=['src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','connectivity','tools/NativeMotorBridgeProbe','tests']
EXPECTED=['src/NRE.SimAvatar/AvatarOtolithAfferentInput.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/OtolithAfferentInputTests.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/CanalAfferentInputTests.cs']
FIXTURE='tests/NeuralResonanceEngine.DNNE.Tests/CanalAfferentInputTests.cs'

def inventory():
    prior=h.COUNTS
    try:h.COUNTS=COUNTS;return h.inventory()
    finally:h.COUNTS=prior

def prepare():
    assert not h.git('status','--porcelain'),'Commit a clean candidate first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    base=h.git('rev-parse',BASE);changed=h.git('diff','--name-only',base,revision,'--',*SCOPES).splitlines()
    assert sorted(changed)==sorted(EXPECTED),changed
    old=h.git('show',base+':'+FIXTURE);new=h.git('show',revision+':'+FIXTURE)
    assert old.count('private static AvatarVestibularAfferentDynamics Model(')==1
    assert old.replace('private static AvatarVestibularAfferentDynamics Model(','internal static AvatarVestibularAfferentDynamics Model(')==new
    name='otolith-afferent-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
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
    write(package/'source-declaration.json',dict(baseRevision=base,candidateRevision=revision,changedFiles=changed,
        originalBiologicalKernelsUnchanged=True,originalNativeBodyUnchanged=True,existingTestMethodsUnchanged=True,
        fixtureHelperAccessOnly=True,optionalOtolithOwner=True,pendingCaptureAccessed=False,
        modelParameters='Explicit diagnostic gains and existing passive/active fixtures; no anatomical calibration or runtime preset.'))
    (package/'owner-change.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--',*SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=base,OtolithAfferentStudy=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=inventory(),TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        NewControls=20,ExistingControls=118,NativeUnityExecuted=False,PhysiologicalCalibrationQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json');assert cfg['OtolithAfferentStudy'] and cfg['NoLiveMonitoring'] and cfg['ExpectedTestCases']==TOTAL
    assert cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedClassCounts']==COUNTS
    assert (cfg['NewControls'],cfg['ExistingControls'])==(20,118)
    for entry in cfg['PackageFiles']:assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    d=read(package/'source-declaration.json')
    assert d['candidateRevision']==cfg['Revision'] and sorted(d['changedFiles'])==sorted(EXPECTED)
    assert all(d[k] for k in ('originalBiologicalKernelsUnchanged','originalNativeBodyUnchanged','existingTestMethodsUnchanged','fixtureHelperAccessOnly','optionalOtolithOwner'))
    assert not d['pendingCaptureAccessed']
    print('Original skull, otolith and cellular equations preserved; explicit owner/test changes and runtime verified. No model/test or pending capture accessed by preflight.',flush=True)

def check_tests(package):
    cfg=read(package/'configuration.json');ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'}
    tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)};counts=Counter()
    results=tree.findall('.//t:UnitTestResult',ns)
    for row in results:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];counts[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(results)==TOTAL and dict(counts)==cfg['ExpectedTestMethods']
    write(package/'analysis.json',dict(completed=True,passedCases=TOTAL,newOtolithControls=20,existingRegressions=118,
        componentOwnershipPassed=True,physiologicalCalibrationQualified=False,independentCoupledAccuracyQualified=False,
        actualNativeGravityIntegrationQualified=False,liveBrainAuthorityQualified=False,standingQualified=False))
    print('All 138 component cases passed. Declared gravity-to-cell input is checked; anatomical calibration, joined native feedback and standing remain separate.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','preflight','runtime','check-tests']);p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[a.stage](a.package.resolve())

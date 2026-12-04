"""Freeze fixed hip attachment qualification; never access a pending capture."""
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
r=module('hip_inventory',ROOT/'tools/recurrent_body_study.py');h,epoch=r.h,r.epoch
read,write,digest=h.read,h.write,h.digest
protect=module('hip_input_copy',ROOT/'tools/native_articulated_head_study.py').protected_copy
BASE='58cf08f'
COUNTS=dict(HipMuscleFrameTests=19,MuscleAnatomicalFrameTests=25);TOTAL=44
SCOPES=['src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','connectivity','tools/NativeMotorBridgeProbe','tests']
EXPECTED=['src/NRE.SimAvatar/AvatarHipMuscleFrameMap.cs','src/NRE.SimAvatar/AvatarMuscleFrameMap.cs',
    'tests/NeuralResonanceEngine.DNNE.Tests/HipMuscleFrameTests.cs','tests/NeuralResonanceEngine.DNNE.Tests/Fixtures/HipAnatomicalInput.json',
    'tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj']
def inventory():
    old=r.COUNTS
    try:r.COUNTS=COUNTS;return r.inventory()
    finally:r.COUNTS=old
def prepare():
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    base=h.git('rev-parse',BASE);changed=h.git('diff','--name-only',base,revision,'--',*SCOPES).splitlines()
    assert sorted(changed)==sorted(EXPECTED),changed
    project='tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj'
    line='    <EmbeddedResource Include="Fixtures\\HipAnatomicalInput.json" LogicalName="HipAnatomicalInput.json" />\n'
    assert h.git('show',revision+':'+project).replace(line,'')==h.git('show',base+':'+project)
    name='hip-muscle-mapping-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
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
    inputs=ROOT/'artifacts/hip-anatomy-input-20261204'
    protect(inputs,package/'hip-input',[e['Path'].replace('\\','/') for e in read(inputs/'backup-manifest.json')['Files']])
    lower=ROOT/'artifacts/lower-leg-anatomy-input-20261123'
    protect(lower,package/'anatomical-input',['binding-input.json'])
    assert read(package/'source/tests/NeuralResonanceEngine.DNNE.Tests/Fixtures/HipAnatomicalInput.json')==read(package/'hip-input/binding-input.json')
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    write(package/'source-declaration.json',dict(baseRevision=base,candidateRevision=revision,changedFiles=changed,
        originalBiologicalKernelsUnchanged=True,originalNativeBodyUnchanged=True,optionalMappingOnly=True,pendingCaptureAccessed=False))
    (package/'mapping-change.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--',*SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=base,HipMuscleMappingStudy=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=inventory(),TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        HipMuscles=14,HipPoints=30,ExistingLowerLegPoints=44,PointAllowanceMeters='1e-12',ReferenceAllowanceMeters='1e-60',
        NativeUnityExecuted=False,AnatomicalCalibrationQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)
def preflight(package):
    cfg=read(package/'configuration.json');assert cfg['HipMuscleMappingStudy'] and cfg['NoLiveMonitoring'] and cfg['ExpectedTestCases']==TOTAL
    assert cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedClassCounts']==COUNTS
    assert (cfg['HipMuscles'],cfg['HipPoints'],cfg['ExistingLowerLegPoints'])==(14,30,44)
    assert (cfg['PointAllowanceMeters'],cfg['ReferenceAllowanceMeters'])==('1e-12','1e-60')
    for entry in cfg['PackageFiles']:assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    declaration=read(package/'source-declaration.json');assert declaration['candidateRevision']==cfg['Revision'] and sorted(declaration['changedFiles'])==sorted(EXPECTED)
    assert declaration['originalBiologicalKernelsUnchanged'] and declaration['originalNativeBodyUnchanged'] and declaration['optionalMappingOnly'] and not declaration['pendingCaptureAccessed']
    assert read(package/'source/tests/NeuralResonanceEngine.DNNE.Tests/Fixtures/HipAnatomicalInput.json')==read(package/'hip-input/binding-input.json')
    print('Original anatomical points, native landmarks and dependency identities preserved; no model/test or pending capture accessed by preflight.',flush=True)
def check_tests(package):
    cfg=read(package/'configuration.json');ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'};tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)};counts=Counter()
    results=tree.findall('.//t:UnitTestResult',ns)
    for row in results:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];counts[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(results)==TOTAL and dict(counts)==cfg['ExpectedTestMethods']
    write(package/'analysis.json',dict(completed=True,passedCases=TOTAL,hipControls=19,existingMappingControls=25,nativeUnityExecuted=False,standingQualified=False))
def reference(package):
    module('hip_reference',ROOT/'tools/hip_muscle_reference.py').compare(package)
    module('hip_lower_leg_regression',ROOT/'tools/muscle_frame_reference.py').compare(package)
if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','preflight','runtime','check-tests','reference']);parser.add_argument('package',nargs='?',type=Path);args=parser.parse_args()
    if args.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests,'reference':reference})[args.stage](args.package.resolve())

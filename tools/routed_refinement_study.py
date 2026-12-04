"""Freeze native temporal refinement; no access to pending neuronal studies."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import importlib.util
import hashlib
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
BASE='a982b7d'
ORIGINAL=Path('D:/DNNE-build-work/native-routed-motion-20261204-c63ffb')
SPATIAL=Path('D:/DNNE-build-work/routed-spatial-20261204-f3f458')
REFINEMENT=Path('D:/DNNE-build-work/routed-refinement-20261204-f7e53f')
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
old=module('refinement_original_package',ROOT/'tools/native_routed_study.py')
h=old.h;read,write,digest=old.read,old.write,old.digest
epoch=module('refinement_managed_runtime',ROOT/'tools/fresh_motor_epoch_study.py')
sp=module('refinement_numerical_runtime',ROOT/'tools/routed_spatial_study.py')
matrix=module('refinement_protocol',ROOT/'tools/routed_refinement_protocol.py').matrix
COUNTS=dict(RoutedMuscleStepScheduleTests=12,SolutionManifestTests=1);h.COUNTS=COUNTS
CHANGED=sorted(['UnityWorld/Assets/NRE/Runtime/'+n for n in ('RoutedMuscleNativeQualification.cs','WorldController.cs','RoutedMuscleStepSchedule.cs','RoutedMuscleStepSchedule.cs.meta')]+[
    'tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj','tests/NeuralResonanceEngine.DNNE.Tests/RoutedMuscleStepScheduleTests.cs'])

def prepare(finer=False):
    plan=matrix(finer)
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    changed=sorted(h.git('diff','--name-only',BASE,revision,'--','src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','tests','tools/NativeMotorBridgeProbe').splitlines())
    assert changed==CHANGED,changed
    methods=h.inventory();assert sum(methods.values())==13
    name=('routed-finer-' if finer else 'routed-refinement-')+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    package=Path('D:/DNNE-build-work')/name;backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not package.exists() and not backup.exists();package.mkdir()
    subprocess.run(['git','archive','--format=zip','--output='+str(package/'source.zip'),revision],cwd=ROOT,check=True)
    with ZipFile(package/'source.zip') as archive:
        for e in archive.infolist():
            p=PurePosixPath(e.filename);assert not p.is_absolute() and '..' not in p.parts and ':' not in e.filename and '\\' not in e.filename
            assert ((e.external_attr>>16)&0o170000)!=0o120000
            target=package/'source'/p
            if e.is_dir():target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream:stream.write(archive.read(e))
    write(package/'unity-avatar-inputs.json',old.metadata.freeze_avatar_assets(ROOT/'UnityWorld',package/'source/UnityWorld'))
    write(package/'unity-metadata.json',old.metadata.validate(package/'source/UnityWorld'))
    protect=module('refinement_protected_inputs',ROOT/'tools/native_articulated_head_study.py').protected_copy
    for source,destination in [(ROOT/'artifacts/routed-spatial-20261204-f3f458-review','spatial-review'),
        (ROOT/'artifacts/native-routed-motion-20261204-c63ffb-review','failure-review'),
        (ROOT/'artifacts/routed-muscle-path-20261123-61820b-review','geometry-review')]:
        protect(source,package/destination,[e['Path'].replace('\\','/') for e in read(source/'backup-manifest.json')['Files']])
    names=['source.zip','configuration.json','window-status.json','analysis-original.json','analysis-bent-knees.json']
    names += [e['Path'].replace('\\','/') for e in read(ORIGINAL/'backup-manifest.json')['Files'] if e['Path'].replace('\\','/').startswith('native/') and e['Path'].endswith('.json')]
    protect(ORIGINAL,package/'capture',names)
    protect(SPATIAL,package/'spatial-reference-source',['source/tools/routed_spatial_reference.py','spatial-controls.json'])
    protect(ROOT/'artifacts/cylinder-reference-dependency-20261123',package/'reference-dependency',['mpmath-1.3.0-py3-none-any.whl','pypi-1.3.0.json','provenance.json'])
    if finer:
        review=ROOT/'artifacts/routed-refinement-20261204-f7e53f-review'
        protect(review,package/'refinement-review',[e['Path'].replace('\\','/') for e in read(review/'backup-manifest.json')['Files']])
        replay=['source.zip','configuration.json','window-status.json','analysis.json']
        replay += [e['Path'].replace('\\','/') for e in read(REFINEMENT/'backup-manifest.json')['Files'] if e['Path'].replace('\\','/').startswith('native/n4/') and e['Path'].endswith('.json')]
        protect(REFINEMENT,package/'refinement-capture',replay)
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'));unity=Path('C:/Program Files/Unity/Hub/Editor/6000.3.19f1/Editor/Unity.exe')
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=h.git('rev-parse',BASE),ChangedModelAndTestFiles=changed,
        NoLiveMonitoring=True,RoutedRefinementStudy=True,FinerRefinement=finer,PrescribedForces=True,BackupDestination=str(backup),
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),NumericalRuntime=sp.numerical_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),UnityExecutable=str(unity),UnityExecutableSha256=digest(unity),UnityVersion='6000.3.19f1',
        UnityBuildWorkspace=str(package.with_name(name+'-unity-build')),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        ExpectedTestCases=13,ExpectedTestMethods=methods,TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        ExpectedAnalysisControls=6,ExpectedSpatialControls=12,AvatarBuildInputChecks=8,ReusedGeometryCases=169,
        Cases=old.CASES,Limits=old.LIMITS,OriginalFailedStudy=str(ORIGINAL),OriginalBoundsChanged=False,**plan,
        ExactReplayExclusions=['native process instance identifiers','bodyJson.timestampMs wall clock','contactsJson[].timestampMs wall clock'],
        LiveBrainAccessed=False,OldSavesLoaded=False,IndependentCoupledAccuracyQualified=False,AnatomicalCalibrationQualified=False,NeuronalAuthorityQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json')
    assert cfg['RoutedRefinementStudy'] and cfg['NoLiveMonitoring'] and cfg['PrescribedForces']
    assert cfg['ChangedModelAndTestFiles']==CHANGED and cfg['Cases']==old.CASES
    plan=matrix(cfg['FinerRefinement']);assert all(cfg[k]==v for k,v in plan.items())
    assert cfg['Limits']==old.LIMITS and cfg['ExpectedTestCases']==13 and cfg['ExpectedTestMethods']==h.inventory()
    assert [cfg[k] for k in ('ExpectedAnalysisControls','ExpectedSpatialControls','AvatarBuildInputChecks','ReusedGeometryCases')]==[6,12,8,169]
    for key in ('OriginalBoundsChanged','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','AnatomicalCalibrationQualified','NeuronalAuthorityQualified','StandingQualified'):assert cfg[key] is False
    for e in cfg['PackageFiles']:assert digest(package/e['Path'])==e['Sha256'],e['Path']
    for name in ('Python','Dotnet','Unity'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime() and cfg['NumericalRuntime']==sp.numerical_runtime()
    wheel=package/'reference-dependency/mpmath-1.3.0-py3-none-any.whl'
    assert digest(wheel)=='A0B2B9FE80BBCD81A6647FF13108738CFB482D481D826CC0E02F5B35E5C88D2C'
    import mpmath
    parent=Path(mpmath.__file__).parent.parent
    with ZipFile(wheel) as archive:
        expected={e.filename:hashlib.sha256(archive.read(e)).hexdigest().upper() for e in archive.infolist() if e.filename.startswith('mpmath/') and e.filename.endswith('.py')}
    assert expected=={Path(e['Path']).relative_to(parent).as_posix():e['Sha256'] for e in cfg['NumericalRuntime']['files']}
    assert old.metadata.validate(package/'source/UnityWorld')==read(package/'unity-metadata.json')
    assert old.metadata.avatar_assets(package/'source/UnityWorld')==read(package/'unity-avatar-inputs.json')
    assert read(package/'failure-review/review.json')['originalFailurePreserved'] and read(package/'capture/window-status.json')['Status']=='FAILED'
    proof=read(package/'spatial-review/review.json');assert proof['operatorReportedCompletion'] and proof['savedArithmeticReproducedExactly'] and proof['passedSpatialPaths']==196 and proof['passedPowerRecords']==98
    if cfg['FinerRefinement']:
        prior=read(package/'refinement-review/review.json')
        assert prior['operatorReportedCompletion'] and prior['savedArithmeticReproducedExactly'] and prior['nativeCases']==28 and prior['forceAccountingPassed']
        assert prior['originalBothPosesReplayExact'] and prior['originalFailurePreserved'] and prior['finestOriginalIdealHingeBoundsPassed'] is False
        assert read(package/'refinement-capture/window-status.json')['Status']=='DIAGNOSTICS_COMPLETE'
    geometry=read(package/'geometry-review/review.json');assert geometry['operatorReportedCompletion'] and geometry['routedAssemblyChecksPassed'] and geometry['passedManagedTests']==169
    assert (ROOT/'tools/routed_spatial_reference.py').read_text(encoding='utf-8-sig')==(package/'spatial-reference-source/source/tools/routed_spatial_reference.py').read_text(encoding='utf-8-sig')
    for script,target in [('prepare-unity-routed-path.py','RoutedMusclePathGeometry.cs'),('prepare-unity-cylinder-paths.py','CylinderMusclePathGeometry.cs'),('prepare-unity-patellar-path.py','PatellarPathGeometry.cs')]:
        assert module('refinement_parity_'+target,ROOT/'tools'/script).generate(ROOT)==(ROOT/'UnityWorld/Assets/NRE/Runtime'/target).read_text(encoding='utf-8-sig')
    print('Frozen subdivisions, original force limits, completed failure/spatial evidence and dependencies verified. No model/test or pending neuronal run accessed by preflight.',flush=True)

def check_tests(package):
    cfg=read(package/'configuration.json');epoch.runtime(package);ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'}
    tree=ET.parse(package/'test-results/focused.trx');definitions={r.attrib['id']:r.find('t:TestMethod',ns).attrib for r in tree.findall('.//t:UnitTest',ns)}
    rows=tree.findall('.//t:UnitTestResult',ns);actual=Counter()
    for row in rows:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];actual[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(rows)==13 and dict(actual)==cfg['ExpectedTestMethods']==h.inventory()
    write(package/'schedule-controls.json',dict(passed=True,testCases=13,exactMethodMultiplicity=True,modelsExecuted=False))

def controls(package):
    module('refinement_controls',ROOT/'tools/routed_refinement_controls.py').controls(package)
    module('refinement_spatial_controls',ROOT/'tools/routed_spatial_reference.py').controls(package)
def analyse(package):
    assert read(package/'schedule-controls.json')['passed']
    module('refinement_analysis',ROOT/'tools/routed_refinement_analysis.py').compare(package)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must remain enabled.')
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','preflight','runtime','check-tests','controls','analyse']);p.add_argument('package',nargs='?',type=Path);p.add_argument('--finer',action='store_true');a=p.parse_args()
    if a.finer and a.stage!='prepare':p.error('--finer is only an explicit preparation choice; execution uses the frozen configuration.')
    if a.stage=='prepare':prepare(a.finer)
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests},controls=controls,analyse=analyse)[a.stage](a.package.resolve())

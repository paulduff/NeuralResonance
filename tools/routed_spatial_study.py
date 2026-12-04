"""Freeze a diagnosis of saved routed motion; never rerun the body."""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.util
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import uuid
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
ORIGINAL=Path('D:/DNNE-build-work/native-routed-motion-20261204-c63ffb')
ORIGINAL_REVISION='cce4df37808a2905e269b320c5e62598092178ff'
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=module('spatial_package_helpers',ROOT/'tools/native_avatar_tendon_study.py')
read,write,digest=h.read,h.write,h.digest
def numerical_runtime():
    import mpmath
    assert mpmath.__version__=='1.3.0' and mpmath.libmp.BACKEND=='python'
    root=Path(mpmath.__file__).parent
    return dict(version=mpmath.__version__,backend=mpmath.libmp.BACKEND,files=[dict(Path=str(p),Sha256=digest(p)) for p in sorted(root.rglob('*.py'))])
def prepare():
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    assert not h.git('diff','--name-only',ORIGINAL_REVISION,revision,'--','src','Structures','Protocol','Shared.Contracts','ControlProgram','tests','UnityWorld'),'Original model/fixture source must remain unchanged.'
    name='routed-spatial-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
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
    protect=module('spatial_protected_copy',ROOT/'tools/native_articulated_head_study.py').protected_copy
    review=ROOT/'artifacts'/(ORIGINAL.name+'-review')
    protect(review,package/'failure-review',[e['Path'].replace('\\','/') for e in read(review/'backup-manifest.json')['Files']])
    manifest=read(ORIGINAL/'backup-manifest.json')
    names=['source.zip','configuration.json','window-status.json','analysis-original.json','analysis-bent-knees.json','analyse.log','native-exits.json']
    names += [e['Path'].replace('\\','/') for e in manifest['Files'] if e['Path'].replace('\\','/').startswith('native/') and e['Path'].endswith('.json')]
    protect(ORIGINAL,package/'capture',names)
    protect(ROOT/'artifacts/cylinder-reference-dependency-20261123',package/'reference-dependency',['mpmath-1.3.0-py3-none-any.whl','pypi-1.3.0.json','provenance.json'])
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    python=Path(sys.executable)
    write(package/'configuration.json',dict(Revision=revision,BackupDestination=str(backup),NoLiveMonitoring=True,
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),NumericalRuntime=numerical_runtime(),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        OriginalPackage=str(ORIGINAL),OriginalRevision=ORIGINAL_REVISION,OriginalManifestSha256=digest(ORIGINAL/'backup-manifest.json'),
        ExpectedControlTests=12,ExpectedPathRecords=196,ExpectedPowerRecords=98,ReferenceDigits=[80,110],ReferenceAgreement='1e-60',
        SavedAnalysisOnly=True,RoutedSpatialStudy=True,OriginalBoundsChanged=False,OriginalIdealHingeFailureRetained=True,
        NativeUnityExecuted=False,ModelsExecuted=False,AvatarStandingQualified=False))
    preflight(package);print(str(package),flush=True)
def preflight(package):
    cfg=read(package/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['SavedAnalysisOnly'] and cfg['RoutedSpatialStudy'] and cfg['OriginalIdealHingeFailureRetained']
    assert cfg['OriginalPackage']==str(ORIGINAL) and cfg['OriginalRevision']==ORIGINAL_REVISION
    assert [cfg[k] for k in ('ExpectedControlTests','ExpectedPathRecords','ExpectedPowerRecords')]==[12,196,98]
    assert cfg['ReferenceDigits']==[80,110] and cfg['ReferenceAgreement']=='1e-60'
    assert not any(cfg[k] for k in ('OriginalBoundsChanged','NativeUnityExecuted','ModelsExecuted','AvatarStandingQualified'))
    for e in cfg['PackageFiles']:assert digest(package/e['Path'])==e['Sha256'],e['Path']
    assert digest(cfg['PythonExecutable'])==cfg['PythonExecutableSha256'] and cfg['PythonRuntime']==h.python_runtime()
    assert cfg['NumericalRuntime']==numerical_runtime()
    wheel=package/'reference-dependency/mpmath-1.3.0-py3-none-any.whl';assert digest(wheel)=='A0B2B9FE80BBCD81A6647FF13108738CFB482D481D826CC0E02F5B35E5C88D2C'
    import mpmath
    parent=Path(mpmath.__file__).parent.parent
    with ZipFile(wheel) as archive:
        expected={e.filename:hashlib.sha256(archive.read(e)).hexdigest().upper() for e in archive.infolist() if e.filename.startswith('mpmath/') and e.filename.endswith('.py')}
    assert expected=={Path(e['Path']).relative_to(parent).as_posix():e['Sha256'] for e in cfg['NumericalRuntime']['files']}
    proof=read(package/'failure-review/review.json')
    assert proof['operatorReportedCompletion'] and proof['originalFailurePreserved'] and proof['savedArithmeticReproducedExactly'] and proof['completedNativeCases']==14
    assert proof['failedCheckCounts']=={'analytic length rate':98,'analytic power':16}
    assert digest(ORIGINAL/'backup-manifest.json')==cfg['OriginalManifestSha256']==digest(package/'capture/backup-manifest.json')
    assert read(package/'capture/window-status.json')['Status']=='FAILED'
    assert read(package/'capture/configuration.json')['Limits']==dict(forceAbsoluteNewtons=2e-4,torqueAbsoluteNewtonMeters=2e-5,relativeAccumulatorError=2e-5,lengthMeters=2e-6,velocityMetersPerSecond=2e-6,generalizedLoadNewtonMeters=1e-4,powerWatts=1e-4)
    assert (ROOT/'tools/native_routed_study.py').read_text(encoding='utf-8-sig')==(ORIGINAL/'source/tools/native_routed_study.py').read_text(encoding='utf-8-sig')
    # Verify all original biological/body/fixture source against the original
    # Git archive. Added diagnosis tools do not change any owning kernel.
    with ZipFile(package/'capture/source.zip') as old,ZipFile(package/'source.zip') as current:
        def owning(a):return {e.filename for e in a.infolist() if not e.is_dir() and e.filename.startswith(('src/','Structures/','Protocol/','Shared.Contracts/','ControlProgram/','tests/','UnityWorld/'))}
        assert owning(old)==owning(current)
        for name in owning(old):assert old.read(name)==current.read(name),name
    print('Original failed capture, ideal-hinge limits, body/source identities and numerical dependencies retained; no model or test executed by preflight.',flush=True)
def preservation(package):
    preflight(package)
    common=module('spatial_original_bytes',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('spatial_original_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    common.verify(ORIGINAL,[],ORIGINAL_REVISION,'FAILED',1,1000)
    archive.source_archive(common,ORIGINAL,ORIGINAL_REVISION,reference_archive=package/'capture/source.zip')
    print('Original FAILED study and both protected copies remain unchanged; no native/body rerun.',flush=True)
def controls(package):module('spatial_reference_controls',ROOT/'tools/routed_spatial_reference.py').controls(package)
def compare(package):module('spatial_reference_comparison',ROOT/'tools/routed_spatial_reference.py').compare(package)
if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage',choices=('prepare','preflight','preservation','controls','compare'));p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:globals()[a.stage](a.package.resolve())

"""Freeze reviewed hip/lower-leg paths for actual native force qualification."""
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
r=module('native_hip_inventory',ROOT/'tools/recurrent_body_study.py');h,epoch=r.h,r.epoch
read,write,digest=h.read,h.write,h.digest
protect=module('native_hip_copy',ROOT/'tools/native_articulated_head_study.py').protected_copy
BASE='6659db1';REVIEW='hip-muscle-mapping-20261204-b2ee23-review'
PLAYER=Path('D:/DNNE-build-work/named-muscle-native-20261123-998900')
COUNTS=dict(NamedMuscleBridgeTests=28);TOTAL=28
SCOPES=['src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','connectivity','tools/NativeMotorBridgeProbe','tests']
EXPECTED=['tools/NativeMotorBridgeProbe/'+name+'.cs' for name in ('HipMuscleNativeStudy','NamedMuscleNativeStudy','Program')]
LIMITS=dict(forceNewtons=1e-10,pathLengthMeters=2e-12,nativePointMeters=2e-6,responseRadians=1e-6)
def inventory():
    old=r.COUNTS
    try:r.COUNTS=COUNTS;return r.inventory()
    finally:r.COUNTS=old
def source_scope(revision):
    base=h.git('rev-parse',BASE);changed=h.git('diff','--name-only',base,revision,'--',*SCOPES).splitlines()
    assert sorted(changed)==sorted(EXPECTED),changed
    path='tools/NativeMotorBridgeProbe/NamedMuscleNativeStudy.cs';text=h.git('show',base+':'+path)
    for old,new in [('private sealed record Condition','internal sealed record Condition'),
        ('private static void RunCase(string player,string output,JsonElement[] paths,JsonElement original,JsonElement originalGeometry,Condition condition)',
         'internal static void RunCase(string player,string output,JsonElement[] paths,JsonElement original,JsonElement originalGeometry,Condition condition,bool visible=false)'),
        ('ACTUAL NAMED LOWER-LEG PATH ','ACTUAL NAMED MUSCLE PATH '),
        ('CreateNoWindow=true,WindowStyle=ProcessWindowStyle.Hidden','CreateNoWindow=!visible,WindowStyle=visible?ProcessWindowStyle.Normal:ProcessWindowStyle.Hidden'),
        ('        foreach(string a in new[]{"-batchmode","-nographics","-logFile",','        if(!visible){start.ArgumentList.Add("-batchmode");start.ArgumentList.Add("-nographics");}\n        foreach(string a in new[]{"-logFile",')]:
        assert text.count(old)==1,old;text=text.replace(old,new)
    assert text==h.git('show',revision+':'+path),'Original native case mechanics changed.'
    return base,changed
def prepare():
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD');assert revision==h.git('rev-parse','origin/main'),'Push first.'
    base,changed=source_scope(revision);proof=read(ROOT/'artifacts'/REVIEW/'review.json')
    assert proof['operatorReportedCompletion'] and proof['passedTests']==44 and proof['fixedHipMappingArithmeticPassed'] and proof['originalLowerLegMappingExact']
    assert (proof['hipMuscles'],proof['hipPoints'],proof['lowerLegMuscles'],proof['lowerLegPoints'])==(14,30,10,44)
    player_review=ROOT/'artifacts/named-muscle-native-20261123-998900-review'
    qualified=read(player_review/'review.json');assert qualified['operatorReportedCompletion'] and qualified['namedNativeForceAccountingPassed'] and qualified['verifiedPlayerFiles']==144
    assert read(PLAYER/'configuration.json')['NamedNativeLimits']==LIMITS
    name='native-hip-muscles-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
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
    for original,target in [(ROOT/'artifacts'/REVIEW,'hip-review'),(player_review,'player-review')]:
        protect(original,package/target,[e['Path'].replace('\\','/') for e in read(original/'backup-manifest.json')['Files']])
    lower=ROOT/'artifacts/lower-leg-anatomy-input-20261123'
    protect(lower,package/'anatomical-input',['binding-input.json','native-evidence/conditions/no-joint-friction/native/quiet/acknowledged.jsonl'])
    names=[Path(e['Path']).relative_to(PLAYER).as_posix() for e in read(PLAYER/'player-files.json')];assert len(names)==144 and all(n.startswith('player/') for n in names)
    compatible=['UnityWorld/Assets/NRE/Runtime/ArticulatedTendonWire.cs','UnityWorld/Assets/NRE/Runtime/MuscleHingeWire.cs','tools/NativeMotorBridgeProbe/NativeArticulatedBody.cs']
    for name in compatible:assert (ROOT/name).read_text(encoding='utf-8-sig')==(PLAYER/'source'/name).read_text(encoding='utf-8-sig'),name
    original_sources=[p.relative_to(PLAYER).as_posix() for p in (PLAYER/'source/UnityWorld/Assets/NRE').rglob('*.cs')]
    protect(PLAYER,package/'qualified-player',names+['player-files.json']+original_sources+['source/tools/NativeMotorBridgeProbe/NativeArticulatedBody.cs'])
    hip=read(package/'hip-review/mapped-hip-paths.json');lower=read(package/'hip-review/mapped-lower-leg-paths.json')
    protect(PLAYER,package/'original-lower-leg-native',['native/'+r['path']['MuscleId']+'/acknowledged.jsonl' for r in lower['paths']])
    paths=sorted([r['Path'] for r in hip['paths']]+[r['path'] for r in lower['paths']],key=lambda p:p['MuscleId'])
    assert len(paths)==24 and len({p['MuscleId'] for p in paths})==24 and sum(len(p['Anchors']) for p in paths)==74
    write(package/'combined-mapping.json',dict(version='declared-hip-and-lower-leg-paths-v1',hipMuscles=14,lowerLegMuscles=10,
        runtimeSelected=False,anatomyQualified=False,paths=[dict(path=p) for p in paths]))
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    write(package/'source-declaration.json',dict(baseRevision=base,candidateRevision=revision,changedFiles=changed,
        originalBiologicalKernelsUnchanged=True,originalNativeCaseMechanicsUnchanged=True,visibilityOptIn=True,pendingCaptureAccessed=False,
        qualifiedPlayerRevision=read(PLAYER/'configuration.json')['Revision'],unchangedNativeHostAndWire=compatible))
    (package/'driver-change.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--',*SCOPES],cwd=ROOT))
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=base,HipNativeMappingStudy=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=inventory(),TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        PlayerRelativePath='qualified-player/player/DNNE Unity World.exe',VisibleNativePlayer=True,NamedNativeLimits=LIMITS,
        HipMuscles=14,LowerLegMuscles=10,Points=74,NativeCases=26,NativePhysicalSteps=208,NativePointForceRecords=13468,
        NeuronalSourceExecuted=False,MuscleCellExecuted=False,AnatomicalCalibrationQualified=False,StandingQualified=False))
    preflight(package);print(str(package),flush=True)
def preflight(package):
    cfg=read(package/'configuration.json');assert cfg['HipNativeMappingStudy'] and cfg['NoLiveMonitoring'] and cfg['ExpectedTestCases']==TOTAL
    assert cfg['ExpectedTestMethods']==inventory() and cfg['ExpectedClassCounts']==COUNTS and cfg['NamedNativeLimits']==LIMITS and cfg['VisibleNativePlayer']
    assert [cfg[k] for k in ('HipMuscles','LowerLegMuscles','Points','NativeCases','NativePhysicalSteps','NativePointForceRecords')]==[14,10,74,26,208,13468]
    for entry in cfg['PackageFiles']:assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'):assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    declaration=read(package/'source-declaration.json');assert declaration['candidateRevision']==cfg['Revision'] and sorted(declaration['changedFiles'])==sorted(EXPECTED)
    assert declaration['originalBiologicalKernelsUnchanged'] and declaration['originalNativeCaseMechanicsUnchanged'] and not declaration['pendingCaptureAccessed']
    proof=read(package/'hip-review/review.json');assert proof['fixedHipMappingArithmeticPassed'] and proof['originalLowerLegMappingExact']
    print('Reviewed hip/lower-leg paths, original native player and force bounds preserved. No model/test or pending capture accessed by preflight.',flush=True)
def check_tests(package):
    cfg=read(package/'configuration.json');ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'};tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)};counts=Counter()
    results=tree.findall('.//t:UnitTestResult',ns)
    for row in results:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];counts[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(results)==TOTAL and dict(counts)==cfg['ExpectedTestMethods']
    write(package/'analysis.json',dict(completed=True,passedCases=TOTAL,nativeUnityExecuted=False,standingQualified=False))
if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','preflight','runtime','check-tests','native-analysis']);parser.add_argument('package',nargs='?',type=Path);args=parser.parse_args()
    if args.stage=='prepare':prepare()
    elif args.stage=='native-analysis':module('hip_native_accounting',ROOT/'tools/named_muscle_native_analysis.py').compare(args.package.resolve())
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[args.stage](args.package.resolve())

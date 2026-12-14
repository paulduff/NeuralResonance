"""Freeze and reanalyse reported-completed feedback; never execute a neural/body model."""
import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import unittest
import uuid
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import native_avatar_tendon_study as h
ORIGINAL = Path('D:/DNNE-build-work/native-active-feedback-20261204-260ae9')
ORIGINAL_REVISION = 'c41060952f59388ec5def971b495f883a2031785'
ANALYZER = 'tools/native_active_feedback_analysis.py'
CONTROL_COUNT = 10


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value


def controls_names():
    from native_feedback_plan_controls import PopulationPlanControls
    names = unittest.defaultTestLoader.getTestCaseNames(PopulationPlanControls)
    assert len(names) == CONTROL_COUNT
    return names


def declaration(source):
    old = (ORIGINAL / 'source' / ANALYZER).read_text(encoding='utf-8-sig')
    new = (source / ANALYZER).read_text(encoding='utf-8-sig')
    tree = ast.parse(new)
    helper = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'checked_population_plan')
    helper_text = '\n'.join(new.splitlines()[helper.lineno-1:helper.end_lineno]) + '\n\n'
    changes = [
        ('def fold(value):\n', helper_text + 'def fold(value):\n'),
        ("    plan=checked(saved.read(folder/'population-plan.json'));assert len(plan['Bindings'])==294\n",
         "    plan_record=saved.read(folder/'population-plan.json');plan=checked_population_plan(plan_record);assert len(plan['Bindings'])==294\n"
         "    assert plan_record['fingerprint']==initial['planFingerprint'],'Population plan and original initialization disagree.'\n"),
        ("        sequence+=1;assert row['sequence']==sequence\n",
         "        sequence+=1;assert row['sequence']==sequence\n"
         "        if sequence==1 or sequence%16==0:print(condition['name'],'saved feedback frame',sequence,'/',result['publications'],flush=True)\n"),
        ('def compare(package):\n', 'def compare(package,output=None):\n'),
        ("    (package/'native-analysis.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\\n',encoding='utf-8')\n",
         "    destination=package/'native-analysis.json' if output is None else Path(output)\n"
         "    with destination.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\\n')\n"),
        ("    print('Two actual full-population feedback cases and 393,216 original sensory steps reconciled. Event counts are reported separately; standing and physiology remain unqualified.',flush=True)\n",
         "    print('Two actual full-population feedback cases and 393,216 original sensory steps reconciled. Event counts are reported separately; standing and physiology remain unqualified.',flush=True)\n"
         "    return result\n")]
    for before, after in changes:
        assert old.count(before) == 1, before
        old = old.replace(before, after)
    assert old == new, 'Accounting changed beyond the declared envelope/output/progress repair.'
    preserved = ['tools/native_evidence_text_archive.py', 'tools/native_geometry_identity.py']
    for name in preserved:
        assert (source/name).read_text(encoding='utf-8-sig') == (ORIGINAL/'source'/name).read_text(encoding='utf-8-sig'), name
    def functions(path):
        return {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(path.read_text(encoding='utf-8-sig')).body if isinstance(n, ast.FunctionDef)}
    name = 'tools/named_muscle_native_analysis.py'
    previous, current = functions(ORIGINAL/'source'/name), functions(source/name)
    helper_names = sorted(set(previous) - {'compare'})
    assert all(previous[n] == current[n] for n in helper_names)
    return dict(originalRevision=ORIGINAL_REVISION, repairedReader=ANALYZER,
        repairedReaderSha256=h.digest(source/ANALYZER), newPlanHelper=ast.dump(helper, include_attributes=False),
        preservedFiles=preserved, preservedNativeArithmeticFunctions=helper_names,
        change='Exact canonicalJson/fingerprint plan envelope; original plan identity retained. Separate output and console progress only.',
        originalNumericalBoundsUnchanged=True, originalAccountingAssertionsRetained=True,
        nativeCaptureRerun=False, neuralModelExecuted=False)


def critical_original():
    manifest = h.read(ORIGINAL/'backup-manifest.json'); backup = Path(manifest['Destination'])
    assert h.digest(ORIGINAL/'backup-manifest.json') == h.digest(backup/'backup-manifest.json')
    entries = {e['Path'].replace('\\','/'): e for e in manifest['Files']}
    names = ['configuration.json', 'window-status.json', 'native-analysis.log', 'native/result.json',
        'native/sensory-8192/result.json', 'native/sensory-16384/result.json',
        'native/sensory-8192/population-plan.json', 'native/sensory-16384/population-plan.json',
        'source/'+ANALYZER, 'source/tools/NativeMotorBridgeProbe/NativeActiveFeedbackStudy.cs']
    for name in names:
        entry = entries[name]
        for folder in (ORIGINAL, backup):
            p = folder/name
            assert p.stat().st_size == entry['Bytes'] and h.digest(p) == entry['Sha256'], str(p)
    status = h.read(ORIGINAL/'window-status.json')
    assert status['Status'] == 'FAILED' and status['ExitCode'] == 1 and status['Revision'] == ORIGINAL_REVISION
    assert status['PassedTests'] == 64 and status['ComponentChecksPassed'] and status['NativeUnityExecuted']
    log = (ORIGINAL/'native-analysis.log').read_text(encoding='utf-8-sig')
    assert "KeyError: 'sha256'" in log and 'population-plan.json' in log
    assert h.read(ORIGINAL/'native/result.json')['completed']
    return dict(operatorReportedCompletion=True, originalStatus='FAILED', originalRevision=ORIGINAL_REVISION,
        originalManifestSha256=h.digest(ORIGINAL/'backup-manifest.json'), originalBackup=str(backup),
        verifiedCriticalFilesPerCopy=len(names), fullInventoryVerificationDeferredToWindow=True,
        originalFiles=len(entries), originalBytes=sum(e['Bytes'] for e in entries.values()),
        diagnosis='The reader requests sha256 for a population plan written with fingerprint. Both native case completion records exist; full accounting is not yet qualified.')


def prepare(signal=False):
    assert not h.git('status','--porcelain'), 'Commit clean authoring first.'
    revision = h.git('rev-parse','HEAD'); assert revision == h.git('rev-parse','origin/main')
    proof = critical_original(); declared = declaration(ROOT)
    original_cfg = h.read(ORIGINAL/'configuration.json')
    assert original_cfg['PythonRuntime'] == h.python_runtime()
    if signal:
        import native_feedback_signal
        native_feedback_signal.prerequisite(ORIGINAL)
    name = ('native-feedback-signal-' if signal else 'native-feedback-reanalysis-')+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    package = Path('D:/DNNE-build-work')/name; backup = Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not package.exists() and not backup.exists(); package.mkdir()
    subprocess.run(['git','archive','--format=zip','--output='+str(package/'source.zip'),revision],cwd=ROOT,check=True)
    subprocess.run(['git','archive','--format=zip','--output='+str(package/'original-reference-source.zip'),ORIGINAL_REVISION],cwd=ROOT,check=True)
    with ZipFile(package/'source.zip') as zipped:
        for entry in zipped.infolist():
            relative = PurePosixPath(entry.filename)
            assert not relative.is_absolute() and '..' not in relative.parts and ':' not in entry.filename and '\\' not in entry.filename
            assert ((entry.external_attr >> 16) & 0o170000) != 0o120000
            target = package/'source'/relative
            if entry.is_dir(): target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream: stream.write(zipped.read(entry))
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    h.write(package/'original-review.json',proof); h.write(package/'declaration.json',declared)
    files = [dict(Path=p.relative_to(package).as_posix(),Sha256=h.digest(p)) for p in sorted(package.rglob('*')) if p.is_file()]
    h.write(package/'configuration.json',dict(Revision=revision,PackageFiles=files,BackupDestination=str(backup),
        NoLiveMonitoring=True,SavedActiveFeedbackReanalysis=True,SavedSignalStudy=signal,OriginalCapture=str(ORIGINAL),OriginalRevision=ORIGINAL_REVISION,
        OriginalManifestSha256=proof['originalManifestSha256'],ExpectedControls=CONTROL_COUNT,ExpectedControlMethods=controls_names(),
        ExpectedSourceSteps=393216,ExpectedCases=2,PythonExecutable=sys.executable,PythonExecutableSha256=h.digest(sys.executable),
        PythonRuntime=h.python_runtime(),NativeCaptureRerun=False,NativeBodyExecuted=False,SensoryModelExecuted=False,
        OriginalNumericalLimitsChanged=False,IndependentCoupledAccuracyQualified=False,PhysiologicalFiringQualified=False,
        NeuronalMotorAuthority=False,AvatarStandingQualified=False))
    preflight(package)
    pointer = dict(Package=str(package),Backup=str(backup),Revision=revision,Launcher=str(package/'source/tools/start-native-feedback-reanalysis-window.ps1'))
    h.write(ROOT/'artifacts'/(name+'-prepared.json'),pointer)
    print(json.dumps(pointer,indent=2),flush=True)


def preflight(package):
    cfg = h.read(package/'configuration.json')
    assert cfg['SavedActiveFeedbackReanalysis'] and cfg['NoLiveMonitoring'] and not cfg['NativeCaptureRerun']
    assert cfg['OriginalCapture'] == str(ORIGINAL) and cfg['OriginalRevision'] == ORIGINAL_REVISION
    assert cfg['ExpectedControls'] == CONTROL_COUNT and cfg['ExpectedControlMethods'] == controls_names()
    assert cfg['ExpectedCases'] == 2 and cfg['ExpectedSourceSteps'] == 393216
    for entry in cfg['PackageFiles']: assert h.digest(package/entry['Path']) == entry['Sha256'], entry['Path']
    assert cfg['PythonExecutableSha256'] == h.digest(sys.executable) and cfg['PythonRuntime'] == h.python_runtime()
    assert cfg['PythonRuntime'] == h.read(ORIGINAL/'configuration.json')['PythonRuntime']
    assert declaration(package/'source') == h.read(package/'declaration.json')
    assert critical_original() == h.read(package/'original-review.json')
    assert cfg['OriginalManifestSha256'] == h.digest(ORIGINAL/'backup-manifest.json')
    if cfg.get('SavedSignalStudy'):
        import native_feedback_signal
        native_feedback_signal.prerequisite(ORIGINAL)
    print('Original failure metadata, exact reader scope and Python runtime preserved; full original-copy verification runs separately in this window. No model/test executed.',flush=True)


def verify_originals(package, after=False):
    cfg = h.read(package/'configuration.json')
    common = module('feedback_review_complete_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    proof = common.verify(ORIGINAL,['test-binaries.json','probe-binaries.json'],ORIGINAL_REVISION,'FAILED',1,progress_every=1000)
    assert proof['manifestSha256'] == cfg['OriginalManifestSha256']
    archive = module('feedback_review_git_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof['verifiedGitFiles'] = archive.source_archive(common,ORIGINAL,ORIGINAL_REVISION,
        reference_archive=package/'original-reference-source.zip')
    assert h.digest(ORIGINAL/'managed-runtime-before.json') == h.digest(ORIGINAL/'managed-runtime-after.json')
    ns = {'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'}
    tree = ET.parse(ORIGINAL/'test-results/focused.trx')
    methods = {x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)}
    actual = Counter()
    for row in tree.findall('.//t:UnitTestResult',ns):
        assert row.attrib['outcome'] == 'Passed'
        m = methods[row.attrib['testId']]; actual[m['className'].split(',')[0]+'.'+m['name']] += 1
    assert sum(actual.values()) == 64 and dict(actual) == h.read(ORIGINAL/'configuration.json')['ExpectedTestMethods']
    proof['passedOriginalComponentCases'] = 64
    if after:
        assert proof == h.read(package/'original-preservation-before.json')
    h.write(package/('original-preservation-after.json' if after else 'original-preservation-before.json'),proof)
    print('Both complete original copies, source, executed binaries and 64 saved component results verified; no model or test rerun.',flush=True)


def controls(package):
    from native_feedback_plan_controls import PopulationPlanControls
    names = controls_names()
    suite = unittest.TestSuite(PopulationPlanControls(name) for name in names)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    proof = dict(cases=result.testsRun,methods=names,passed=result.wasSuccessful() and result.testsRun==CONTROL_COUNT and not result.skipped,
        failures=[(t.id(),s) for t,s in result.failures],errors=[(t.id(),s) for t,s in result.errors],skipped=result.skipped)
    h.write(package/'plan-controls.json',proof); assert proof['passed']
    import native_active_feedback_analysis as a
    records = []
    for name in ('sensory-8192','sensory-16384'):
        reader = a.archive.Reader(ORIGINAL/'native'/name)
        record = reader.read(ORIGINAL/'native'/name/'population-plan.json')
        plan = a.checked_population_plan(record); assert len(plan['Bindings']) == 294
        records.append(dict(case=name,originalFingerprint=record['fingerprint'],bindings=len(plan['Bindings'])))
    h.write(package/'saved-plan-records.json',records)
    print('Ten envelope controls and both original 294-cell plan records passed; no neuronal/native integration.',flush=True)


def analyse(package):
    assert h.read(package/'plan-controls.json')['passed']
    assert h.read(package/'original-preservation-before.json')['manifestSha256'] == h.read(package/'configuration.json')['OriginalManifestSha256']
    if h.read(package/'configuration.json').get('SavedSignalStudy'):
        import native_feedback_signal
        native_feedback_signal.measure(ORIGINAL,package)
        return
    import native_active_feedback_analysis as a
    print('Checking two SAVED Unity feedback cases and 393,216 sensory steps; no body, neuron or muscle is advanced.',flush=True)
    result = a.compare(ORIGINAL,output=package/'native-analysis.json')
    for row in result['cases']:
        print(row['name'],'sensory events',row['observedSensoryEvents'],'motor events',row['originalMotorEvents'],
              'delivered',row['deliveredMotorEvents'],'peak active force N',row['maximumActiveForceNewtons'],flush=True)


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(); parser.add_argument('stage',choices=['prepare','prepare-signal','preflight','verify-before','controls','analyse','verify-after'])
    parser.add_argument('package',type=Path,nargs='?'); args = parser.parse_args()
    if args.stage in ('prepare','prepare-signal'): prepare(args.stage=='prepare-signal')
    else:
        package = args.package.resolve()
        {'preflight':preflight,'verify-before':verify_originals,'controls':controls,'analyse':analyse,
         'verify-after':lambda p:verify_originals(p,True)}[args.stage](package)

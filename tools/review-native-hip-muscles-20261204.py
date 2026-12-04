"""Review reported native hip results from saved data only; never advance models."""
from collections import Counter
from datetime import datetime, timezone
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = Path('D:/DNNE-build-work/native-hip-muscles-20261204-db1842')
REVISION = '4ba25aacb077934032507e4f4f146e561996ab65'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    output = ROOT / 'artifacts' / (PACKAGE.name + '-review')
    backup = Path('D:/DNNE-desktop-runs/UnityWorld') / output.name
    assert not output.exists() and not backup.exists()
    common = module('hip_native_review_files', ROOT / 'tools/review-olive-and-motor-20261109.py')
    archive = module('hip_native_review_archive', ROOT / 'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof = common.verify(PACKAGE, ['test-binaries.json', 'probe-binaries.json'], REVISION, progress_every=1000)
    proof['verifiedGitFiles'] = archive.source_archive(common, PACKAGE, REVISION)
    frozen = module('hip_native_review_frozen', PACKAGE / 'source/tools/native_hip_muscle_study.py')
    frozen.preflight(PACKAGE)
    assert common.digest(PACKAGE / 'managed-runtime-before.json') == common.digest(PACKAGE / 'managed-runtime-after.json')

    def compare_saved(path, value):
        assert value == common.read(path), str(path)

    frozen.write = compare_saved
    frozen.check_tests(PACKAGE)
    config = common.read(PACKAGE / 'configuration.json')
    status = common.read(PACKAGE / 'window-status.json')
    assert status['PassedTests'] == 28
    for key in ('NoLiveMonitoring', 'ComponentChecksPassed', 'NativeUnityExecuted', 'NativeStudyInvoked',
                'NativeForceAccountingPassed', 'FrozenSourceAndBinariesPreserved', 'ManagedRuntimePreserved'):
        assert status[key], key
    for key in ('LiveBrainAccessed', 'OldSavesLoaded', 'IndependentCoupledAccuracyQualified',
                'PhysiologicalFiringQualified', 'StandingQualified'):
        assert status[key] is False, key

    # Run only the frozen arithmetic reader. Intercept its two output attempts
    # and compare them to the immutable originals, without rewriting either.
    saved_names = {'named-native-analysis.json', 'named-native-force-checks.json'}
    seen = set()
    original_open = Path.open

    class SavedOutput(io.StringIO):
        def __init__(self, target):
            super().__init__()
            self.target = target

        def __exit__(self, error_type, error, traceback):
            if error_type is None:
                assert json.loads(self.getvalue()) == common.read(self.target), str(self.target)
                assert self.target.name not in seen
                seen.add(self.target.name)
            return super().__exit__(error_type, error, traceback)

    def protected_open(path, mode='r', *args, **kwargs):
        if any(flag in mode for flag in 'wax+'):
            assert mode == 'x' and path.parent == PACKAGE and path.name in saved_names, str(path)
            return SavedOutput(path)
        return original_open(path, mode, *args, **kwargs)

    reader = module('hip_native_saved_arithmetic', PACKAGE / 'source/tools/named_muscle_native_analysis.py')
    with patch.object(Path, 'open', protected_open):
        analysis = reader.compare(PACKAGE)
    assert seen == saved_names
    assert analysis == common.read(PACKAGE / 'named-native-analysis.json')
    limits = dict(forceNewtons=1e-10, pathLengthMeters=2e-12, nativePointMeters=2e-6, responseRadians=1e-6)
    assert analysis['limits'] == config['NamedNativeLimits'] == limits
    assert all(analysis[k] for k in ('completed', 'nativeAccountingPassed', 'allNamedPathsResponded',
                                     'originalQuietMotionExact', 'inspectionMotionExact', 'originalLowerLegMotionExact'))
    assert [analysis[k] for k in ('namedMuscles', 'points', 'hipMuscles', 'lowerLegMuscles', 'physicsSteps', 'headReceipts')] == [24, 74, 14, 10, 208, 702]
    assert not any(analysis[k] for k in ('anatomicalFitQualified', 'independentCoupledTrajectoryQualified',
                                       'neuronalSourceExecuted', 'muscleCellExecuted', 'avatarStandingQualified'))
    forces = common.read(PACKAGE / 'named-native-force-checks.json')
    assert len(forces) == 13468
    assert Counter(row['case'] for row in forces) == Counter({row['name']: 74 * 7 for row in analysis['cases']})
    hip = analysis['hipJointResponses']
    expected = {stem + side for stem in ('glmed1', 'glmed2', 'glmed3', 'glmin1', 'glmin2', 'glmin3', 'piri') for side in ('_l', '_r')}
    assert len(hip) == 14 and {row['muscle'] for row in hip} == expected
    for row in hip:
        assert row['diagnosticOnly'] and row['childJoint'] == ('left_thigh' if row['muscle'].endswith('_l') else 'right_thigh')
        assert max(map(abs, row['jointCoordinateChangesRadians'])) == row['maximumAbsoluteChangeRadians']
    native = common.read(PACKAGE / 'native/result.json')
    assert native['completed'] and [native[k] for k in ('nativeCases', 'physicsSteps', 'physicalEndpoints', 'headReceipts', 'extraInspections')] == [26, 208, 234, 702, 18]
    player_files = [row for row in config['PackageFiles'] if row['Path'].replace('\\', '/').startswith('qualified-player/player/')]
    assert len(player_files) == 144
    proof.update(verifiedPlayerFiles=len(player_files))
    result = dict(reviewedUtc=datetime.now(timezone.utc).isoformat(), operatorReportedCompletion=True,
        package=str(PACKAGE), revision=REVISION, preservation=proof, passedManagedTests=28,
        nativeCases=26, physicsSteps=208, physicalEndpoints=234, headReceipts=702, extraInspections=18,
        namedMuscles=24, hipMuscles=14, lowerLegMuscles=10, attachments=74, pointForceRecords=13468,
        savedAnalysesReproducedExactly=sorted(seen), nativeHipForceAccountingPassed=True,
        originalQuietMotionExact=True, originalLowerLegMotionExact=True, inspectionMotionExact=True,
        maximumPointErrorMeters=analysis['maximumPointErrorMeters'], maximumLengthErrorMeters=analysis['maximumLengthErrorMeters'],
        maximumForceErrorNewtons=analysis['maximumForceErrorNewtons'],
        minimumHipJointResponseRadians=min(row['maximumAbsoluteChangeRadians'] for row in hip),
        maximumHipJointResponseRadians=max(row['maximumAbsoluteChangeRadians'] for row in hip),
        hipResponsesDiagnosticOnly=True, originalLimitsUnchanged=True, modelsExecutedDuringReview=False,
        testsExecutedDuringReview=False, referencesIntegratedDuringReview=False, pendingCaptureAccessed=False,
        anatomicalFitQualified=False, independentCoupledTrajectoryQualified=False, neuronalRecruitmentQualified=False,
        standingQualified=False)
    output.mkdir()
    (output / 'review.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    for source, target in [('named-native-analysis.json', 'named-native-analysis.json'),
                           ('window-status.json', 'window-status.json'), ('native/result.json', 'native-result.json'),
                           ('native/protocol.json', 'native-protocol.json'), ('source-declaration.json', 'source-declaration.json')]:
        shutil.copyfile(PACKAGE / source, output / target)
    shutil.copyfile(__file__, output / Path(__file__).name)
    backup.mkdir()
    entries = []
    for path in sorted(output.iterdir()):
        target = backup / path.name
        shutil.copyfile(path, target)
        assert common.digest(path) == common.digest(target)
        entries.append(dict(Path=path.name, Bytes=path.stat().st_size, Sha256=common.digest(path), LogByteSnapshot=False))
    manifest = json.dumps(dict(CapturedUtc=datetime.now(timezone.utc).isoformat(), Source=str(output), Destination=str(backup), Files=entries), indent=2) + '\n'
    for directory in (output, backup):
        (directory / 'backup-manifest.json').write_text(manifest, encoding='utf-8')
    print(json.dumps(dict(preservation=proof, passedManagedTests=28, nativeCases=26, pointForceRecords=13468,
        originalLowerLegMotionExact=True, minimumHipJointResponseRadians=result['minimumHipJointResponseRadians'],
        maximumHipJointResponseRadians=result['maximumHipJointResponseRadians'], reviewFiles=len(entries), reviewBackup=str(backup))), flush=True)


if __name__ == '__main__':
    main()

"""Review already reported failed initial placement records without rerunning tests or physics."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util
import json
import shutil
import sys
import struct

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/sole-start-20261214-40c4b7')
REVISION='4c084ea712d986d0bdb6b8a12a4f503f57661396'
MANIFEST='F3A518BBE381AA01E8708104993FFF738A4DAC2FF96DCA75F9CB499E4BF874E2'

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists()
    common=module('foot_review_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('foot_review_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    assert common.digest(PACKAGE/'backup-manifest.json')==MANIFEST
    proof=common.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,'FAILED',1,progress_every=2500)
    player=PACKAGE/'player'
    entries=common.read(PACKAGE/'player-files.json')
    names=set()
    for entry in entries:
        path=Path(entry['Path']).resolve()
        path.relative_to(player)
        assert path not in names and common.digest(path)==entry['Sha256']
        names.add(path)
    assert player/'DNNE Unity World.exe' in names
    assert names=={p for p in player.rglob('*') if p.is_file()}
    proof['verifiedPlayerFiles']=len(names)
    proof['verifiedGitFiles']=archive.source_archive(common,PACKAGE,REVISION)
    assert proof['manifestSha256']==MANIFEST
    assert common.digest(PACKAGE/'managed-runtime-before.json')==common.digest(PACKAGE/'managed-runtime-after.json')
    status=common.read(PACKAGE/'window-status.json')
    assert status['PassedTests']==266 and status['PassedAvatarBuildInputChecks']==8
    assert status['NativeProbeAttempted'] and status['UnityBuildSucceeded'] and status['ManagedRuntimePreserved']
    assert status['FrozenSourceAndBinariesPreserved'] and 'capture.log exited 1' in status['Error']
    root=PACKAGE/'native/floor/tendon-bridge'
    failure=common.read(root/'failure.json')
    assert failure['observedPhysicsStep']==0 and failure['advanceAttempted'] is False
    assert 'Initial placement changed the mechanics or clock.' in failure['error'] and not (root/'hello.json').exists()
    before,after=(common.read(root/f'start-{s}.json') for s in ('before','after'))
    assert status['NativeUnityExecuted'] and sorted(status['NativePlayerSessions'])==['drop','floor','half-step']
    assert after['floor']==before['floor']==0 and min(after['left'],after['right'])>=0
    shift=1e-6-min(before['left'],before['right'])
    residuals={k:abs(after[k]-before[k]-shift) for k in ['left','right','lowestOther','pelvis']}
    assert max(residuals.values())<=5e-7
    # The fifth parameter of each body is sleepThreshold in the frozen scene encoder.
    source=(PACKAGE/'source/UnityWorld/Assets/NRE/Runtime/ArticulatedMechanicsIdentity.cs').read_text()
    assert 'B(l.body.jointFriction), B(l.body.sleepThreshold)' in source
    initial,placed=(common.read(root/f'placement-mechanics-{s}.json') for s in ('before','after'))
    differences={}
    for a,b in zip(initial['bodies'],placed['bodies'],strict=True):
        assert a['name']==b['name']
        old,new=a['parameters'][4],b['parameters'][4]
        assert old=='0000000000000000' and new=='3F747AE140000000'
        differences[a['name']]=[struct.unpack('>d',bytes.fromhex(v))[0] for v in (old,new)]
        b['parameters'][4]=old # in-memory copy only, to rule out other changes
    assert len(differences)==15 and initial==placed
    for case,n in [('drop',51),('half-step',101)]:
        folder=PACKAGE/'native'/case
        rows=(folder/'acknowledged.jsonl').read_text(encoding='utf8').splitlines()
        assert len(rows)==n and json.loads(rows[-1])['physicsStep']==n-1
        assert len(list((folder/'tendon-bridge').glob('plantar-*.json')))==n
    details=dict(before=before,after=after,originalEndpointsRetained=152,placedSteps=0,
        nativePlayerAttempted=True,boundsErrorMeters=residuals,sleepThresholdChanges=differences)
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
               passedCases=266,measurements=details,placementPassed=False,neuronalControlQualified=False,
               physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('capture.log','window-status.json','native/floor/tendon-bridge/failure.json','native/floor/tendon-bridge/start-before.json','native/floor/tendon-bridge/start-after.json',
                 'native/floor/tendon-bridge/placement-mechanics-before.json','native/floor/tendon-bridge/placement-mechanics-after.json'):shutil.copyfile(PACKAGE/name,out/Path(name).name)
    shutil.copyfile(__file__,out/Path(__file__).name)
    backup.mkdir();entries=[]
    for path in sorted(out.iterdir()):
        shutil.copyfile(path,backup/path.name);assert common.digest(path)==common.digest(backup/path.name)
        entries.append(dict(Path=path.name,Bytes=path.stat().st_size,Sha256=common.digest(path),LogByteSnapshot=False))
    manifest=json.dumps(dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries),indent=2)+'\n'
    for folder in (out,backup):(folder/'backup-manifest.json').write_text(manifest,encoding='utf-8')
    assert common.digest(out/'backup-manifest.json')==common.digest(backup/'backup-manifest.json')
    print(json.dumps(dict(proof=proof,files=len(entries),reviewManifest=common.digest(out/'backup-manifest.json'),details=details)))
if __name__=='__main__':main()

"""Review already reported foot-load records without rerunning tests or physics."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/plantar-input-20261214-19ac8f')
REVISION='6749e07180529c42d440c7fc70ba58db0622383a'
MANIFEST='865473D10B231CE934777053A19FB4AEEE95C3720B78B45962201DF4819DC2DC'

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
    proof=common.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,progress_every=2000)
    proof['verifiedGitFiles']=archive.source_archive(common,PACKAGE,REVISION)
    assert proof['manifestSha256']==MANIFEST
    assert common.digest(PACKAGE/'managed-runtime-before.json')==common.digest(PACKAGE/'managed-runtime-after.json')
    status=common.read(PACKAGE/'window-status.json');result=common.read(PACKAGE/'plantar-analysis.json')
    for key in ('NoLiveMonitoring','ComponentChecksPassed','SavedPlantarAttempted','PlantarAccountingPassed',
                'FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):assert status[key] is True
    for key in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert status[key] is False
    assert status['PassedTests']==234 and result['checksPassed'] and result['packetSizes']==[1,17]
    assert result['endpoints']==223 and result['contactFrames']==3345
    details={}
    for case in result['cases']:
        name=case['case']
        one=PACKAGE/'plantar'/(name+'-1.jsonl')
        assert common.digest(one)==common.digest(PACKAGE/'plantar'/(name+'-17.jsonl'))==case['pairedSha256']
        assert case['packetStreamsIdentical'] and not case['rejected']
        rows=[json.loads(line) for line in one.read_text(encoding='utf-8').splitlines()]
        assert len(rows)==case['endpoints']
        feet=[r['Receipt']['Reading'][side] for r in rows for side in ('Left','Right')]
        contacts=[f['Contact'] for f in feet if f['Contact']['ForceNewtons']>0]
        details[name]=dict(endpoints=len(rows),loadedFootObservations=len(contacts),
            loadedWithin35mmOfPelvisCentre=sum(abs(c['BodyPositionX'])<=.035 for c in contacts),
            aboveOldLimit=case['aboveOldLimit'])
    assert sum(r['endpoints'] for r in details.values())==223 and len(details)==5
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
               passedCases=234,measurements=details,pairedInputVerified=True,neuronalControlQualified=False,
               physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analyse.log','window-status.json','plantar-analysis.json'):shutil.copyfile(PACKAGE/name,out/name)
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

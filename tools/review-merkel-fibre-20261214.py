"""Review already reported Merkel fibre records without rerunning tests or physics."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/merkel-fibre-20261214-7e9b5f')
REVISION='cdd889780b67fe6440a7f5e61febce2fc21e434c'
MANIFEST='E5C2B54A833B013F3DDB3144B8F7065D1F9EC71DD5FBF62F103C3E87811D346C'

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
    status=common.read(PACKAGE/'window-status.json');result=common.read(PACKAGE/'merkel-analysis.json')
    for key in ('NoLiveMonitoring','ComponentChecksPassed','MerkelAttempted','MerkelNumericsPassed',
                'FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):assert status[key] is True
    for key in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert status[key] is False
    assert status['PassedTests']==252 and result['criteriaPassed']
    details={}
    for case in result['cases']:
        name=case['name']
        assert common.read(PACKAGE/'references'/(name+'-result.json'))==case
        assert case['passed'] and case['sameIdentities'] and case['expectedResponseObserved']
        assert set(case['comparisons'])=={'step1','stepQuarter','reference','partition'}
        assert all(c['passed'] and c['sameEventCountAndSites'] for c in case['comparisons'].values())
        with (PACKAGE/'fibre'/(name+'-4.jsonl')).open(encoding='utf-8') as stream:
            spikes=[row['Spike'] for row in map(json.loads,stream) if row['Spike']]
        assert len(spikes)==case['eventCount'] and [s['Ordinal'] for s in spikes]==list(range(1,len(spikes)+1))
        intervals=[b['TimeMs']-a['TimeMs'] for a,b in zip(spikes,spikes[1:])]
        details[name]=dict(count=len(spikes),firstIntervalMs=intervals[0] if intervals else None,
            lastIntervalMs=intervals[-1] if intervals else None,
            sizes=sorted(set(s['InitiatingClusterSize'] for s in spikes)),
            worstEventErrorMs=max(case['comparisons'][k]['maximumAbsoluteErrors']['eventMs'] for k in ('step1','stepQuarter')))
    assert len(details)==7 and details['separate']['sizes']==[1,3,5,8]
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
               passedCases=252,measurements=details,prescribedStressNumericsVerified=True,neuronalControlQualified=False,
               physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analyse.log','window-status.json','merkel-analysis.json'):shutil.copyfile(PACKAGE/name,out/name)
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

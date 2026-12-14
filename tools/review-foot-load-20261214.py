"""Review already reported foot-load records without rerunning tests or physics."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/foot-load-20261214-6f5d22')
REVISION='31db722a25eeace2fb488a62abd8ed1a4be97bce'
MANIFEST='1E1A14326398E6048F9DFEC8AED6EE99B14BD642FEE0643423BBA964022E04F3'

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
    status=common.read(PACKAGE/'window-status.json');result=common.read(PACKAGE/'foot-load.json')
    for key in ('NoLiveMonitoring','ComponentChecksPassed','NativeUnityExecuted','FootLoadChecksPassed',
                'FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):assert status[key] is True
    for key in ('LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert status[key] is False
    assert status['PassedTests']==common.read(PACKAGE/'analysis.json')['passedCases']==317
    assert result['checksPassed'] and result['exactRepeat'] and result['contactRecorded'] and result['originalUnloaded']
    assert result['newSteps']==200 and result['originalSteps']==18 and result['maximumHeadErrorFraction']<=1
    details={}
    for name,case in result['cases'].items():
        rows=common.read(PACKAGE/(name+'-samples.json'))
        assert len(rows)==case['endpoints'] and all(r['step']==i and r['ms']==i*case['stepMs'] for i,r in enumerate(rows))
        loaded=[r for r in rows if max(r['footNewtons'])>0]
        assert len(loaded)==case['positiveFootSamples'] and (loaded[0]['ms'] if loaded else None)==case['firstPositiveFootSampleMs']
        details[name]=dict(firstFootStep=loaded[0]['step'] if loaded else None,
            firstBilateralStep=next((r['step'] for r in loaded if min(r['footNewtons'])>0),None),
            maxOtherContactNewtons=max(r['otherContactNewtons'] for r in rows),
            normalYAtFirstLoad=loaded[0]['footNormalY'] if loaded else None,
            totalSampledImpulseNs=case['summedFootImpulseNs'],peakSampledForceNewtons=case['peakSummedFootNewtons'])
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
               passedCases=317,measurements=details,nativeContactVerified=True,exactOriginalStepRepeat=True,
               timestepConvergenceQualified=False,sustainedStandingQualified=False,neuronalControlQualified=False,
               physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analysis.json','window-status.json','foot-load.json'):shutil.copyfile(PACKAGE/name,out/name)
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

"""Review already reported loaded vestibular replay records without rerunning tests or physics."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/vestibular-load-20261214-9e7771')
REVISION='f6fb7f79f93fc1a23ea73055250e58edcab3e8fe'
MANIFEST='11DB58B39A8623EFAF4CE4FFAC7D212FFE92262E653AA01B9EAF71A9F1D4C1B5'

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
    status=common.read(PACKAGE/'window-status.json');result=common.read(PACKAGE/'load-analysis.json')
    for key in ('NoLiveMonitoring','ComponentChecksPassed','SavedReplayAttempted','SavedReplayAccountingPassed',
                'FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):assert status[key] is True
    for key in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert status[key] is False
    assert status['PassedTests']==common.read(PACKAGE/'analysis.json')['passedCases']==319
    assert result['accountingPassed'] and not any(result[k] for k in (
        'independentNeuronalAccuracyQualified','physiologicalFiringQualified','standingQualified'))
    assert result['columns']==['hairMv','axonMv','calyxP00Mv','outwardMetChargeFc']
    details={};steps=exact=0
    for case in result['cases']:
        name=case['name']
        assert case==common.read(PACKAGE/(name+'-summary.json'))
        folder=PACKAGE/'replay'/name
        initial=common.read(folder/'initial.json');final=common.read(folder/'final.json')
        assert not final['LiveBrainAccessed'] and not final['MotorCommandsIssued'] and final['PrescribedFromSavedMotion']
        assert case['contactsArrived']==case['scheduledAfterLastTick']==case['outgoingMessages']==case['sourceEvents']==0
        assert len(case['sources'])==4 and case['receiverTicks']>0
        assert case['targets'] and all(t['peakAmpa']==t['peakNmda']==0 for t in case['targets'].values())
        assert set(case['sources'])=={s['Source']['CellId'] for s in initial['Sources']}
        assert all(s['Site']['ThresholdMv']==0 for s in initial['Sources'])
        sources=list(case['sources'].values())
        assert all(not q['brackets'] and q['high'][1]<0 and q['marginToZeroMv']==-q['high'][1] for q in sources)
        assert case['sensorySteps']==sum(q['steps'] for q in sources)
        assert len([q for q in sources if q['canal']])==2
        assert (case['firstContactMs'] is None)==name.startswith('sensory-')
        details[name]=dict(firstContactMs=case['firstContactMs'],throughMs=case['lastPhysicalMs'],
            sourceEvents=case['sourceEvents'],receiverTicks=case['receiverTicks'],targetCount=len(case['targets']),
            peakAxonMv=max(q['high'][1] for q in sources),
            largestAxonExcursionMv=max(q['high'][1]-q['low'][1] for q in sources),
            maxHairExcursionMv=max(q['high'][0]-q['low'][0] for q in sources),
            maxCalyxExcursionMv=max(q['high'][2]-q['low'][2] for q in sources),
            maximumBundleMagnitudeNm=max(max(abs(q['bundleLowNm']),abs(q['bundleHighNm'])) for q in sources))
        steps+=case['sensorySteps'];exact+=case['exactOriginalTraceRows']
    assert set(details)=={'sensory-8192','sensory-16384','drop','half-step'}
    assert steps==1851392 and exact==393216
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
               passedCases=319,measurements=details,originalCanalRows=exact,sensorySteps=steps,
               recordedFiringObserved=False,neuronalControlQualified=False,
               physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analyse.log','window-status.json','load-analysis.json','analysis.json'):shutil.copyfile(PACKAGE/name,out/name)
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

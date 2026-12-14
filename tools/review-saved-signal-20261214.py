"""Post-completion integrity and compact sample inventory for the original two captures."""
from pathlib import Path
import importlib.util
from datetime import datetime,timezone
import gzip,json,math,shutil,sys
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/native-feedback-signal-20261214-15951b')
REVISION='12c1f8bd58ef81ca257b740ba0fef91d5f2aeb39'
MANIFEST='EDA53760F1780E0E417C8CBABC86F5C265239975D24D4A265A090F3BA3F37844'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists()
    common=module('signal_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('signal_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    assert common.digest(PACKAGE/'backup-manifest.json')==MANIFEST
    proof=common.verify(PACKAGE,[],REVISION,progress_every=1500)
    proof['verifiedGitFiles']=archive.source_archive(common,PACKAGE,REVISION)
    sys.path.insert(0,str(PACKAGE/'source/tools'))
    import native_feedback_signal as frozen
    cfg=common.read(PACKAGE/'configuration.json')
    frozen.prerequisite(Path(cfg['OriginalCapture']))
    status=common.read(PACKAGE/'window-status.json')
    for k in ('SavedSignalStudy','SignalReviewPassed','PlanControlsPassed','OriginalCapturesAndDependenciesPreserved','NoLiveMonitoring'):
        assert status[k] is True,k
    for k in ('NativeCaptureRerun','SensoryModelExecuted','LiveBrainAccessed','OldSavesLoaded','OriginalNumericalLimitsChanged',
              'PhysiologicalFiringQualified','NeuronalMotorAuthority','AvatarStandingQualified'):assert status[k] is False,k
    for suffix in ('before','after'):
        assert common.read(PACKAGE/f'original-preservation-{suffix}.json')['manifestSha256']==frozen.CAPTURE
    summary=common.read(PACKAGE/'saved-signal.json')
    assert summary['completed'] and summary['sourceManifest']==frozen.CAPTURE and not summary['modelsExecuted']
    steps=0;results=[]
    for n,c in zip((8192,16384),summary['cases'],strict=True):
        assert c['name']==f'sensory-{n}' and c['trace']==c['name']+'-signal.jsonl.gz'
        assert common.digest(PACKAGE/c['trace'])==c['sha256']
        cells={s['cell']:s for s in c['cells']};assert len(cells)==2
        count={k:0 for k in cells};last={k:v['epochMs'] for k,v in cells.items()}
        with gzip.open(PACKAGE/c['trace'],'rt',encoding='utf-8') as stream:
            for line in stream:
                key,i,t,nm,hair,axon,up=json.loads(line)
                s=cells[key];assert i==count[key]+1 and t>last[key] and up is False
                assert all(map(math.isfinite,(t,nm,hair,axon)))
                v=s['potentialsRelativeToBathMv']
                for x,b in ((nm,s['heldBundleNm']),(hair,v['hairMv']),(axon,v[s['observationNode']])):
                    assert b['minimum']<=x<=b['maximum']
                    if i==s['steps']:assert b['last']==x
                count[key]=i;last[key]=t;steps+=1
        for key,s in cells.items():
            assert s['steps']==count[key]==8*n and s['observedCrossings']==0 and s['thresholdMv']==0
            results.append(dict(case=c['name'],id=key,steps=s['steps'],spanMv=s['potentialsRelativeToBathMv'][s['observationNode']]['span'],
                highestSampleMv=-s['thresholdMinusHighestSampleMv']))
    assert steps==393216
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
        sampledSteps=steps,summary=results,sourceCrossings=0,originalFailurePreserved=True,signalReviewPassed=True,
        physiologicalFiringQualified=False,standingQualified=False,testsExecutedDuringReview=False,modelsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('saved-signal.json','window-status.json'):shutil.copyfile(PACKAGE/name,out/name)
    shutil.copyfile(__file__,out/Path(__file__).name)
    backup.mkdir();entries=[]
    for p in sorted(out.iterdir()):
        shutil.copyfile(p,backup/p.name);assert common.digest(p)==common.digest(backup/p.name)
        entries.append(dict(Path=p.name,Bytes=p.stat().st_size,Sha256=common.digest(p),LogByteSnapshot=False))
    manifest=json.dumps(dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries),indent=2)+'\n'
    for folder in (out,backup):(folder/'backup-manifest.json').write_text(manifest,encoding='utf-8')
    assert common.digest(out/'backup-manifest.json')==common.digest(backup/'backup-manifest.json')
    print(json.dumps(dict(proof=proof,steps=steps,results=results,reviewManifest=common.digest(out/'backup-manifest.json'))))
if __name__=='__main__':main()

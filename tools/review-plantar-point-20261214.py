"""Review already reported individual plantar load records without rerunning tests or physics."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/plantar-point-20261214-565cf6')
REVISION='d67a7e260cc11a6a75843c03990ed34f92227722'
MANIFEST='C0E90DC43630D6A9F48DF7A439E6F5853432E3735473815A750B7A1237F185C9'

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
    status=common.read(PACKAGE/'window-status.json');result=common.read(PACKAGE/'plantar-points.json')
    for key in ('NoLiveMonitoring','ComponentChecksPassed','UnityBuildSucceeded','NativeUnityExecuted',
                'PointAccountingPassed','FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):assert status[key] is True
    for key in ('LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert status[key] is False
    assert status['PassedTests']==250 and status['PassedAvatarBuildInputChecks']==8
    assert common.read(PACKAGE/'player/build-result.json')['result']=='Succeeded'
    assert result['criteriaPassed'] and result['rawRepeat'] and not result['tissueStressMeasured']
    details={}
    for name,count in [('drop',51),('half-step',101),('repeat',51)]:
        info=result['cases'][name]
        assert all(info[k] for k in ('passed','physicalReplay','vectorAccounting','hostMatches','legacyMatches'))
        assert info['maxVectorErrorFraction']<=1 and info['endpoints']==count and info['loadedSides']==['left','right']
        rows=common.read(PACKAGE/(name+'-points.json'))
        folder=PACKAGE/'native'/name
        acks=[json.loads(s) for s in (folder/'acknowledged.jsonl').read_text(encoding='utf8').splitlines()]
        assert len(rows)==2*len(acks)==2*count
        first={};points=pairs=0
        for i,ack in enumerate(acks):
            raw=common.read(folder/'tendon-bridge'/f'plantar-{i:06d}.json')
            assert raw['sessionId']==ack['sessionId'] and raw['physicsStep']==ack['physicsStep']==i
            assert raw['stateHash']==ack['stateHash'] and raw['observationsHash']==ack['observationsHash']
            for side,sample,r in zip(('left','right'),raw['feet'],rows[2*i:2*i+2],strict=True):
                assert sample['site']==side+'_foot' and r['side']==side and r['step']==i
                assert r['vectorAccounting'] and r['hostMatches'] and r['legacyMatches']
                assert len(sample['pairs'])==r['pairs']
                assert sum(len(p['points']) for p in sample['pairs'])==r['points']
                points+=r['points'];pairs+=r['pairs']
                if r['supportNs']>0 and side not in first:
                    first[side]=dict(ms=r['physicalMs'],normalNs=r['supportNs'],heelShare=sum(r['regionsNs'][:2])/r['supportNs'],
                        oldHeelShare=sum(r['legacyNewtons'][:2])/sum(r['legacyNewtons']),centreZ=r['centreXZ'][1])
        assert pairs==info['pairs'] and points==info['pointCount'] and set(first)=={'left','right'}
        details[name]=dict(points=points,pairs=pairs,first=first,normalImpulseNs=info['normalImpulseNs'],
            weightedDistributionDifference=sum(r['supportNs']*(r['distributionDifference'] or 0) for r in rows)/info['normalImpulseNs'])
    assert details['drop']==details['repeat']
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
               passedCases=250,measurements=details,pointAccountingVerified=True,neuronalControlQualified=False,
               physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analyse.log','window-status.json','plantar-points.json'):shutil.copyfile(PACKAGE/name,out/name)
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

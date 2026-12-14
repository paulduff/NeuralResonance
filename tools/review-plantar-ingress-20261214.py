"""Review already reported plantar spinal delivery records without rerunning tests or physics."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/plantar-ingress-20261214-85ef65')
REVISION='8c635996f06e8c9641fa439eb866444b73018d42'
MANIFEST='8A61EB50C1A9996A93A1F29EA3D9822867273931C4281707F020DE4F9928B5B3'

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
    status=common.read(PACKAGE/'window-status.json');result=common.read(PACKAGE/'plantar-ingress.json')
    for key in ('NoLiveMonitoring','ComponentChecksPassed','PlantarIngressAttempted','PlantarIngressPassed',
                'FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):assert status[key] is True
    for key in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert status[key] is False
    assert status['Status']=='DIAGNOSTICS_COMPLETE' and status['PassedTests']==332 and result['deliveryCriteriaPassed']
    assert not any(result[k] for k in ('liveBody','standingQualified','physiologicalTransferQualified'))
    original={}
    for path in (PACKAGE/'input/fibre').glob('*-4.jsonl'):
        for row in map(json.loads,path.read_text(encoding='utf8').splitlines()):
            if row['Spike']:original[row['Spike']['EventId']]=row['Spike']
    assert len(original)==64
    details={}
    for entry in result['results']:
        partition=entry['partition']
        folder=PACKAGE/'relay'/('batch-'+str(partition))
        def records(key):
            with (folder/(key+'.jsonl')).open(encoding='utf8') as f:yield from map(json.loads,f)
        summary=common.read(folder/'summary.json')
        assert summary['QueuedEvents']==summary['Commands']==0 and summary['saved']==11192
        assert summary['spikes']==summary['admitted']==summary['actual']==summary['learned']==64
        assert summary['ticks']==summary['CompletedTick']==7296
        assert original=={s['spike']['EventId']:s['spike'] for s in records('events') if s['original']}
        admitted={};packets=0
        for p in records('packets'):
            packets+=1
            assert p['Fingerprint']==p['Receipt']['PacketFingerprint']
            for e,a in zip(p['Events'],p['Receipt']['Deliveries'],strict=True):
                assert e['MessageId']==a['OriginalEventId'] and a['DeliveryId'] not in admitted
                spike=original[e['MessageId']]
                assert spike['CellId']==p['Cell'] and spike['TimeMs']==a['SourceTimeMs']==e['CrossingTimeMs']
                admitted[a['DeliveryId']]=a
        assert packets==summary['packetCount']==entry['packets']
        assert len(admitted)==64 and {a['OriginalEventId'] for a in admitted.values()}==set(original)
        distribution={};changes=0
        for d,c in zip(records('deliveries'),records('contacts'),strict=True):
            key=d['OriginalMessageId'];a=admitted.pop(key)
            assert d['AppliedAtMs']==c['ProcessedMs']==a['SourceTimeMs']+2.5
            syn=a['ContactId'];i=a['TargetCell']
            assert c['MessageId']==key and c['ContactId']==syn==d['ReceivingContactId'] and i==d['ActualTargetIndex']==c['Target']
            before,after=({q['ContactId']:q for q in c[k]} for k in ('Before','After'))
            changes+=before[syn]['Weight']!=after[syn]['Weight']
            assert before.keys()==after.keys() and all(before[k]==after[k] for k in before if k!=syn)
            distribution[i]=distribution.get(i,0)+1
        assert not admitted and changes==entry['presynapticWeightChanges']==47
        peaks={i:0 for i in range(8,12)}
        for tick,t in enumerate(records('targets'),1):
            assert tick==t['Tick']
            for q in t['Targets']:peaks[q['Index']]=max(peaks[q['Index']],q['Ampa'])
        assert tick==7296 and min(peaks.values())>0 and {str(i):a for i,a in peaks.items()}==entry['peakAmpa']
        outgoing=list(records('outgoing'))
        assert len(outgoing)==entry['retainedOutgoing']==26
        assert all(not (x['IsSyntheticBackground'] or x['IsRightingCircuitSpike']) for x in outgoing)
        details[partition]=dict(packets=packets,arrivalsByCell=distribution,localWeightChanges=changes,retainedMessages=len(outgoing))
    assert set(details)=={1,17}
    for key in ('events','deliveries','contacts','targets'):
        assert common.digest(PACKAGE/'relay/batch-1'/(key+'.jsonl'))==common.digest(PACKAGE/'relay/batch-17'/(key+'.jsonl'))
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
               passedCases=332,measurements=details,originalDeliveryVerified=True,neuronalControlQualified=False,
               physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analyse.log','window-status.json','plantar-ingress.json'):shutil.copyfile(PACKAGE/name,out/name)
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

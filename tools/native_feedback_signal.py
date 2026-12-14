"""Measure the recorded peripheral response in the two completed Unity captures.

Only read original samples. Do not integrate or interpolate a membrane, invent
events, alter thresholds, replay body commands or infer physiological tuning.
"""
import gzip
import math
from pathlib import Path
import json

import native_active_feedback_analysis as evidence
import native_avatar_tendon_study as h

REVIEW=Path('D:/DNNE-build-work/native-feedback-reanalysis-20261204-91eb8e')
MANIFEST='F1680064FADFDDF6CE3002EFBBC1915E96263E697E96E4F8BD302096E38719F2'
CAPTURE='B3F4BF1EB30809C3E56343CB1645CD5EF204AEF1661ECCA4F1084F6A2AD4F4BE'

def prerequisite(original):
    """Pin the saved sample counts to the successful accounting review."""
    assert h.digest(original/'backup-manifest.json')==CAPTURE
    manifest=h.read(REVIEW/'backup-manifest.json')
    assert h.digest(REVIEW/'backup-manifest.json')==MANIFEST
    for root in (REVIEW,Path(manifest['Destination'])):
        assert h.digest(root/'backup-manifest.json')==MANIFEST
        for name in ('window-status.json','native-analysis.json','original-preservation-after.json'):
            entry,=[e for e in manifest['Files'] if e['Path']==name]
            assert h.digest(root/name)==entry['Sha256']
    assert h.read(REVIEW/'window-status.json')['OriginalFeedbackAccountingPassed']
    assert h.read(REVIEW/'original-preservation-after.json')['manifestSha256']==CAPTURE
    results=h.read(REVIEW/'native-analysis.json')
    assert results['completed'] and results['originalSourceAndNativeAccountingPassed']
    assert [c['sensorySteps'] for c in results['cases']]==[131072,262144]
    return results['cases']

def voltages(labels,values,bath):
    # Same bath reference as AvatarAfferentEventObserver.Voltage. Leave
    # intracellular calyx potentials labelled, not a trans-cleft difference.
    assert len(labels)==len(values)==len(set(labels))
    result={key:value-bath for key,value in zip(labels,values)
        if key=='hairMv' or key.endswith(('/calyxMv','/potentialMv'))}
    assert all(map(math.isfinite,result.values())) and 'hairMv' in result
    return result

class Channel:
    def __init__(self,first):
        assert math.isfinite(first)
        self.first=self.last=self.low=self.high=first
        self.low_step=self.high_step=0

    def accept(self,value,step):
        assert math.isfinite(value)
        if value<self.low:self.low,self.low_step=value,step
        if value>self.high:self.high,self.high_step=value,step
        self.last=value

    def report(self):
        return dict(first=self.first,last=self.last,minimum=self.low,maximum=self.high,
            span=self.high-self.low,minimumStep=self.low_step,maximumStep=self.high_step)

class Cell:
    def __init__(self,state,protocol):
        self.identity=state['CellId']
        self.labels=state['StateLabels']
        self.bath=state['PerilymphMv']
        self.node='axon/'+protocol['observationNode']+'/potentialMv'
        self.threshold=protocol['thresholdMv']
        self.channels={k:Channel(v) for k,v in voltages(self.labels,state['InitialValues'],self.bath).items()}
        self.axon=self.channels[self.node]
        assert any(k.endswith('/calyxMv') for k in self.channels) and math.isfinite(self.threshold)
        self.epoch=self.time=state['EpochMs']
        self.step=self.crossings=0
        self.bundle=None
        self.fingerprint=state['Fingerprint']

    def accept(self,row):
        state=row['State'];receipt=row['Original'];o=receipt['Observation'];interval=o['Interval']
        assert row['CellId']==state['CellId']==self.identity and state['Fingerprint']==self.fingerprint
        assert state['StateLabels']==self.labels and state['PerilymphMv']==self.bath and state['Failure'] is None
        assert self.step==receipt['Start']['SourceStep']==o['StartingStep']
        assert self.step+1==receipt['End']['SourceStep']==o['CompletedStep']==state['CompletedSteps']
        assert self.time==interval['StartMs']<interval['EndMs']==state['TimeMs']
        assert self.axon.last==interval['StartMv']
        actual=voltages(self.labels,state['Values'],self.bath)
        assert actual[self.node]==interval['EndMv']
        bundle=receipt['HeldBundle']['Bundle']
        nm=bundle['BundleDisplacementNanometers']
        assert self.identity==bundle['HairCellId']
        assert nm==o['BundleDisplacementNanometers']==state['MostRecentHeldInput']['BundleDisplacementNanometers']
        upward=interval['StartMv']<self.threshold<=interval['EndMv']
        assert upward==(o['Event'] is not None)
        self.crossings+=int(upward)
        self.step+=1;self.time=state['TimeMs']
        if self.bundle is None:
            self.bundle=Channel(nm)
            self.bundle.low_step=self.bundle.high_step=1
        self.bundle.accept(nm,self.step)
        for key,value in actual.items():self.channels[key].accept(value,self.step)
        return [self.step,self.time,nm,actual['hairMv'],self.axon.last,upward]

    def report(self):
        return dict(cell=self.identity,steps=self.step,epochMs=self.epoch,durationMs=self.time-self.epoch,
            observationNode=self.node,thresholdMv=self.threshold,observedCrossings=self.crossings,
            thresholdMinusHighestSampleMv=self.threshold-self.axon.high,
            heldBundleNm=self.bundle.report(),potentialsRelativeToBathMv={k:v.report() for k,v in self.channels.items()})

def controls():
    # Known non-zero bath and both threshold directions. No neuronal evaluation.
    labels=['hairMv','p/calyxMv','axon/n/potentialMv']
    assert voltages(labels,[-55,-66,-70],5)==dict(zip(labels,[-60,-71,-75]))
    c=Channel(-70)
    for i,v in enumerate([-72,-63,-63,-66],1):c.accept(v,i)
    assert c.report()==dict(first=-70,last=-66,minimum=-72,maximum=-63,span=9,minimumStep=1,maximumStep=2)
    s=dict(CellId='fixture',StateLabels=labels,PerilymphMv=5,InitialValues=[-55,-66,-70],EpochMs=3,
           Fingerprint='fixture',Failure=None)
    cell=Cell(s,dict(observationNode='n',thresholdMv=-60))
    def sample(step,start,end,event):
        o=dict(StartingStep=step,CompletedStep=step+1,BundleDisplacementNanometers=-1,Event=event,
               Interval=dict(StartMs=3+step,EndMs=4+step,StartMv=start,EndMv=end))
        return dict(CellId='fixture',State=dict(s,CompletedSteps=step+1,TimeMs=4+step,Values=[-55,-66,end+5],
            MostRecentHeldInput=dict(BundleDisplacementNanometers=-1)),Original=dict(Observation=o,
            Start=dict(SourceStep=step),End=dict(SourceStep=step+1),
            HeldBundle=dict(Bundle=dict(HairCellId='fixture',BundleDisplacementNanometers=-1))))
    for bad in (sample(0,-75,-60,None),sample(0,-74,-61,None),sample(1,-75,-59,{}),sample(0,-75,-61,{})):
        try:cell.accept(bad)
        except AssertionError:pass
        else:raise ValueError('Invalid crossing or discontinuity accepted')
        assert cell.step==0
    cell.accept(sample(0,-75,-60,{}));cell.accept(sample(1,-60,-64,None))
    assert cell.crossings==1 and cell.report()['thresholdMinusHighestSampleMv']==0
    print('Saved signal controls passed for bath offset, extrema, continuity and upward brackets.',flush=True)

def measure(original,package):
    assert h.read(package/'original-preservation-before.json')['manifestSha256']==CAPTURE
    controls()
    prior=prerequisite(original)
    protocol=h.read(original/'inputs/sensory.json')
    summaries=[]
    for n,case in zip((8192,16384),prior,strict=True):
        name=case['name'];assert name=='sensory-'+str(n)
        folder=original/'native'/name;reader=evidence.archive.Reader(folder)
        history={};head=-1;frames=0
        path=package/(name+'-signal.jsonl.gz')
        with gzip.open(path,'xt',encoding='utf-8',compresslevel=2) as out:
            for row in reader.rows(folder/'feedback.jsonl.gz'):
                frames+=1
                assert row['sequence']==frames
                if frames==1 or frames%8==0:
                    print(name,'decoding saved frame',frames,'/',case['feedbackFrames'],flush=True)
                frame=evidence.checked(row)
                current=frame['ObservedHead']['PhysicsStep']
                assert current==2+(frames-1)//(n//512)
                assert frame['Failure'] is None
                if current!=head:
                    head=current
                    print(name,'original physical interval',head-1,'/ 8',flush=True)
                for sample in frame['SensorySteps']:
                    cell=sample['CellId']
                    if cell not in history:
                        assert frames==1 and len(history)<2
                        history[cell]=Cell(sample['State'],protocol)
                    values=history[cell].accept(sample)
                    out.write(json.dumps([cell,*values],allow_nan=False,separators=(',',':'))+'\n')
                assert len(history)==2 and all(c.step==512*frames for c in history.values())
                if frames%(n//512)==0:
                    h.write(package/f'{name}-through-{head-1}.json',[c.report() for c in history.values()])
        assert frames==case['feedbackFrames'] and head==9
        assert sum(c.step for c in history.values())==case['sensorySteps']
        assert sum(c.crossings for c in history.values())==case['observedSensoryEvents']
        cells=[c.report() for c in history.values()]
        for c in cells:
            print(name,c['cell'],'duration ms',c['durationMs'],'bundle span nm',c['heldBundleNm']['span'],
                'observed axon span mV',c['potentialsRelativeToBathMv'][c['observationNode']]['span'],
                'threshold minus highest sample mV',c['thresholdMinusHighestSampleMv'],flush=True)
        summaries.append(dict(name=name,frames=frames,cells=cells,trace=path.name,sha256=h.digest(path)))
    h.write(package/'saved-signal.json',dict(completed=True,cases=summaries,sampledEndpointsOnly=True,
        sourceManifest=CAPTURE,reviewManifest=MANIFEST,modelsExecuted=False,physiologicalCalibrationQualified=False,
        traceColumns=['cell','step','neuralMs','heldBundleNm','hairRelativeToBathMv','observedAxonRelativeToBathMv','upwardBracket'],
        standingQualified=False))

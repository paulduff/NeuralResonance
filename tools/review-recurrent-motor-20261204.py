"""Reconcile operator-reported original neuronal/motor evidence, without integration."""
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/recurrent-motor-20261204-2dd271')
REVISION='329a92652db411ab58bd60606fc75071e7e75510'
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def text_hash(value):return hashlib.sha256(value.encode()).hexdigest().upper()
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');assert not out.exists()
    c=module('completed_motor_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('completed_motor_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=c.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    status=c.read(PACKAGE/'window-status.json');analysis=c.read(PACKAGE/'analysis.json')
    assert status['ComponentChecksPassed'] and status['FrozenSourceAndBinariesPreserved'] and status['ManagedRuntimePreserved']
    assert c.digest(PACKAGE/'managed-runtime-before.json')==c.digest(PACKAGE/'managed-runtime-after.json')
    frozen=module('completed_recurrent_motor',PACKAGE/'source/tools/recurrent_motor_study.py')
    saved={}
    def retain(path,value):
        name=Path(path).name;assert name not in saved;saved[name]=value
    frozen.write=retain;frozen.check_tests(PACKAGE)
    assert saved=={'analysis.json':analysis}
    active=c.read(PACKAGE/'recurrent-motor-evidence/actual-recurrent-motor.json')
    state=active['MotorState'];assert state['Failure'] is None and state['Pending'] is None
    assert len(state['Cells'])==2 and analysis['originalReticularEvents']==527 and analysis['observedMotorEmissions']==2
    assert sum(c['Cell']['AdmittedEvents'] for c in state['Cells'])==sum(c['Cell']['DeliveredEvents'] for c in state['Cells'])==527
    rows=[];ids=[]
    for cell in state['Cells']:
        assert not cell['Faulted'] and len(cell['Cell']['Contacts'])==128
        assert all(not contact['Faulted'] for contact in cell['Cell']['Contacts'])
        emissions=cell['Emissions'];crossings=cell['Cell']['Crossings']
        assert [e['FiredAtNeuralMs'] for e in emissions]==crossings and len(emissions)==1
        ids.extend(e['MessageId'] for e in emissions)
        rows.append(dict(instance=emissions[0]['SourceInstanceKey'],neuron=emissions[0]['SourceNeuronId'],
            completedThroughNeuralMs=cell['Cell']['TimeMs'],admitted=cell['Cell']['AdmittedEvents'],delivered=cell['Cell']['DeliveredEvents'],
            crossings=crossings,originalEmissions=emissions,contacts=len(cell['Cell']['Contacts'])))
    assert len(set(ids))==2
    samples=0;last=None
    for i,frame in enumerate(active['MotorFrames'],1):
        assert frame['Sequence']==i and text_hash(frame['CanonicalJson'])==frame['Sha256'] and frame['MotorBatches']==[]
        last=json.loads(frame['CanonicalJson']);assert last['Failure'] is None and last['OutputAttached'] is False
        samples+=len(last['MotorSamples'])
    assert last['Cells']==state['Cells'] and samples==672 and not active['MotorFrames'][-1]['MoreKnownWork']
    assert not any(analysis[k] for k in ('independentCoupledAccuracyQualified','physiologicalFiringQualified','standingQualified'))
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,package=str(PACKAGE),revision=REVISION,
        preservation=proof,savedAccountingReproducedExactly=True,passedCases=219,newBranchCases=13,originalReticularEvents=527,
        deliveredMotorContactEvents=527,observedMotorEmissions=2,motorSamples=samples,motorCells=rows,
        originalRecurrentPartitionPreserved=True,upstreamInputsPrescribed=True,drivenMuscleOutputAttached=False,
        independentCoupledAccuracyQualified=False,physiologicalRecruitmentQualified=False,liveBrainAuthorityQualified=False,
        muscleResponseQualified=False,standingQualified=False,newModelsExecuted=False,newTestsExecuted=False)
    out.mkdir()
    (out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('analysis.json','window-status.json'):
        shutil.copyfile(PACKAGE/name,out/name);assert c.digest(PACKAGE/name)==c.digest(out/name)
    print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()

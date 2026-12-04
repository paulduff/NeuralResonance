"""Review a reported failure without rerunning tests or relabelling it as passing."""
from collections import Counter
from datetime import datetime,timezone
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/native-feedback-20261204-ac5cba')
REVISION='6fef573dc73fc6030fde0a73f01a6785d41822ce'
FAILURE='NeuralResonanceEngine.DNNE.Tests.NativeCanalMotorLoopTests.ACompletedNativeStepWithLostReplyFaultsWithoutResendingItsCommand'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');assert not out.exists()
    c=module('feedback_failed_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('feedback_failed_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=c.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,expected_status='FAILED',expected_exit=1,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    assert c.digest(PACKAGE/'managed-runtime-before.json')==c.digest(PACKAGE/'managed-runtime-after.json')
    frozen=module('feedback_failed_protocol',PACKAGE/'source/tools/native_feedback_study.py');frozen.preflight(PACKAGE)
    ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'};tree=ET.parse(PACKAGE/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)}
    cases=tree.findall('.//t:UnitTestResult',ns);counts=Counter();failed=[]
    for row in cases:
        method=definitions[row.attrib['testId']];name=method['className'].split(',')[0]+'.'+method['name'];counts[name]+=1
        if row.attrib['outcome']!='Passed':
            assert row.attrib['outcome']=='Failed'
            failed.append(dict(name=name,message=row.find('.//t:Message',ns).text))
    assert len(cases)==408 and dict(counts)==c.read(PACKAGE/'configuration.json')['ExpectedTestMethods']
    assert len(failed)==1 and failed[0]['name']==FAILURE
    assert 'Expected: 2' in failed[0]['message'] and 'Actual:   1' in failed[0]['message']
    assert not (PACKAGE/'analysis.json').exists(),'The stopped analyzer must not be represented as completed.'
    # Limited saved-prefix checks. Do not bypass the failed TRX assertion in the
    # original analyzer or claim that its unexecuted complete analysis passed.
    frames=[];final=None
    with gzip.open(PACKAGE/'native-feedback-evidence/peer-loop.jsonl.gz','rt',encoding='utf-8') as stream:
        for line in stream:
            row=json.loads(line)
            if 'Final' in row:assert final is None;final=row;continue
            assert final is None and row['Sequence']==len(frames)+1
            assert hashlib.sha256(row['CanonicalJson'].encode()).hexdigest().upper()==row['Sha256']
            frame=json.loads(row['CanonicalJson']);interval,chunk=divmod(len(frames),4)
            assert frame['Failure'] is None and row['IntervalComplete']==(chunk==3)
            assert frame['ObservedHead']['PhysicsStep']==interval+2 and len(frame['SensorySteps'])==8
            assert frame['MotorFrame']['CloseBodyIntervalRequested']==(chunk==3)
            assert (frame['MotorFrame']['ClosedStep'] is not None)==(chunk==3)
            assert all(s['CompletedSteps']==s['AcknowledgedSteps']==interval*16+(chunk+1)*4 for s in frame['SensoryState']['Sources'])
            frames.append(row['Sha256'])
    assert len(frames)==8 and final['Final']['CompletedIntervals']==2 and final['Final']['Failure'] is None
    assert final['PrescribedProtocolPeer'] and final['PassiveSensoryControl'] and final['NativeUnityExecuted'] is False
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,package=str(PACKAGE),revision=REVISION,
        preservation=proof,originalStatus='FAILED',originalExitCode=1,totalCases=408,passedCases=407,failedCases=failed,
        savedFrameHashesVerified=8,savedPhysicalFeedbackIntervals=2,savedSensorySteps=64,
        originalCompleteAnalyzerExecuted=False,originalBoundsChanged=False,
        diagnosis='The fixture drops the first reply after arming, which is the pre-step geometry inspection. The test incorrectly expected a lost step reply. Preserve that fault case and target the step separately.',
        diagnosisBasis='Frozen test, Peer.ReadReply, AvatarCausalMotorPlant.CheckCurrent/CaptureAt and NativeArticulatedBody.CaptureGeometry call order; the failure remains FAILED.',
        newModelsExecuted=False,newTestsExecuted=False,nativeUnityExecuted=False,physiologyQualified=False,standingQualified=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in ('window-status.json','focused-tests.log'):shutil.copyfile(PACKAGE/name,out/name)
    print(json.dumps(dict(preservation=proof,totalCases=408,passedCases=407,failedCases=failed,
        savedFrames=8,originalStatus='FAILED',newModelsExecuted=False)),flush=True)
if __name__=='__main__':main()

"""Review reported-completed native logging failure; never integrate a model."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/native-active-feedback-20261204-ca873d')
REVISION='03aed0ba014cc0663231770c9eddb6f3042957fa'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists()
    c=module('active_failed_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('active_failed_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=c.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,expected_status='FAILED',expected_exit=1,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    status=c.read(PACKAGE/'window-status.json');assert status['PassedTests']==58 and status['ComponentChecksPassed']
    assert c.digest(PACKAGE/'managed-runtime-before.json')==c.digest(PACKAGE/'managed-runtime-after.json')
    frozen=module('active_failed_protocol',PACKAGE/'source/tools/native_active_feedback_study.py');reproduced=[]
    def compare_saved(path,value):
        name=Path(path).name;assert name not in reproduced and value==c.read(PACKAGE/name),name;reproduced.append(name)
    frozen.write=compare_saved;frozen.previous.write=compare_saved;frozen.check_tests(PACKAGE)
    assert set(reproduced)=={'analysis.json','arbor-analysis.json','setup-analysis.json'}
    cases=[];decoder=json.JSONDecoder()
    for name,length in [('sensory-8192',197008950),('sensory-16384',191967360)]:
        folder=PACKAGE/'native'/name;text=(folder/'failure.json').read_text(encoding='utf-8-sig')
        try:json.loads(text)
        except json.JSONDecodeError:pass
        else:raise AssertionError('The original failure capture is expected to be truncated.')
        error,end=decoder.raw_decode(text,len('{"error":'))
        assert f'length {length} is too large' in error and 'line 133' in error
        key=',"lastAcknowledgedJson":';assert text[end:].startswith(key)
        original,end=decoder.raw_decode(text,end+len(key));endpoint=json.loads(original)
        assert endpoint['physicsStep']==2 and endpoint['operation']=='inspect' and endpoint['isolated']
        key=',"lastHead":';assert text[end:].startswith(key)
        # Utf8JsonWriter's unflushed tail stops within LastHead, before the
        # oversized loop string. Do not invent a repaired complete snapshot.
        assert text[end+len(key):].startswith('{"physicsStep":2,')
        assert (folder/'feedback.jsonl.gz').stat().st_size==0 and not (folder/'final.json').exists()
        cases.append(dict(name=name,originalError=error,originalFailureFileTruncated=True,
            canonicalCharacterCount=length,lastAcknowledgedPhysicsStep=2,
            savedFullFeedbackFrames=0,lastNativeEndpoint=endpoint,lastHeadCaptureIncomplete=True))
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,package=str(PACKAGE),revision=REVISION,
        preservation=proof,originalStatus='FAILED',passedCases=58,savedComponentAnalysesReproduced=reproduced,
        actualUnityExecuted=True,firstActivePhysicalStepObserved=True,fullFeedbackAccountingQualified=False,
        diagnosis='The first returned canonical feedback string exceeded the outer JSON string writer limit. The failure serializer repeated that limit and left truncated failure records.',
        originalNeuralEquationsChanged=False,originalLimitsChanged=False,newModelsExecuted=False,newTestsExecuted=False,
        physiologicalControlQualified=False,standingQualified=False,cases=cases)
    out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in reproduced+['window-status.json','native-feedback.log']:shutil.copyfile(PACKAGE/name,out/name)
    backup.mkdir();entries=[]
    for path in sorted(out.iterdir()):
        target=backup/path.name;shutil.copyfile(path,target);assert c.digest(path)==c.digest(target)
        entries.append(dict(Path=path.name,Bytes=path.stat().st_size,Sha256=c.digest(path),LogByteSnapshot=False))
    manifest=json.dumps(dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries),indent=2)+'\n'
    for folder in (out,backup):(folder/'backup-manifest.json').write_text(manifest,encoding='utf-8')
    print(json.dumps(dict(preservation=proof,passedCases=58,originalStatus='FAILED',actualUnityExecuted=True,
        fullFeedbackFramesSaved=0,reviewFiles=len(entries),reviewBackup=str(backup))),flush=True)
if __name__=='__main__':main()

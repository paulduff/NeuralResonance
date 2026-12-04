"""Review reported-completed feedback/axon evidence; execute no model or test."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/native-feedback-20261204-6d9bfa')

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review')
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists()
    c=module('completed_feedback_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('completed_feedback_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    revision=c.read(PACKAGE/'configuration.json')['Revision'];assert revision.startswith('1b6689f')
    proof=c.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],revision,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,revision)
    assert c.digest(PACKAGE/'managed-runtime-before.json')==c.digest(PACKAGE/'managed-runtime-after.json')
    status=c.read(PACKAGE/'window-status.json');assert status['PassedTests']==415
    frozen=module('completed_feedback_protocol',PACKAGE/'source/tools/native_feedback_study.py')
    reproduced=[]
    def compare_saved(path,value):
        name=Path(path).name
        assert name not in reproduced and value==c.read(PACKAGE/name),name
        reproduced.append(name)
    frozen.write=compare_saved;frozen.check_tests(PACKAGE)
    assert set(reproduced)=={'analysis.json','arbor-analysis.json','branch-analysis.json','motor-body-analysis.json','head-boundary-analysis.json'}
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,
        package=str(PACKAGE),revision=revision,preservation=proof,passedCases=415,
        reproducedFiles=reproduced,savedArithmeticReproducedExactly=True,
        feedback=c.read(PACKAGE/'analysis.json'),arbor=c.read(PACKAGE/'arbor-analysis.json'),
        originalFailurePreserved='native-feedback-20261204-ac5cba remains FAILED',
        newModelsExecuted=False,newTestsExecuted=False,nativeUnityExecuted=False,
        physiologicalRecruitmentQualified=False,standingQualified=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in reproduced+['window-status.json']:shutil.copyfile(PACKAGE/name,out/name)
    backup.mkdir();entries=[]
    for path in sorted(out.iterdir()):
        target=backup/path.name;shutil.copyfile(path,target)
        assert c.digest(path)==c.digest(target)
        entries.append(dict(Path=path.name,Bytes=path.stat().st_size,Sha256=c.digest(path),LogByteSnapshot=False))
    manifest=dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries)
    text=json.dumps(manifest,indent=2)+'\n'
    for folder in (out,backup):(folder/'backup-manifest.json').write_text(text,encoding='utf-8')
    print(json.dumps(dict(passedCases=415,preservation=proof,sourceSpikes=result['arbor']['sourceEmissions'],
        separatelyDeliveredBoutons=result['arbor']['detailedMotorContactEvents'],reviewFiles=len(entries),
        reviewBackup=str(backup),nativeUnityExecuted=False,standingQualified=False)),flush=True)

if __name__=='__main__':main()

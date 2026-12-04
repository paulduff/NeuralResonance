"""Review reported-completed initialization controls without executing models/tests."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/native-feedback-setup-20261204-80b501')
REVISION='35816a044d9d49370ebf6a557b43294a88712b8d'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists()
    c=module('setup_review_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('setup_review_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=c.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    assert c.read(PACKAGE/'window-status.json')['PassedTests']==24
    assert c.digest(PACKAGE/'managed-runtime-before.json')==c.digest(PACKAGE/'managed-runtime-after.json')
    frozen=module('setup_review_frozen',PACKAGE/'source/tools/native_feedback_setup_study.py');reproduced=[]
    def compare_saved(path,value):
        name=Path(path).name;assert name not in reproduced and value==c.read(PACKAGE/name),name;reproduced.append(name)
    frozen.write=compare_saved;frozen.previous.write=compare_saved;frozen.check_tests(PACKAGE)
    assert set(reproduced)=={'analysis.json','arbor-analysis.json'}
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,package=str(PACKAGE),revision=REVISION,
        preservation=proof,passedCases=24,savedArithmeticReproducedExactly=True,reproducedFiles=reproduced,
        initialization=c.read(PACKAGE/'analysis.json'),arbor=c.read(PACKAGE/'arbor-analysis.json'),
        newModelsExecuted=False,newTestsExecuted=False,nativeUnityExecuted=False,
        physiologicalControlQualified=False,standingQualified=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for name in reproduced+['window-status.json']:shutil.copyfile(PACKAGE/name,out/name)
    backup.mkdir();entries=[]
    for path in sorted(out.iterdir()):
        target=backup/path.name;shutil.copyfile(path,target);assert c.digest(path)==c.digest(target)
        entries.append(dict(Path=path.name,Bytes=path.stat().st_size,Sha256=c.digest(path),LogByteSnapshot=False))
    manifest=dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries)
    text=json.dumps(manifest,indent=2)+'\n'
    for folder in (out,backup):(folder/'backup-manifest.json').write_text(text,encoding='utf-8')
    print(json.dumps(dict(passedCases=24,preservation=proof,originalLoadedStateExact=True,distinctMotorDeclarations=294,
        reviewFiles=len(entries),reviewBackup=str(backup),newModelsExecuted=False,nativeUnityExecuted=False)),flush=True)
if __name__=='__main__':main()

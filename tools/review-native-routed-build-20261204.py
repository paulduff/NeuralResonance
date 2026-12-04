"""Review the operator-completed licensing failure; no model or test execution."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/native-routed-path-20261204-daad83')
REVISION='13885cb1bb7d716d4a147e32c8ab6bbc76d79ca0'

def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    output=ROOT/'artifacts'/(PACKAGE.name+'-review');assert not output.exists()
    c=module('routed_review_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    a=module('routed_review_git',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    review=c.verify(PACKAGE,[],REVISION,'FAILED',1,1000)
    review['verifiedGitFiles']=a.source_archive(c,PACKAGE,REVISION)
    status=c.read(PACKAGE/'window-status.json')
    assert status['PassedAvatarBuildInputChecks']==8 and status['FrozenInputsPreserved']
    assert not any(status[k] for k in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledTrajectoryQualified','AnatomicalCalibrationQualified','NeuronalAuthorityQualified','AvatarStandingQualified'))
    controls=(PACKAGE/'avatar-input-controls.log').read_text(encoding='utf-8-sig')
    assert controls.count(' ... ok')==8 and 'Ran 8 tests in ' in controls and controls.rstrip().endswith('OK')
    log=(PACKAGE/'player/build.log').read_text(encoding='utf-8-sig')
    assert 'Access token is unavailable; failed to update' in log
    assert 'No valid Unity Editor license found. Please activate your license.' in log
    assert 'Application will terminate with return code 198' in log
    assert not (PACKAGE/'native').exists() and not (PACKAGE/'analysis.json').exists() and not (PACKAGE/'player/build-result.json').exists()
    review.update(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,
        passedAssetInputControls=8,unityBuildCompleted=False,editorExitCode=198,
        failureCategory='Unity Editor licence unavailable',nativeCasesExecuted=0,
        modelsExecutedDuringReview=False,testsExecutedDuringReview=False,
        originalFailurePreserved=True,numericalBoundsChanged=False,
        neuronalAuthorityQualified=False,avatarStandingQualified=False)
    output.mkdir();(output/'review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
    for src,dst in [('window-status.json','window-status.json'),('avatar-input-controls.log','avatar-input-controls.log'),('player/build.log','build.log')]:shutil.copyfile(PACKAGE/src,output/dst)
    shutil.copyfile(__file__,output/Path(__file__).name)
    print('Verified original/backup, frozen Git source, eight passing controls and licensing exit 198. No native cases executed.',flush=True)

if __name__=='__main__':main()

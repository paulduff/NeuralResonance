"""Review the two operator-reported owner studies without executing models/tests."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
STUDIES=(
    ('canal-boundary-20261204-3015e5','c0d4a433e1e68126e2af78ee2a06466c7ee6de5b','canal_boundary_study.py',68),
    ('recurrent-body-20261204-0a23db','56693b2b9989b7787ec830cd6e1bf2a07e6683b6','recurrent_body_study.py',285),
)

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    c=module('completed_owner_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('completed_owner_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    for name,revision,script,total in STUDIES:
        package=Path('D:/DNNE-build-work')/name;out=ROOT/'artifacts'/(name+'-review')
        assert not out.exists(),out
        proof=c.verify(package,['test-binaries.json','probe-binaries.json'],revision,progress_every=1000)
        proof['verifiedGitFiles']=archive.source_archive(c,package,revision)
        assert c.digest(package/'managed-runtime-before.json')==c.digest(package/'managed-runtime-after.json')
        status=c.read(package/'window-status.json');analysis=c.read(package/'analysis.json')
        assert status['Status']=='DIAGNOSTICS_COMPLETE' and status['PassedTests']==total and status['ExitCode']==0
        frozen=module('completed_'+name.replace('-','_'),package/'source/tools'/script)
        reproduced=[]
        def check_saved(path,value):
            filename=Path(path).name
            assert filename not in reproduced and value==c.read(package/filename),filename
            reproduced.append(filename)
        frozen.write=check_saved;frozen.check_tests(package)
        assert set(reproduced)==({'analysis.json'} if total==68 else {'analysis.json','branch-analysis.json'})
        result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,
            package=str(package),revision=revision,preservation=proof,passedCases=total,
            savedArithmeticReproducedExactly=True,reproducedFiles=reproduced,
            newModelsExecuted=False,newTestsExecuted=False,nativeUnityExecuted=False,
            independentCoupledAccuracyQualified=False,physiologicalRecruitmentQualified=False,standingQualified=False)
        if total==285:
            cases=analysis['cases'];quiet,driven,retry=cases
            assert quiet['originalMotorEmissions']==driven['originalMotorEmissions']==retry['originalMotorEmissions']==2
            result['drivenMinusQuiet']=dict(
                maximumActivation=driven['maximumActivation']-quiet['maximumActivation'],
                maximumActiveForceNewtons=driven['maximumActiveForceNewtons']-quiet['maximumActiveForceNewtons'],
                finalAnglesRadians=[d-q for d,q in zip(driven['angles'],quiet['angles'])],
                finalSpeedsRadiansPerSecond=[d-q for d,q in zip(driven['speeds'],quiet['speeds'])])
            summary=c.read(package/'recurrent-body-evidence/comparison.json')
            result['originalEmissionsByCondition']={key:[e for cell in summary[key]['Cells'] for e in cell['Emissions']]
                for key in ('Quiet','Driven','Retry')}
            result['interpretation']='Real event/axon/muscle delivery and exact retry state; both quiet and driven emitted two spikes. The tiny body difference is not useful control or standing.'
        out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        for filename in ['window-status.json',*reproduced]:
            shutil.copyfile(package/filename,out/filename);assert c.digest(package/filename)==c.digest(out/filename)
        print(json.dumps(dict(name=name,passedCases=total,preservation=proof,reproduced=reproduced,
            drivenMinusQuiet=result.get('drivenMinusQuiet'),newModelsExecuted=False)),flush=True)

if __name__=='__main__':main()

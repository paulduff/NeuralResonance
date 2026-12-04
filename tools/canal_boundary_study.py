"""Freeze an observed-head boundary for the existing sensory nucleus; no pending study access."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import importlib.util
import json
import re
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path); result=importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result
h=module('recurrent_package_helpers',ROOT/'tools/native_avatar_tendon_study.py')
epoch=module('recurrent_runtime_helpers',ROOT/'tools/fresh_motor_epoch_study.py')
COUNTS=dict(CanalConvergenceConnectionTests=12,CanalNucleusProjectionTests=3,CanalNucleusConnectionTests=10,
    ConvergentAfferentIngressTests=14,VestibularProjectionOutboxTests=11,VestibularProjectionReceiverTests=11,
    CanalObservedHeadBoundaryTests=6,SolutionManifestTests=1)
h.COUNTS=COUNTS
read,write,digest=h.read,h.write,h.digest
TOTAL=68
BASE='1ecf3ef'

def inventory():
    result={}
    for cls,count in COUNTS.items():
        code=(ROOT/'tests/NeuralResonanceEngine.DNNE.Tests'/f'{cls}.cs').read_text(encoding='utf-8-sig')
        # Allow comments between xUnit attributes and after InlineData. Keep the
        # declared method multiplicity fixed; discovery omissions must fail.
        code=re.sub(r'(?m)^\s*//[^\n]*|(?<=\])\s*//[^\n]*','',code)
        methods=re.findall(r'((?:\s*\[[^\n]+\])+\s*)public\s+(?:async\s+)?(?:void|Task)\s+(\w+)\(',code)
        found={name:(1 if '[Fact]' in attrs else attrs.count('[InlineData(')) for attrs,name in methods if '[Fact]' in attrs or '[Theory]' in attrs}
        assert sum(found.values())==count and all(found.values()),(cls,found)
        result.update({'NeuralResonanceEngine.DNNE.Tests.'+cls+'.'+name:n for name,n in found.items()})
    return result

def prepare():
    assert not h.git('status','--porcelain'),'Commit clean source first.'
    revision=h.git('rev-parse','HEAD'); assert revision==h.git('rev-parse','origin/main'),'Push first.'
    base=h.git('rev-parse',BASE)
    assert not h.git('diff','--name-only',base,revision,'--','src','Structures','ControlProgram','Protocol','Shared.Contracts','UnityWorld','connectivity')
    changes=h.git('diff','--name-only',base,revision,'--','tools/NativeMotorBridgeProbe','tests').splitlines()
    expected=['tests/NeuralResonanceEngine.DNNE.Tests/CanalNucleusProjectionTests.cs',
        'tests/NeuralResonanceEngine.DNNE.Tests/CanalObservedHeadBoundaryTests.cs',
        'tools/NativeMotorBridgeProbe/CanalConvergenceConnection.cs']
    assert sorted(changes)==sorted(expected),changes
    methods=inventory(); assert sum(methods.values())==TOTAL
    name='canal-boundary-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    package=Path('D:/DNNE-build-work')/name; backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not package.exists() and not backup.exists(); package.mkdir()
    subprocess.run(['git','archive','--format=zip','--output='+str(package/'source.zip'),revision],cwd=ROOT,check=True)
    with ZipFile(package/'source.zip') as archive:
        for entry in archive.infolist():
            path=PurePosixPath(entry.filename)
            assert not path.is_absolute() and '..' not in path.parts and ':' not in entry.filename and '\\' not in entry.filename
            assert ((entry.external_attr>>16)&0o170000)!=0o120000
            target=package/'source'/path
            if entry.is_dir(): target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream: stream.write(archive.read(entry))
    shutil.copyfile(package/'source/tools/backup-unity-run.ps1',package/'backup-run.ps1')
    write(package/'source-declaration.json',dict(baseRevision=base,candidateRevision=revision,changedOwnerAndTestFiles=changes,
        biologicalKernelsChanged=False,existingFixtureHooksChanged=True,existingTestMethodsChanged=False,liveHostSelected=False,pendingRunsAccessed=False))
    (package/'owner-change.patch').write_bytes(subprocess.check_output(['git','diff',base,revision,'--','tools/NativeMotorBridgeProbe','tests'],cwd=ROOT))
    dotnet=Path(shutil.which('dotnet')); python=Path(sys.executable)
    write(package/'configuration.json',dict(Revision=revision,BaseRevision=base,CanalObservedHeadBoundaryStudy=True,NoLiveMonitoring=True,
        BackupDestination=str(backup),PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),ExpectedTestCases=TOTAL,ExpectedClassCounts=COUNTS,
        ExpectedTestMethods=methods,TestFilter='|'.join('FullyQualifiedName~'+c for c in COUNTS),
        PackageFiles=[dict(Path=p.relative_to(package).as_posix(),Sha256=digest(p)) for p in sorted(package.rglob('*')) if p.is_file()],
        UpstreamInputsPrescribed=True,NativeUnityExecuted=False,LiveBrainAccessed=False,OldSavesLoaded=False,
        IndependentCoupledAccuracyQualified=False,PhysiologicalFiringQualified=False,StandingQualified=False))
    preflight(package); print(str(package),flush=True)

def preflight(package):
    cfg=read(package/'configuration.json')
    assert cfg['CanalObservedHeadBoundaryStudy'] and cfg['NoLiveMonitoring'] and cfg['UpstreamInputsPrescribed']
    assert cfg['ExpectedTestCases']==TOTAL and cfg['ExpectedClassCounts']==COUNTS and cfg['ExpectedTestMethods']==inventory()
    for key in ('NativeUnityExecuted','LiveBrainAccessed','OldSavesLoaded','IndependentCoupledAccuracyQualified','PhysiologicalFiringQualified','StandingQualified'):
        assert cfg[key] is False,key
    for entry in cfg['PackageFiles']: assert digest(package/entry['Path'])==entry['Sha256'],entry['Path']
    for name in ('Python','Dotnet'): assert digest(cfg[name+'Executable'])==cfg[name+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime()
    declaration=read(package/'source-declaration.json')
    assert declaration['candidateRevision']==cfg['Revision'] and declaration['baseRevision']==cfg['BaseRevision']
    assert declaration['existingFixtureHooksChanged']
    assert not any(declaration[k] for k in ('biologicalKernelsChanged','existingTestMethodsChanged','liveHostSelected','pendingRunsAccessed'))
    print('Original sensory/neuronal equations and default timing retained; optional observed-head scheduling and fixture hooks recorded. No model/test or pending run accessed by preflight.',flush=True)

def check_tests(package):
    import hashlib
    preflight(package);cfg=read(package/'configuration.json');epoch.runtime(package)
    ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'}
    tree=ET.parse(package/'test-results/focused.trx')
    definitions={x.attrib['id']:x.find('t:TestMethod',ns).attrib for x in tree.findall('.//t:UnitTest',ns)}
    rows=tree.findall('.//t:UnitTestResult',ns);actual=Counter()
    for row in rows:
        assert row.attrib['outcome']=='Passed',row.attrib
        method=definitions[row.attrib['testId']];actual[method['className'].split(',')[0]+'.'+method['name']]+=1
    assert len(rows)==TOTAL and dict(actual)==cfg['ExpectedTestMethods']
    directory=package/'boundary-evidence';assert {p.name for p in directory.iterdir()}=={'prefix.json','delayed-events.json'}
    prefix=read(directory/'prefix.json');delayed=read(directory/'delayed-events.json')
    def frame(item):
        assert hashlib.sha256(item['CanonicalJson'].encode()).hexdigest().upper()==item['Sha256']
        result=json.loads(item['CanonicalJson']);assert result['Failure'] is None;return result
    original=frame(prefix['Original']);bounded=frame(prefix['Bounded'])
    assert prefix['OriginalPrefixEqual'] and prefix['NumericalTolerance']==0
    assert prefix['ExcludedAcrossExecutions']==['OutboundSpikes.MessageId']
    assert 'ReceiverTimePolicy' not in original and original['ReceiverTicks']==5 and original['ReceiverThroughMs']==1000.4375
    assert bounded['ReceiverTimePolicy']=='ObservedHeadEndpoint' and bounded['ReceiverTicks']==2
    assert bounded['ReceiverThroughMs']==bounded['ObservedHeadThroughMs']==1000.25
    def canonical(text):
        value=json.loads(text)
        for event in value['OutboundSpikes']:event['MessageId']='00000000-0000-0000-0000-000000000000'
        return value
    assert [canonical(x) for x in original['ReceiverStepJson'][:2]]==[canonical(x) for x in bounded['ReceiverStepJson']]
    assert len(delayed['Frames'])==3 and delayed['OriginalDelayMs']==.25 and delayed['PassiveAnalyticSource']
    events=delayed['Events'];assert len(events)==2 and len(delayed['Deliveries'])==2
    seen=[];physical_observations=[];crossings=[]
    for i,item in enumerate(delayed['Frames']):
        value=frame(item);assert value['ReceiverTimePolicy']=='ObservedHeadEndpoint'
        assert value['ReceiverTicks']==2*(i+1) and value['ReceiverThroughMs']==value['ObservedHeadThroughMs']==1000.25+i*.125
        assert [json.loads(s)['Ack']['Tick'] for s in value['ReceiverStepJson']]==[2*i+1,2*i+2]
        heads=json.loads(value['HeadInputJson']);assert len(heads)==2 and all(h['Observation']['PhysicsStep']==52+i for h in heads)
        physical_observations.append(52+i)
        for packet in value['Packets']:
            assert packet['CompletedStep']==16*(i+1)
            crossings.extend(e['CrossingTimeMs'] for e in packet['Events'])
        if i==0:assert not value['ActualDeliveries']
        seen.extend(value['ActualDeliveries'])
    assert seen==delayed['Deliveries'] and len(crossings)==2
    assert sorted(crossings)==sorted(e['TimestampMs'] for e in events.values())
    for delivery in seen:
        original_event=events[delivery['OriginalMessageId']]
        assert json.loads(delivery['OriginalJson'])==original_event
        assert delivery['ArrivalAtMs']==delivery['AppliedAtMs']==original_event['TimestampMs']+.25
    for evidence in (prefix,delayed):
        assert evidence['PhysiologicalFiringQualified'] is False and evidence['StandingQualified'] is False
    write(package/'analysis.json',dict(completed=True,componentChecksPassed=True,passedCases=TOTAL,newBoundaryCases=6,
        originalReceiverPrefixEqual=True,originalDelayMs=.25,originalEvents=len(events),actualDeliveries=len(seen),
        physicalObservations=physical_observations,passiveAnalyticSource=True,originalDefaultHorizonRetained=True,
        nativeUnityExecuted=False,activeSensoryAccuracyQualified=False,physiologicalFiringQualified=False,standingQualified=False))
    print('Original receiver prefix, delayed contacts and observed-head boundaries reconciled. Active sensory feedback and standing remain separate.',flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must remain enabled.')
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','preflight','runtime','check-tests']);parser.add_argument('package',nargs='?',type=Path);args=parser.parse_args()
    if args.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=epoch.runtime,**{'check-tests':check_tests})[args.stage](args.package.resolve())

"""Inspect the six reported outcomes and preserve the failed peer analysis unchanged."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import plantar_observation_study as checks

def module(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/'tools'/file)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

common=module('completed_files','review-olive-and-motor-20261109.py')
archive=module('completed_archive','review-spindle-root-and-causal-motor-20261113.py')
read,digest=common.read,common.digest


def editor(pkg,status,proof):
    cfg=read(pkg/'configuration.json');data=read(pkg/'editor-display.json')
    assert status['PassedTests']==17 and status['PassedRendererCases']==len(data['passed'])==12
    assert data['passed']==cfg['RendererChecks'] and not data['liveWorld'] and not data['browserLayoutTested']
    assert json.loads((pkg/'editor.log').read_text(encoding='utf8').splitlines()[-1])==data
    proof['nodeRuntimeSha256']=cfg['NodeExecutableSha256']
    return data,['editor.log','editor-display.json']

def sole(pkg,status,proof):
    assert status['PassedTests']==266 and status['PassedAvatarBuildInputChecks']==8
    assert status['NativeUnityExecuted'] and status['UnityBuildSucceeded']
    player=pkg/'player'
    binaries=read(pkg/'player-files.json')
    paths={Path(row['Path']).resolve() for row in binaries}
    assert len(paths)==len(binaries) and paths=={p for p in player.rglob('*') if p.is_file()}
    assert player/'DNNE Unity World.exe' in paths and all(digest(Path(row['Path']))==row['Sha256'] for row in binaries)
    proof['verifiedPlayerFiles']=len(paths)

    a=read(pkg/'sole-start.json')
    assert a['rawAndMotionRepeat'] and a['earlyBilateralObserved'] and a['mechanicalChecksPassed']
    assert a['earlyBilateralInputSupported'] and not a['standingQualified']
    assert sorted(a['cases'])==sorted(status['NativePlayerSessions'])==['drop','floor','floor-half','floor-repeat','half-step']
    cases={};files=['sole-start.json']
    for name,q in a['cases'].items():
        assert q['passed'] and q['hostMatches'] and q['vectorAccounting'] and q['legacyMatches']
        assert len(read(pkg/(name+'-support.json')))==q['endpoints']==(101 if 'half' in name else 51)
        if name.startswith('floor'):
            f=pkg/'native'/name/'tendon-bridge'
            for stem in ('placement-links','placement-mechanics'):
                assert digest(f/(stem+'-before.json'))==digest(f/(stem+'-after.json'))
            links=read(f/'placement-links-after.json')['links']
            assert len(links)==15 and all(l['solverIterations']==24 and l['solverVelocityIterations']==12 for l in links)
            placement=read(pkg/(name+'-placement.json'))
            assert placement['passed'] and placement['sameGeometry'] and q['placementVerified']
            files.append(name+'-placement.json')
        else:assert q['priorRawPointsReproduced']
        cases[name]=q['support']
    return cases,files

def transfer(pkg,status,proof):
    a=read(pkg/'transfer-analysis.json')
    assert status['PassedTests']==139 and status['TransferAccountingPassed']
    assert a['accountingPassed'] and a['originalFinalStatesExact'] and a['steps']==540672
    assert len(a['rightCanalTraceSha256'])==2 and len(set(a['rightCanalTraceSha256'].values()))==1
    assert len(a['sources'])==4 and all(s['steps']==135168 and s['events']==0 for s in a['sources'].values())
    return {s['neuron']:{key:[s['allSteps'][key][m] for m in ('low','high')]
        for key in ('bundleNm','hairMv','calciumInwardPa','axialPa','axonMv')} for s in a['sources'].values()},['transfer-analysis.json','analyse.log']

def touch(pkg,status,proof):
    a=read(pkg/'transfer-analysis.json')
    assert status['PassedTests']==364 and status['PlantarTransferAccountingPassed']
    assert a['accountingPassed'] and not a['measuredSkinStress'] and len(a['cases'])==15
    for name,s in a['cases'].items():
        assert s['spikes']==s['applied']+s['queued'] and s['endpointCount']==(101 if name.startswith('half-step') else 51)
        assert len(s['fields'])==8 and s['spinalTicks']==1600
        if name.endswith('cut'):assert s['spikes']==0
    return {k:{key:s[key] for key in ('spikes','applied','queued','weightChanges','outgoing','refinementErrors')}
        for k,s in a['cases'].items()},['transfer-analysis.json','analyse.log']

def shared(pkg,status,proof):
    a=read(pkg/'shared-spinal.json')
    assert a['accountingPassed'] and a['partitionPreserved'] and len(a['histories'])==5
    assert len(list((pkg/'shared-spinal').glob('*.json.gz')))==10
    if status['Status']=='FAILED':
        assert status['PassedTests']==389 and 'analyse.log exited 1' in status['Error']
        assert "new['CommandSequence']+1" in (pkg/'analyse.log').read_text(encoding='utf8')
        proof['retainedPeerSha256']=digest(pkg/'plantar-peer/peer.jsonl.gz')
    else:
        assert status['PassedTests']==373 and status['SharedSpinalAccountingPassed']
    return a['effects'],['shared-spinal.json','analyse.log']

def review(name,revision,manifest,inspect):
    pkg=Path('D:/DNNE-build-work')/name
    out=ROOT/'artifacts'/(name+'-review');backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists() and digest(pkg/'backup-manifest.json')==manifest
    expected=('FAILED',1) if name.startswith("plantar-peer-") else ('DIAGNOSTICS_COMPLETE',0)
    proof=common.verify(pkg,['test-binaries.json','probe-binaries.json'],revision,*expected,progress_every=0)
    proof['verifiedGitFiles']=archive.source_archive(common,pkg,revision)
    assert proof['manifestSha256']==manifest and digest(pkg/'managed-runtime-before.json')==digest(pkg/'managed-runtime-after.json')
    status=read(pkg/'window-status.json')
    for key in ('NoLiveMonitoring','ComponentChecksPassed','FrozenSourceAndBinariesPreserved','ManagedRuntimePreserved'):
        assert status[key] is True
    for key in ('LiveBrainAccessed','OldSavesLoaded','PhysiologicalFiringQualified','StandingQualified'):
        assert status[key] is False
    checks.check_tests(pkg)
    details,files=inspect(pkg,status,proof)
    saved=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,preservation=proof,
        originalStatus=status['Status'],passedCases=status['PassedTests'],measurements=details,standingQualified=False,
        physiologicalCalibrationQualified=False,modelsExecutedDuringReview=False,testsExecutedDuringReview=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(saved,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for f in ['window-status.json',*files]:shutil.copyfile(pkg/f,out/f)
    shutil.copyfile(__file__,out/Path(__file__).name)
    backup.mkdir();entries=[]
    for path in sorted(out.iterdir()):
        shutil.copyfile(path,backup/path.name);assert digest(path)==digest(backup/path.name)
        entries.append(dict(Path=path.name,Bytes=path.stat().st_size,Sha256=digest(path),LogByteSnapshot=False))
    report=json.dumps(dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries),indent=2)+'\n'
    for folder in (out,backup):(folder/'backup-manifest.json').write_text(report,encoding='utf-8')
    assert digest(out/'backup-manifest.json')==digest(backup/'backup-manifest.json')
    print(json.dumps(dict(name=name,verified=len(read(pkg/"backup-manifest.json")["Files"]),files=len(entries),reviewManifest=digest(out/'backup-manifest.json'))))


REPORTED=[
    ('editor-support-20261214-ea0e01','a010932cafc1338f8178a14fba353cc46dc29ba9','EC8762017F86E924CB0DD8727452C8F2D55350F95E2F96BA7AD562FE11C6EFFE',editor),
    ('sole-start-20261214-4c1b0c','eb9f00bc1d78aa46315e0ecf8da3cfbc3944cf19','F04F9DCC6017B553CFD065C2959B14263BB9395B32B25C456EF154DA38591ECF',sole),
    ('vestibular-transfer-20261214-6392b1','8f4af687073a25f1eeabd804aa8d2e83ec412b27','EFB8ED746615168C47D6C0C0803F2A19C88FA96366D40DBA16787A6E7B2D4BF7',transfer),
    ('plantar-transfer-20261214-23069f','6d94620e59fb92e3a9051ccf3c796d64405e7eae','89119674EDF9E00A9CADA87B2F9155C20B5FB68EB78C331817184FB8262C6211',touch),
    ('shared-spinal-20261214-5201af','3cb4d62391f7811428b73d007b931f00bfb69a52','4B0A31AB6AE1290D80D5996F24DEE7292CAD1128C9D82A027B9C6894B810193C',shared),
    ('plantar-peer-20261214-56aa59','6684874ea3b03541117adc5a1df609ce82a0d75b','7CCF72E8A08FD06225F5A9F16D4057093516A0F9972548D02523C03D2C827ECE',shared),
]

if __name__=='__main__':
    assert __debug__ and sys.argv[1]=='--operator-reported-complete'
    for key in sys.argv[2:]:
        record,=[r for r in REPORTED if r[0].endswith('-'+key)]
        review(*record)

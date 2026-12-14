"""Inspect the two reported outcomes and preserve the originals, including the failed mechanics."""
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

def geometry(path):
    with path.open(encoding='utf8') as f:
        g=json.loads(json.loads(next(f))['geometryJson'])
    scene=json.loads(g['sceneMechanicsJson'])
    for kind in ('shapes','bodies'):
        ids=[q.pop('instance') for q in scene[kind]]
        assert len(ids)==len(set(ids))
    g['sceneMechanicsJson']=scene
    return g

def placement(pkg,status,proof):
    assert status['PassedTests']==266 and status['PassedAvatarBuildInputChecks']==8
    assert status['NativeUnityExecuted'] and status['UnityBuildSucceeded'] and 'analyse.log exited 1' in status['Error']
    player=pkg/'player'
    binaries=read(pkg/'player-files.json')
    paths={Path(row['Path']).resolve() for row in binaries}
    assert len(paths)==len(binaries) and paths=={p for p in player.rglob('*') if p.is_file()}
    assert player/'DNNE Unity World.exe' in paths and all(digest(Path(row['Path']))==row['Sha256'] for row in binaries)
    proof['verifiedPlayerFiles']=len(paths)
    a=read(pkg/'sole-start.json')
    assert a['rawAndMotionRepeat'] and a['earlyBilateralObserved'] and not a['mechanicalChecksPassed']
    assert not a['earlyBilateralInputSupported'] and not a['standingQualified']
    assert sorted(a['cases'])==sorted(status['NativePlayerSessions'])==['drop','floor','floor-half','floor-repeat','half-step']
    details={};total=0
    for name,q in a['cases'].items():
        count=101 if name in ('half-step','floor-half') else 51
        assert q['hostMatches'] and q['vectorAccounting'] and q['legacyMatches']
        assert len(read(pkg/(name+'-support.json')))==q['endpoints']==count
        total+=count
        if not name.startswith('floor'):
            assert q['passed'] and q['priorRawPointsReproduced']
            continue
        assert not q['placementVerified'] and not q['passed']
        before=geometry(pkg/'baseline/native'/('half-step' if name=='floor-half' else 'drop')/'acknowledged.jsonl')
        actual=geometry(pkg/'native'/name/'acknowledged.jsonl')
        changed=[]
        for a0,b0 in zip(before['links'],actual['links'],strict=True):
            assert a0['id']==b0['id']
            for field,x,y in [('solverIterations',24,6),('solverVelocityIterations',12,1)]:
                assert a0[field]==x and b0[field]==y
                b0[field]=x  # decoded in-memory copy only, isolate all remaining differences
            changed.append(a0['id'])
        assert len(set(changed))==15 and before==actual
        bounds=read(pkg/(name+'-placement.json'))
        assert not bounds['sameGeometry'] and bounds['originalAndNewBoundsMatch']
        details[name]=dict(linksChanged=changed,solverIterations=[24,6],solverVelocityIterations=[12,1],
            maximumTranslationErrorM=max(bounds['positionErrorMeters'].values()),unqualifiedLoad=q['support'])
    assert total==355
    return details,['sole-start.json','analyse.log']+[name+'-placement.json' for name in details]

def current(pkg,status,proof):
    assert status['PassedTests']==134 and status['CurrentAccountingPassed'] and status['SelectiveCrossingObserved']
    result=read(pkg/'current-analysis.json')
    assert result['accountingPassed'] and result['selectivePa']==[100,400] and result['selectiveCrossingObserved']
    assert not result['naturalFiringQualified'] and not result['standingQualified']
    plan=read(pkg/'schedule.json')
    details={};total=0
    for case in plan['Cases']:
        name=case['Name'];folder=pkg/'current'/name
        scale=case['Scale'];pa=case['Pa'];blocked=case['Block']
        start=read(folder/'initial.json');end=read(folder/'final.json')
        assert start['Case']==case and end['PacketsSent']==end['MotorCommands']==0
        assert start['Pulse']['NodeId']=='heminode-000' and start['Site']['CableNodeId']=='node2-000'
        assert start['Site']['ThresholdMv']==0
        ids=[n['Id'] for n in start['Nodes']]
        ix=ids.index('node2-000')
        assert all(n['Membrane']['SodiumMaximumNsPerSquareMicrometer']==0 for n in start['Nodes'])==blocked
        row=result['cases'][name]
        assert len(row['crossingsMs'])==end['Observer']['EventCount']==int(pa>0 and (not blocked or pa==1600))
        assert row['remotePeakMv']==row['peakMv']['node2-000']
        peak=-float('inf');events=[];count=0
        with (folder/'samples.jsonl').open(encoding='utf8') as stream:
            for count,q in enumerate(map(json.loads,stream),1):
                assert q['CompletedSteps']==count
                peak=max(peak,q['VoltageMv'][ix])
                if q['Event'] is not None:
                    events.append(q['Event']['Crossing']['TimeMs']-plan['EpochMs'])
        assert count==5120*scale and events==row['crossingsMs']
        assert max(peak,start['Initial']['Values'][start['Initial']['StateLabels'].index('axon/node2-000/potentialMv')]-start['Initial']['PerilymphMv'])==row['remotePeakMv']
        total+=count
        details[name]=dict(peakMv=row['remotePeakMv'],crossingsMs=events,chargeFc=row['chargeFc'])
    assert len(details)==16 and total==result['steps']==122880
    return details,['schedule.json','current-analysis.json','analyse.log']

def review(name,revision,manifest,inspect):
    pkg=Path('D:/DNNE-build-work')/name
    out=ROOT/'artifacts'/(name+'-review');backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists() and digest(pkg/'backup-manifest.json')==manifest
    expected=('FAILED',1) if inspect is placement else ('DIAGNOSTICS_COMPLETE',0)
    proof=common.verify(pkg,['test-binaries.json','probe-binaries.json'],revision,*expected,progress_every=2500)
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
    print(json.dumps(dict(proof=proof,files=len(entries),reviewManifest=digest(out/'backup-manifest.json'))))

if __name__=='__main__':
    assert __debug__ and sys.argv[1]=='--operator-reported-complete'
    if sys.argv[2]=='current':
        review('afferent-current-20261214-59dd02','76d28de807f8cfff1c74adb7d2c79fe91fa41cb6','6C9385718BB4F4DB936C3D61AA192359040E951D122BD110BEA006F6C2824D76',current)
    elif sys.argv[2]=='placement':
        review('sole-start-20261214-b42aa5','d791e20ce4181c0aa1c7fd79e5a4463e9ad56581','C84D8AC5871C203681F572AC94F6947CA704536863E765DBD097F5E958F2AA46',placement)
    else:raise ValueError('Unknown reported result')

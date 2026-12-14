"""Analytic held-stress candidate versus adaptive integration driven by direct stress history."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import plantar_observation_study as paired
import vestibular_convergence_study as v

h=v.h
read,write,digest=h.read,h.write,h.digest
BASE='968062499b9f65e4da2d7b2b0da67f4952326929'
FILES=['src/NRE.SimAvatar/AvatarMerkelFibre.cs','tests/NeuralResonanceEngine.DNNE.Tests/MerkelFibreTests.cs',
       'tools/NativeMotorBridgeProbe/Program.cs','tools/NativeMotorBridgeProbe/MerkelFibreStudy.cs']
COUNTS=dict(paired.COUNTS,MerkelFibreTests=18)
FIELDS=('Eight','Five','Three','One')
LIMITS=dict(historyPa=1e-8,currentPicoamps=2e-9,voltageMv=1e-6,eventMs=1e-6,refractoryMs=1e-6)
METHODS=[dict(method='DOP853',rtol=2e-11,atol=1e-12,max_step=.125),
         dict(method='RK45',rtol=2e-12,atol=2e-13,max_step=.0625)]
REVIEW='A617487FFF5DFDF37F0D31571EF24DE724A93A16CA250FA7790D131D334AB74A'

def stimuli():
    def case(name,side,region,segments):
        return dict(Name=name,Side=side,Region=region,Segments=[
            dict(UntilMs=end,Stress=dict(zip(FIELDS,stress if isinstance(stress,tuple) else [stress]*4,strict=True)))
            for end,stress in segments])
    # Computational inputs in pascals at the end organ. No body force conversion.
    return [case('quiet',0,0,[(100,0)]),
            case('subthreshold',1,0,[(100,.1),(180,0)]),
            case('hold',0,1,[(20,0),(1620,25),(1820,0)]),
            case('release',0,2,[(60,40),(160,5),(181,0),(200,8),(300,0)]),
            case('refractory',1,1,[(12,500),(14,0),(21,350),(28,0)]),
            case('separate',1,2,[(20,(0,0,0,120)),(40,(0,0,60,0)),(65,(0,80,0,0)),(82,(50,0,0,0)),(150,0)]),
            case('staggered',0,3,[(5,0),(18,(1,20,3,0)),(49,(24,0,10,10)),(51,8),(93,4),(112,23),(220,0)])]

def inventory():
    prior=h.COUNTS
    try:
        h.COUNTS=COUNTS
        return h.inventory()
    finally:h.COUNTS=prior

def environment():
    return v.module('touch_dependencies',ROOT/'tools/golgi-reference-resume.py').environment()

def prepare():
    assert not h.git('status','--porcelain'),'Commit source first.'
    revision=h.git('rev-parse','HEAD')
    assert revision==h.git('rev-parse','origin/main')
    changed=h.git('diff','--name-only',BASE,revision,'--',*v.SCOPES).splitlines()
    assert sorted(changed)==sorted(FILES),changed
    tests=inventory()
    review=ROOT/'artifacts/plantar-input-20261214-19ac8f-review'
    assert digest(review/'backup-manifest.json')==REVIEW
    runtime=environment()
    name='merkel-fibre-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=Path('D:/DNNE-build-work')/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    paired.archive_source(pkg,revision)
    paired.head.protected_copy(review,pkg/'review',['review.json','plantar-analysis.json'])
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    (pkg/'model-change.patch').write_bytes(subprocess.check_output(['git','diff',BASE,revision,'--',*v.SCOPES],cwd=ROOT))
    write(pkg/'stimuli.json',stimuli())
    write(pkg/'numerical-runtime.json',runtime)
    python=Path(sys.executable);dotnet=Path(shutil.which('dotnet'))
    write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,MerkelFibreStudy=True,ExpectedStressHistories=7,Methods=METHODS,Limits=LIMITS,
        Source='https://doi.org/10.1371/journal.pcbi.1006264',ReferenceLimitFraction=.125,
        ExpectedTestCases=252,ExpectedTestMethods=tests,NewControls=18,ExistingControls=234,
        TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),
        PythonExecutable=str(python),PythonExecutableSha256=digest(python),PythonRuntime=h.python_runtime(),
        DotnetExecutable=str(dotnet),DotnetExecutableSha256=digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg);print(pkg,flush=True)

def preflight(pkg):
    cfg=read(pkg/'configuration.json')
    assert cfg['NoLiveMonitoring'] and cfg['MerkelFibreStudy'] and cfg['BaseRevision']==BASE
    assert sorted(cfg['ChangedFiles'])==sorted(FILES) and cfg['ExpectedTestMethods']==inventory()
    assert cfg['ExpectedTestCases']==sum(COUNTS.values())==252
    assert cfg['Methods']==METHODS and cfg['Limits']==LIMITS and cfg['ReferenceLimitFraction']==.125
    assert read(pkg/'stimuli.json')==stimuli() and cfg['ExpectedStressHistories']==len(stimuli())==7
    assert digest(pkg/'review/backup-manifest.json')==REVIEW and read(pkg/'review/review.json')['pairedInputVerified']
    for e in cfg['PackageFiles']:assert digest(pkg/e['Path'])==e['Sha256'],e['Path']
    for key in ('Python','Dotnet'):assert digest(cfg[key+'Executable'])==cfg[key+'ExecutableSha256']
    assert cfg['PythonRuntime']==h.python_runtime() and read(pkg/'numerical-runtime.json')==environment()
    print('Reviewed plantar result, source archive, declared inputs and numerical dependencies preserved. No model or test executed by preflight.',flush=True)

def check_tests(pkg):
    paired.check_tests(pkg)
    print('Verified 252 declared control and regression cases, including 18 touch fibre controls.',flush=True)

def reference(trial,method):
    """Sum every stress change afresh. Integrate four voltages together until the first upward crossing."""
    import numpy as np
    from scipy.integrate import solve_ivp
    sizes=np.array([8,5,3,1])
    tau=np.array([8.,200.,1744.6])
    last=np.zeros(4)
    voltage=np.zeros(4)
    free=0.
    history=[]
    rows=[]
    events=[]
    nfev=0
    start=0.
    for segment in trial['Segments']:
        stop=float(segment['UntilMs'])
        pressure=np.array([segment['Stress'][key] for key in FIELDS],dtype=float)
        history.append((start,pressure-last))
        last=pressure
        times=np.array([t for t,_ in history])
        changes=np.array([d for _,d in history])
        def drive(t):
            transient=np.exp((times[None,:]-t)/tau[:,None])@changes
            current=np.maximum(0.,.74*transient[0]+.24*(.87*transient[1]+.13*pressure)+.07*transient[2])
            return transient,current
        def rhs(t,y):
            return (sizes*drive(t)[1] - y/5.)/30.
        def crossing(i):
            def threshold(t,y):return y[i]-30.
            threshold.direction=1
            threshold.terminal=True
            return threshold
        def retain(t,y):
            transient,current=drive(t)
            values=np.column_stack((pressure,transient.T,current,y))
            assert np.isfinite(values).all()
            rows.append([t,values.tolist(),max(0.,free-t)])
        cursor=start
        sample=start+.25
        while cursor<stop:
            if cursor<free:
                cursor=min(free,stop)
                while sample<=cursor:
                    retain(sample,voltage);sample+=.25
                continue
            sol=solve_ivp(rhs,(cursor,stop),voltage,events=[crossing(i) for i in range(4)],dense_output=True,**method)
            assert sol.success and sol.t[-1]>cursor
            nfev+=sol.nfev
            cursor=float(sol.t[-1])
            while sample<cursor:
                retain(sample,sol.sol(sample));sample+=.25
            if sol.status==1:
                i=next(i for i,event in enumerate(sol.t_events) if len(event))
                events.append([cursor,int(sizes[i])])
                voltage=np.zeros(4)
                free=cursor+1
            else:
                assert cursor==stop
                voltage=sol.y[:,-1].copy()
            if sample==cursor:
                retain(sample,voltage);sample+=.25
        assert len(rows)==int(4*stop)
        start=stop
    return dict(samples=rows,events=events,evaluations=nfev)

def native(pkg,trial,rate):
    name=trial['Name']
    records=paired.read_rows(pkg/'fibre'/(name+'-'+str(rate)+'.jsonl'))
    assert len(records)==trial['Segments'][-1]['UntilMs']*rate
    rows=[];events=[];ids=[];cells=set()
    for i,r in enumerate(records):
        t=(i+1)/rate
        assert r['StartingStep']==i and r['StartMs']==1000+i/rate and r['EndMs']==1000+t
        stress=next(seg['Stress'] for seg in trial['Segments'] if t<=seg['UntilMs'])
        assert r['Input']==stress and len(r['Heminodes'])==4
        columns=['StressPa','FastPa','SlowPa','UltraSlowPa','CurrentPicoampsPerComplex','VoltageMv']
        values=[[node[key] for key in columns] for node in r['Heminodes']]
        assert [r[0] for r in values]==[stress[k] for k in FIELDS]
        assert all(0<=r[-1]<30 and r[-2]>=0 for r in values)
        rows.append([t,values,r['RefractoryRemainingMs']])
        spike=r['Spike']
        if spike:
            assert spike['Ordinal']==len(events)+1 and spike['CompletedStep']==i+1
            assert r['StartMs']<spike['TimeMs']<=r['EndMs']
            assert all(q[-1]==0 for q in values)
            assert not events or spike['TimeMs']-1000-events[-1][0]>=1
            cells.add(uuid.UUID(spike['CellId']));ids.append(str(uuid.UUID(spike['EventId'])))
            events.append([spike['TimeMs']-1000,spike['InitiatingClusterSize']])
    assert len(cells)<=1 and len(set(ids))==len(ids)
    return dict(samples=rows,events=events,ids=ids)

def compare(candidate,truth,stride,fraction):
    import numpy as np
    a=candidate['samples'];b=truth['samples'][stride-1::stride]
    assert len(a)==len(b) and [r[0] for r in a]==[r[0] for r in b]
    errors=np.abs(np.array([r[1] for r in a])-np.array([r[1] for r in b]))
    assert errors.shape==(len(a),4,6) and np.isfinite(errors).all()
    equal_order=[e[1] for e in candidate['events']]==[e[1] for e in truth['events']]
    maxima=dict(historyPa=float(errors[:,:,:4].max()),currentPicoamps=float(errors[:,:,4].max()),
        voltageMv=float(errors[:,:,5].max()),refractoryMs=max(abs(x[2]-y[2]) for x,y in zip(a,b,strict=True)),
        eventMs=max((abs(x[0]-y[0]) for x,y in zip(candidate['events'],truth['events'])),default=0.) if equal_order else None)
    return dict(rows=len(a),sameEventCountAndSites=equal_order,maximumAbsoluteErrors=maxima,
        passed=equal_order and all(maxima[k]<=bound*fraction for k,bound in LIMITS.items()))

def analyse(pkg):
    preflight(pkg)
    cases=[]
    folder=pkg/'references';folder.mkdir()
    for trial in read(pkg/'stimuli.json'):
        name=trial['Name']
        refs=[]
        for method in METHODS:
            print(name,method['method'],'integrating all four trigger sites',flush=True)
            r=reference(trial,method)
            write(folder/(name+'-'+method['method']+'.json'),r)
            refs.append(r)
        coarse=native(pkg,trial,1);fine=native(pkg,trial,4)
        comparisons={'reference':compare(refs[0],refs[1],1,.125),'step1':compare(coarse,refs[1],4,1.),
                     'stepQuarter':compare(fine,refs[1],1,1.),'partition':compare(coarse,fine,4,1.)}
        identities=coarse['ids']==fine['ids']
        active=(len(fine['events'])>0)==(name not in ('quiet','subthreshold'))
        if name=='separate':active=active and {e[1] for e in fine['events']}=={1,3,5,8}
        passed=identities and active and all(v['passed'] for v in comparisons.values())
        result=dict(name=name,comparisons=comparisons,eventCount=len(fine['events']),sameIdentities=identities,
                    expectedResponseObserved=active,passed=passed)
        write(folder/(name+'-result.json'),result)
        cases.append(result)
        print(name,'events',len(fine['events']),'criteria passed',passed,flush=True)
    passed=all(c['passed'] for c in cases)
    write(pkg/'merkel-analysis.json',dict(cases=cases,criteriaPassed=passed,stimulus='prescribed internal stress Pa',
        humanPhysiologyQualified=False,forceToStressQualified=False,dnneDeliveryQualified=False,standingQualified=False))
    if not passed:raise RuntimeError('Preserve the original histories and limits. Inspect individual numerical and response criteria.')

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:dict(preflight=preflight,runtime=v.epoch.runtime,analyse=analyse,**{'check-tests':check_tests})[a.stage](a.package.resolve())

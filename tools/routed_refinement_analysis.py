"""Reconcile original native capture, spatial rates and sampled temporal changes."""
import importlib.util
import json
import math
from pathlib import Path
import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
load=module('refined_native_loads',ROOT/'tools/routed_refinement_loads.py')
spatial=module('refined_spatial_reference',ROOT/'tools/routed_spatial_reference.py')
read,write,real,vec,f32=load.read,load.write,load.real,load.vec,load.f32
matrix=module('refinement_analysis_protocol',ROOT/'tools/routed_refinement_protocol.py').matrix

def slope(a,b,dt):
    if not math.isfinite(dt) or dt<=0 or len(a)!=len(b) or not a:raise ValueError('Require matching finite coordinates and positive elapsed time.')
    result=[(y-x)/dt for x,y in zip(a,b,strict=True)]
    if not all(math.isfinite(x) for x in result):raise ValueError('Nonfinite coordinate slope.')
    return result
def norm(a):return math.sqrt(sum(x*x for x in a))
def distance(a,b):return norm([x-y for x,y in zip(a,b,strict=True)])
def rms(values):
    values=list(values);assert values and all(math.isfinite(x) for x in values)
    return math.sqrt(sum(x*x for x in values)/len(values))
def without_tension(path):return {k:v for k,v in path.items() if k!='tensionBits'}
def observation_content(text):
    result=json.loads(text)
    body=json.loads(result['bodyJson']);assert isinstance(body.pop('timestampMs'),int)
    result['bodyJson']=body
    contacts=[json.loads(value) for value in result['contactsJson']]
    for contact in contacts:assert isinstance(contact.pop('timestampMs'),int)
    result['contactsJson']=contacts
    return result

def replay(package,level,pose,subdivisions=1,capture="capture"):
    for name in load.CASES:
        original=package/capture/'native'/pose/name;current=package/'native'/level/name
        a=read(original/'routed-native-result.json');b=read(current/'routed-native-result.json')
        assert a['posture']==b['posture'] and a['fixtures']==b['fixtures'] and a['mechanicsJson']==b['mechanicsJson']
        for i in range(8*subdivisions+1):
            old=read(original/f'endpoint-{i:02}.json');new=read(current/f'endpoint-{i:02}.json')
            assert old['step']==new['step'] and load.clean_state(json.loads(old['stateJson']))==load.clean_state(json.loads(new['stateJson']))
            # Body/contact timestampMs is explicitly wall-clock metadata in
            # SensoryFrames.cs. Retain it, but compare all physical fields and
            # physical step identities exactly across separate executions.
            assert observation_content(old['observationsJson'])==observation_content(new['observationsJson'])
        for i in range(7*subdivisions):
            a=read(original/f'step-{i:02}.json');b=read(current/f'step-{i:02}.json')
            for key in ('paths','rejectedPaths','lateRejectedWithoutMutation','replayRejectedWithoutMutation'):assert a.get(key)==b.get(key),(level,name,i,key)
            if subdivisions>1:
                for key in ('afterPaths','postStepObservationUnchanged','pulseInterval','declaredStartSecondsBits','declaredEndSecondsBits'):assert a[key]==b[key],(level,name,i,key)
            old=json.loads(a['loadJson']);new=json.loads(b['loadJson'])
            for key in ('points','torques','requestedPowerBits','nativeBoundaryPowerBits'):assert old[key]==new[key]
    return True

def temporal_rows(samples,dt,subdivisions,**where):
    rows=[]
    for j in range(1,len(samples)-1):
        a,b,c=samples[j-1],samples[j],samples[j+1]
        assert c['step']-b['step']==b['step']-a['step']==1
        before,here,after=a['path'],b['path'],c['path']
        points=[next(p for p in row['points'] if p['id']=='insertion') for row in (before,here,after)]
        measured=vec(points[1]['velocityBits']);difference=slope(vec(points[0]['positionBits']),vec(points[2]['positionBits']),2*dt)
        q=slope([real(before['qBits'])],[real(after['qBits'])],2*dt)[0]
        length=slope([real(before['lengthBits'])],[real(after['lengthBits'])],2*dt)[0]
        rows.append(dict(**where,step=b['step'],elapsedSeconds=b['step']*dt,atForceSwitch=j%subdivisions==0,
            insertionCentralVelocity=difference,reportedInsertionVelocity=measured,insertionCentralErrorMetersPerSecond=distance(difference,measured),
            centralCoordinateRate=q,reportedCoordinateRate=real(here['nativeJointSpeedBits']),relativeAngularRate=real(here['relativeSpeedBits']),
            coordinateCentralErrorRadiansPerSecond=abs(q-real(here['nativeJointSpeedBits'])),
            centralLengthRate=length,reportedLengthRate=real(here['velocityBits']),lengthCentralErrorMetersPerSecond=abs(length-real(here['velocityBits']))))
    return rows

def compare(package):
    cfg=read(package/'configuration.json');assert cfg['Limits']==load.LIMITS
    plan=matrix(cfg['FinerRefinement']);assert all(cfg[k]==v for k,v in plan.items())
    levels=['n'+str(n) for n in cfg['Subdivisions']]
    assert read(package/'refinement-controls.json')==dict(testsRun=6,passed=True,modelsExecuted=False)
    assert read(package/'spatial-controls.json')['testsRun']==12 and read(package/'spatial-controls.json')['passed']
    accounting=[load.analyse_loads(package,level) for level in cfg['Levels']]
    replay_legacy=replay_bent=prior_finest=None
    if cfg['FinerRefinement']:
        prior_finest=replay(package,'n4','n4',4,'refinement-capture');replay_pass=prior_finest
    else:
        replay_legacy=replay(package,'legacy','original');replay_bent=replay(package,'n1','bent-knees');replay_pass=replay_legacy and replay_bent
    references=[];checks=[];powers=[];temporal=[];matched=[];endpoints={}
    for subdivisions in cfg['Subdivisions']:
        level='n'+str(subdivisions);dt=f32(.005)/subdivisions;endpoints[level]={}
        for name in load.CASES:
            folder=package/'native'/level/name;report=read(folder/'routed-native-result.json');fixtures={f['muscleId']:f for f in report['fixtures']}
            baseline=read(package/'native'/levels[0]/name/'routed-native-result.json')
            for key in ('posture','fixtures','mechanicsJson'):
                assert report[key]==baseline[key],(level,name,key,'Only the declared timestep may change.')
            samples={k:[] for k in fixtures};pointwise={}
            for i in range(7*subdivisions):
                record=read(folder/f'step-{i:02}.json');expected_power=mp.mpf(0)
                for phase,state_key,path_key,physical_step in [('before','beforeState','paths',i+subdivisions),('after','afterState','afterPaths',i+subdivisions+1)]:
                    bodies={b['id']:b for b in json.loads(record[state_key])['bodies']}
                    for path in record[path_key]:
                        muscle=path['muscleId'];key=dict(level=level,case=name,step=physical_step,phase=phase,muscle=muscle)
                        args,diag=spatial.sample(path,bodies,fixtures[muscle])
                        with mp.workdps(110):
                            lo,hi=spatial.evaluate(args,80),spatial.evaluate(args,110)
                            agreement=max(abs(mp.mpf(lo[k])-mp.mpf(hi[k])) for k in ('length','rate'))
                            le=abs(mp.mpf(real(path['lengthBits']))-mp.mpf(hi['length']));ve=abs(mp.mpf(real(path['velocityBits']))-mp.mpf(hi['rate']))
                            passed=agreement<=mp.mpf('1e-60') and le<=load.LIMITS['lengthMeters'] and ve<=load.LIMITS['velocityMetersPerSecond'] and max(diag['reconstructedPointVelocityErrors'].values())<=load.LIMITS['velocityMetersPerSecond']
                            if phase=='before':expected_power-=mp.mpf(real(path['tensionBits']))*mp.mpf(hi['rate'])
                        references.append(dict(**key,inputs=args,reference80=lo,reference110=hi))
                        row=dict(**key,passed=bool(passed),lengthErrorMeters=float(le),rateErrorMetersPerSecond=float(ve),referenceAgreement=str(agreement),
                            originalIdealHingeError=real(path['velocityBits'])-diag['idealHingeRate'],diagnostics=diag)
                        checks.append(row)
                        identity=(physical_step,muscle)
                        if identity in pointwise:assert without_tension(path)==without_tension(pointwise[identity]['path'])
                        else:
                            pointwise[identity]=dict(step=physical_step,path=path);samples[muscle].append(pointwise[identity])
                            if physical_step%subdivisions==0:matched.append(row)
                with mp.workdps(110):
                    error=abs(mp.mpf(real(json.loads(record['loadJson'])['nativeBoundaryPowerBits']))-expected_power)
                powers.append(dict(level=level,case=name,index=i,errorWatts=float(error),expectedPowerWatts=str(expected_power),passed=bool(error<=load.LIMITS['powerWatts'])))
            for muscle,values in samples.items():
                assert len(values)==7*subdivisions+1
                temporal.extend(temporal_rows(values,dt,subdivisions,level=level,case=name,muscle=muscle))
            endpoints[level][name]=[json.loads(read(folder/f'endpoint-{i*subdivisions:02}.json')['stateJson']) for i in range(9)]
            print('NATIVE SPATIAL/TEMPORAL '+level+' '+name,flush=True)
    assert len(checks)==len(references)==cfg['ExpectedSpatialPaths'] and len(powers)==cfg['ExpectedPowerRecords'] and len(matched)==336 and len(temporal)==cfg['ExpectedTemporalRows']
    resolution=[]
    for level in levels:
        rows=[r for r in matched if r['level']==level]
        resolution.append(dict(level=level,matchedPathRecords=len(rows),
            maximumIdealHingeRateError=max(abs(r['originalIdealHingeError']) for r in rows),
            rmsIdealHingeRateError=rms(r['originalIdealHingeError'] for r in rows),
            maximumInsertionClosureSpeed=max(norm(r['diagnostics']['insertionVelocityClosureError']) for r in rows),
            maximumTransverseAngularSpeed=max(r['diagnostics']['transverseAngularSpeed'] for r in rows)))
    differences=[]
    for coarse,fine in zip(levels[:-1],levels[1:],strict=True):
        rows=[]
        for name in load.CASES:
            for time,(a,b) in enumerate(zip(endpoints[coarse][name],endpoints[fine][name],strict=True)):
                for left,right in zip(a['bodies'],b['bodies'],strict=True):
                    assert left['id']==right['id']
                    rows.append(dict(case=name,coarseInterval=time,body=left['id'],
                        positionDifferenceMeters=distance(vec(left['position']),vec(right['position'])),
                        velocityDifferenceMetersPerSecond=distance(vec(left['velocity']),vec(right['velocity'])),
                        maximumJointDifferenceRadians=max([0]+[abs(x-y) for x,y in zip(vec(left['jointPosition']),vec(right['jointPosition']),strict=True)])))
        differences.append(dict(coarse=coarse,fine=fine,samples=rows,
            maximumPositionDifference=max(r['positionDifferenceMeters'] for r in rows),maximumJointDifference=max(r['maximumJointDifferenceRadians'] for r in rows)))
    force_pass=all(r['forceAccountingPassed'] for r in accounting);spatial_pass=all(r['passed'] for r in checks+powers)
    finest=next(r for r in accounting if r['level']==levels[-1])
    result=dict(completed=True,acquisitionAndAccountingPassed=force_pass and spatial_pass and replay_pass,
        forceAccountingPassed=force_pass,spatialCriteriaPassed=spatial_pass,originalLegacyReplayExact=replay_legacy,originalBentReplayExact=replay_bent,
        oneFactorInitialPoseGeometryAndMechanicsPreserved=True,priorFinestReplayExact=prior_finest,
        nativeCases=cfg['ExpectedNativeCases'],physicalSteps=cfg['ExpectedPhysicalSteps'],pointForces=cfg['ExpectedPointForces'],
        constraintMoments=cfg['ExpectedConstraintMoments'],spatialPathRecords=cfg['ExpectedSpatialPaths'],powerRecords=cfg['ExpectedPowerRecords'],
        loadAnalyses=accounting,matchedResolution=resolution,temporalSamples=temporal,trajectoryDifferences=differences,
        finestIdealHingeBoundsPassed=finest['idealHingeCriteriaPassed'],
        matchedIdealResidualDecreases=resolution[1]['rmsIdealHingeRateError']<resolution[0]['rmsIdealHingeRateError'] and resolution[2]['rmsIdealHingeRateError']<resolution[1]['rmsIdealHingeRateError'],
        positionRefinementDifferenceDecreases=differences[1]['maximumPositionDifference']<differences[0]['maximumPositionDifference'],
        originalMovingKneeFailureStatus='FAILED',originalBoundsChanged=False,nativeKinematicConsistencyQualified=False,
        independentCoupledAccuracyQualified=False,anatomicalCalibrationQualified=False,neuronalAuthorityQualified=False,standingQualified=False)
    write(package/'refinement-reference-values.json',references);write(package/'refinement-spatial-checks.json',checks)
    write(package/'refinement-power-checks.json',powers);write(package/'analysis.json',result)
    print('Native accounting: '+str(result['acquisitionAndAccountingPassed'])+'; finest original ideal-hinge bounds: '+str(result['finestIdealHingeBoundsPassed'])+'. Kinematic consistency and standing remain separate.',flush=True)
    if not result['acquisitionAndAccountingPassed']:raise RuntimeError('Native acquisition/accounting failed; retain all original traces and bounds.')

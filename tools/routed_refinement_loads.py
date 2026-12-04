"""Native load accounting at declared subdivisions; original ideal bounds remain visible.

The force/moment/receipt expressions are retained from native_routed_study.py.
Only timing/indexing and report schema are generalized. Spatial and finite-time
diagnostics follow separately; a spatial pass never overwrites the old failure.
"""
import importlib.util
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('refinement_original_load_arithmetic',ROOT/'tools/native_routed_study.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
read,write,real,vec,f32,add,sub,dot,cross,clean_state=(getattr(old,n) for n in ('read','write','real','vec','f32','add','sub','dot','cross','clean_state'))
CASES=old.CASES;LIMITS=old.LIMITS

def analyse_loads(package,level):
    cfg=read(package/'configuration.json');assert cfg['Limits']==LIMITS
    assert level in cfg['Levels'] and level in ('legacy','n1','n2','n4','n8','n16')
    refined=level!='legacy';subdivisions=int(level[1:]) if refined else 1
    pose='bent-knees' if refined else 'original'
    native=package/'native'/level
    analysis_name=f'load-analysis-{level}.json';checks_name=f'load-checks-{level}.json'
    checks=[];states={};summaries=[];point_count=torque_count=0
    def check(label,error,allowance,**where):
        assert math.isfinite(error) and allowance>0
        checks.append(dict(label=label,error=error,allowance=allowance,passed=error<=allowance,**where))
    for name in CASES:
        folder=native/name;report=read(folder/'routed-native-result.json')
        assert report['posture']['mode']==pose
        assert report['version']==('native-routed-muscle-refinement-v2' if refined else 'native-routed-muscle-qualification-v1') and report['condition']==name and report['unity']==cfg['UnityVersion']
        assert report['completed'] and not report.get('error') and report['isolated'] and report['paused'] and not report['connected']
        assert not any(report[k] for k in ['neuronalSourceExecuted','anatomicalCalibrationQualified','avatarStandingQualified'])
        assert report['steps']==8*subdivisions and report['endpoints']==8*subdivisions+1
        assert report['subdivisions']==subdivisions and report['passiveSteps']==subdivisions and report['loadedSteps']==7*subdivisions
        assert report['recordedPostStepKinematics']==refined and real(report['stepSecondsBits'])==f32(.005)/subdivisions
        assert real(report['originalIntervalSecondsBits'])==f32(.005) and real(report['totalElapsedSecondsBits'])==8*f32(.005)
        assert report['lateRejections']==(7*subdivisions if name=='invalid-last' else 0) and report['replayRejections']==(7*subdivisions if name=='both-replay' else 0)
        mechanics=json.loads(report['mechanicsJson']);assert mechanics['mode']=='no-joint-friction' and not mechanics['liveConfigurationChanged']
        fixtures={f['muscleId']:f for f in report['fixtures']};assert set(fixtures)=={'left-analytic-knee','right-analytic-knee'}
        ends=[read(folder/f'endpoint-{i:02}.json') for i in range(8*subdivisions+1)];states[name]=[]
        for i,e in enumerate(ends):
            assert e['step']==i;s=json.loads(e['stateJson']);assert s['step']==i and len(s['bodies'])==15
            assert len({b['id'] for b in s['bodies']})==len({b['instance'] for b in s['bodies']})==15
            for b in s['bodies']:
                for k,v in b.items():
                    if k not in ('id','instance'):vec(v)
            o=json.loads(e['observationsJson']);assert o['physicsStep']==i and len(o['contactsJson'])==15 and len(o['skullJson'])==3
            skull=[json.loads(x) for x in o['skullJson']]
            assert {x['sensorId'] for x in skull}=={'centre','left','right'} and all(x['physicsStep']==i and x['headBodyId']=='head' for x in skull)
            states[name].append(s)
        for i in range(7*subdivisions):
            row=read(folder/f'step-{i:02}.json');prepared=read(folder/f'prepared-{i:02}.json')
            assert row['index']==i and row['beforeStep']==i+subdivisions and row['afterStep']==i+subdivisions+1
            assert row['beforeState']==ends[i+subdivisions]['stateJson'] and row['afterState']==ends[i+subdivisions+1]['stateJson']
            assert row['pulseInterval']==i//subdivisions
            assert real(row['declaredStartSecondsBits'])==(i+subdivisions)*f32(.005)/subdivisions
            assert real(row['declaredEndSecondsBits'])==(i+subdivisions+1)*f32(.005)/subdivisions
            if refined:assert row['postStepObservationUnchanged'] and len(row['afterPaths'])==2
            for key in ('index','beforeStep','beforeState','loadJson','paths','rejectedPaths','lateRejectedWithoutMutation'):assert row.get(key)==prepared.get(key),key
            assert row['lateRejectedWithoutMutation']==(name=='invalid-last') and row['replayRejectedWithoutMutation']==(name=='both-replay')
            if name=='invalid-last':
                assert len(row['rejectedPaths'])==2 and {x['muscleId'] for x in row['rejectedPaths']}==set(fixtures)
                assert all(real(x['tensionBits'])==40 for x in row['rejectedPaths'])
            load=json.loads(row['loadJson']);assert load['stateBefore']==row['beforeState'] and load['physicsStep']==i+subdivisions
            points,torques=load['points'],load['torques'];assert len(points)==10 and len(torques)==4
            assert {p['muscleId'] for p in points}==set(fixtures) and len(row['paths'])==2
            point_count+=len(points);torque_count+=len(torques)
            bodies={b['id']:b for b in states[name][i+subdivisions]['bodies']};power=0
            for p in points:
                assert p['bodyId'] in bodies and p['pathFingerprint']==fixtures[p['muscleId']]['pathFingerprint']
                assert len(p['appliedForceBits'])==len(p['appliedPositionBits'])==3
                assert vec(p['appliedForceBits'])==list(map(f32,vec(p['requestedForceBits'])))
                assert vec(p['appliedPositionBits'])==list(map(f32,vec(p['requestedPositionBits'])))
                b=bodies[p['bodyId']];v=add(vec(b['velocity']),cross(vec(b['angular']),sub(vec(p['appliedPositionBits']),vec(b['center']))))
                check('material velocity',max(map(abs,sub(v,vec(p['materialVelocityBits'])))),LIMITS['velocityMetersPerSecond'],case=name,step=i)
                power+=dot(vec(p['appliedForceBits']),vec(p['materialVelocityBits']))
            for t in torques:
                assert t['bodyId'] in bodies and t['pathFingerprint']==fixtures[t['muscleId']]['pathFingerprint']
                assert vec(t['appliedTorqueBits'])==list(map(f32,vec(t['requestedTorqueBits'])))
                assert t['angularVelocityBits']==bodies[t['bodyId']]['angular']
                power+=dot(vec(t['appliedTorqueBits']),vec(t['angularVelocityBits']))
            check('recorded native power',abs(power-real(load['nativeBoundaryPowerBits'])),1e-10,case=name,step=i)
            expected_power=0
            for p in row['paths']:
                f=fixtures[p['muscleId']];side=f['parent'].split('_')[0];scale=real(f['scaleBits']);q=real(p['qBits']);qd=real(p['relativeSpeedBits']);offset=real(f['offsetBits'])
                tension=40 if (i//subdivisions)%2==0 and name in (side,'both','both-replay') else 0
                assert real(p['tensionBits'])==tension and p['pathFingerprint']==f['pathFingerprint'] and len(p['points'])==5
                assert real(f['offsetBits'])==1.9 and abs(scale-.021)<1e-12
                expected_length=scale*(2*math.sqrt(5)+2*(q+offset-2*math.acos(2/3))+math.sqrt(1.25))
                check('analytic length',abs(real(p['lengthBits'])-expected_length),LIMITS['lengthMeters'],case=name,step=i,muscle=p['muscleId'])
                check('analytic length rate',abs(real(p['velocityBits'])-2*scale*qd),LIMITS['velocityMetersPerSecond'],case=name,step=i,muscle=p['muscleId'])
                ps=[x for x in points if x['muscleId']==p['muscleId']];ts=[x for x in torques if x['muscleId']==p['muscleId']]
                assert len(ps)==5 and len(ts)==2 and {t['bodyId'] for t in ts}=={f['parent'],f['child']}
                assert len({x['attachmentId'] for x in ps})==5 and {x['bodyId'] for x in ps}=={f['parent'],f['child']}
                net=[0.,0.,0.];moment=[0.,0.,0.];child_moment=[0.,0.,0.]
                for x in ps:
                    force=vec(x['appliedForceBits']);m=cross(sub(vec(x['appliedPositionBits']),vec(p['pivotBits'])),force)
                    net=add(net,force);moment=add(moment,m)
                    if x['bodyId']==f['child']:child_moment=add(child_moment,m)
                for t in ts:
                    moment=add(moment,vec(t['appliedTorqueBits']))
                    if t['bodyId']==f['child']:child_moment=add(child_moment,vec(t['appliedTorqueBits']))
                check('closed force',max(map(abs,net)),LIMITS['forceAbsoluteNewtons'],case=name,step=i)
                check('closed moment',max(map(abs,moment)),LIMITS['torqueAbsoluteNewtonMeters'],case=name,step=i)
                check('paired constraint moments',max(map(abs,add(vec(ts[0]['appliedTorqueBits']),vec(ts[1]['appliedTorqueBits'])))),1e-12,case=name,step=i)
                check('analytic knee load',abs(dot(child_moment,vec(p['axisBits']))+2*scale*tension),LIMITS['generalizedLoadNewtonMeters'],case=name,step=i)
                expected_power-=2*scale*tension*qd
            check('analytic power',abs(power-expected_power),LIMITS['powerWatts'],case=name,step=i)
            check('requested versus native power',abs(power-real(load['requestedPowerBits'])),LIMITS['powerWatts'],case=name,step=i)
            trace=json.loads(row['forceTraceJson']);obs=trace['observations']
            assert trace['observationOnly'] and trace['startStep']==i+subdivisions and trace['physicsStepSecondsBits']==report['stepSecondsBits']
            assert [o['phase'] for o in obs]==['before-applications']+['after-point']*10+['after-constraint-torque']*4+['after-all-applications','after-physics']
            assert [o['applicationCount'] for o in obs]==list(range(15))+[14,14]
            for stage in obs:
                assert len(stage['bodies'])==15 and {b['id'] for b in stage['bodies']}==set(bodies)
                assert len(stage['reducedCounteractingForceBits'])==stage['nativeDofCount'];vec(stage['reducedCounteractingForceBits'])
                count=stage['applicationCount']
                for b in stage['bodies']:
                    force=[0.,0.,0.];torque=[0.,0.,0.]
                    if stage['phase']!='after-physics':
                        assert b['centerBits']==bodies[b['id']]['center']
                        force=vec(bodies[b['id']]['force']);torque=vec(bodies[b['id']]['torque'])
                        for p in points[:count]:
                            if p['bodyId']==b['id']:
                                f=vec(p['appliedForceBits']);force=add(force,f);torque=add(torque,cross(sub(vec(p['appliedPositionBits']),vec(b['centerBits'])),f))
                        for t in torques[:max(0,count-10)]:
                            if t['bodyId']==b['id']:torque=add(torque,vec(t['appliedTorqueBits']))
                    for label,expected,field,limit in [('force',force,'accumulatedForceBits','forceAbsoluteNewtons'),('torque',torque,'accumulatedTorqueBits','torqueAbsoluteNewtonMeters')]:
                        check(label,max(map(abs,sub(vec(b[field]),expected))),LIMITS[limit]+LIMITS['relativeAccumulatorError']*max(map(abs,expected)),case=name,step=i,phase=stage['phase'],body=b['id'])
        print('NATIVE ROUTED LOAD ACCOUNTING '+name,flush=True)
        summaries.append(dict(case=name,physicalSteps=8*subdivisions,lateRejections=report['lateRejections'],replayRejections=report['replayRejections']))
    pairs={name:all(clean_state(a)==clean_state(b) for a,b in zip(states[name],states[control],strict=True)) for name,control in [('both-cut','quiet'),('invalid-last','quiet'),('both-replay','both')]}
    response={name:max(abs(a-b) for s,c in zip(states[name],states['quiet'],strict=True) for x,y in zip(s['bodies'],c['bodies'],strict=True) for a,b in zip(vec(x['jointPosition']),vec(y['jointPosition']),strict=True)) for name in ['left','right','both']}
    assert point_count==490*subdivisions and torque_count==196*subdivisions and len(checks)==26215*subdivisions
    # Retain the original ideal-hinge tests, including every failure. Their
    # truth is a separate output, not a condition silently widened for this run.
    ideal=[c for c in checks if c['label'] in ('analytic length rate','analytic power')]
    accounting=[c for c in checks if c['label'] not in ('analytic length rate','analytic power')]
    result=dict(completed=True,level=level,subdivisions=subdivisions,cases=summaries,
        physicalSteps=56*subdivisions,pointForces=point_count,constraintMoments=torque_count,
        exactControlPairs=pairs,diagnosticJointResponsesRadians=response,
        forceAccountingPassed=all(pairs.values()) and all(c['passed'] for c in accounting),
        idealHingeCriteriaPassed=all(c['passed'] for c in ideal),failedIdealChecks=sum(not c['passed'] for c in ideal),
        failedAccountingChecks=sum(not c['passed'] for c in accounting),originalIdealBounds=LIMITS,
        coupledAccuracyQualified=False,anatomicalCalibrationQualified=False,neuronalAuthorityQualified=False,standingQualified=False)
    write(package/checks_name,checks);write(package/analysis_name,result)
    print(f'Native {level}: force accounting {result["forceAccountingPassed"]}; ideal hinge criteria {result["idealHingeCriteriaPassed"]}.',flush=True)
    return result

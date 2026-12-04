"""Differentiate the recorded spatial route, retaining the failed ideal-hinge check.

Only the independent PowerShell study calls controls/compare. No body dynamics,
native player, muscle or neuron is rerun. The full spatial path and the ideal
one-coordinate hinge are deliberately reported as separate propositions.
"""
import json
import math
from pathlib import Path
import struct
import unittest
import mpmath as mp

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v):
    with p.open('x',encoding='utf-8') as stream:json.dump(v,stream,indent=2,allow_nan=False);stream.write('\n')
def real(bits):
    value=struct.unpack('>d',bytes.fromhex(bits))[0];assert math.isfinite(value);return value
def vector(bits):return [real(b) for b in bits]
def add(a,b):return tuple(x+y for x,y in zip(a,b,strict=True))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def mul(a,t):return tuple(x*t for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return mp.sqrt(dot(a,a))
def values(v):return tuple(mp.mpf(x) for x in v)
def at(p,velocity,t):return add(p,mul(velocity,t))

def spatial_length(t,*,a,b,c,va,vb,vc,origin,vo,u,v,omega,radius):
    """First derivative at zero, not a finite-time rigid-body trajectory."""
    n=cross(u,v)
    o=at(origin,vo,t);ut=at(u,cross(omega,u),t);vt=at(v,cross(omega,v),t);nt=at(n,cross(omega,n),t)
    A,B,C=at(a,va,t),at(b,vb,t),at(c,vc,t)
    pa,pb=sub(A,o),sub(B,o)
    xa,ya,za=dot(pa,ut),dot(pa,vt),dot(pa,nt)
    xb,yb,zb=dot(pb,ut),dot(pb,vt),dot(pb,nt)
    ra,rb=mp.sqrt(xa*xa+ya*ya),mp.sqrt(xb*xb+yb*yb)
    if ra<=radius or rb<=radius:raise ValueError('Endpoint is on or inside lateral cylinder.')
    angle=mp.atan2(yb,xb)-mp.atan2(ya,xa)
    if angle<0:angle+=2*mp.pi
    arc=angle-mp.acos(radius/ra)-mp.acos(radius/rb)
    if arc<=0:first=norm(sub(B,A))
    else:
        horizontal=mp.sqrt(ra*ra-radius*radius)+mp.sqrt(rb*rb-radius*radius)+radius*arc
        first=mp.sqrt(horizontal*horizontal+(zb-za)**2)
    return first+norm(sub(C,B))

def evaluate(inputs,digits):
    with mp.workdps(digits):
        args={k:(mp.mpf(v) if k=='radius' else values(v)) for k,v in inputs.items()}
        f=lambda t:spatial_length(t,**args)
        return {'length':mp.nstr(f(mp.mpf(0)),digits),'rate':mp.nstr(mp.diff(f,mp.mpf(0)),digits)}

def fixture(rate=0,scale=1,translation=(0,0,0),rotation=(0,0,0),skew=0):
    p=mp.mpf('2');s=mp.mpf(scale);w=mp.mpf(rate);z=mp.mpf(skew)
    a=(3*s,mp.mpf(0),mp.mpf(0));b=(3*s*mp.cos(p),3*s*mp.sin(p),z)
    c=(s*(mp.mpf('3.5')*mp.cos(p)+mp.sin(p)),s*(mp.mpf('3.5')*mp.sin(p)-mp.cos(p)),z)
    trans,rot=values(translation),values(rotation)
    def speed(point,extra):return add(add(trans,cross(rot,point)),extra)
    va=speed(a,(0,0,0));vb=speed(b,(-w*b[1],w*b[0],0));vc=speed(c,(-w*c[1],w*c[0],0))
    return dict(a=a,b=b,c=c,va=va,vb=vb,vc=vc,origin=(0,0,0),vo=trans,u=(1,0,0),v=(0,1,0),omega=rot,radius=2*s)

class SpatialControls(unittest.TestCase):
    def near(self,a,b):self.assertLess(abs(mp.mpf(a)-mp.mpf(b)),mp.mpf('1e-60'))
    def test_curve_length(self):
        with mp.workdps(80):self.near(evaluate(fixture(),80)['length'],2*mp.sqrt(5)+2*(2-2*mp.acos(mp.mpf(2)/3))+mp.sqrt(mp.mpf('1.25')))
    def test_positive_coordinate_rate(self):
        with mp.workdps(80):self.near(evaluate(fixture(2),80)['rate'],4)
    def test_negative_coordinate_rate(self):
        with mp.workdps(80):self.near(evaluate(fixture(-2),80)['rate'],-4)
    def test_quiet(self):
        with mp.workdps(80):self.near(evaluate(fixture(),80)['rate'],0)
    def test_rigid_translation(self):
        with mp.workdps(80):self.near(evaluate(fixture(translation=(.3,-.4,.6)),80)['rate'],0)
    def test_rigid_rotation(self):
        with mp.workdps(80):self.near(evaluate(fixture(rotation=(.3,-.4,.6)),80)['rate'],0)
    def test_combined_rigid_and_coordinate_motion(self):
        with mp.workdps(80):self.near(evaluate(fixture(2,translation=(.3,-.4,.6),rotation=(.7,.2,-.1)),80)['rate'],4)
    def test_uniform_scale(self):
        with mp.workdps(80):self.near(evaluate(fixture(2,scale=mp.mpf('.021')),80)['rate'],mp.mpf('.084'))
    def test_helical_axial_separation(self):
        with mp.workdps(80):
            h=2*mp.sqrt(5)+2*(2-2*mp.acos(mp.mpf(2)/3))
            self.near(evaluate(fixture(2,skew=1),80)['rate'],4*h/mp.sqrt(h*h+1))
    def test_clear_segment(self):
        with mp.workdps(80):
            f=fixture();f.update(a=(3,0,0),b=(4,0,0),c=(5,0,0),va=(0,0,0),vb=(0,0,0),vc=(2,0,0))
            r=evaluate(f,80);self.near(r['length'],2);self.near(r['rate'],2)
    def test_distal_segment_stretch(self):
        with mp.workdps(80):
            f=fixture();unit=mul(sub(f['c'],f['b']),1/norm(sub(f['c'],f['b'])));f['vc']=mul(unit,3)
            self.near(evaluate(f,80)['rate'],3)
    def test_inside_endpoint_rejected(self):
        f=fixture();f['a']=(1,0,0)
        with self.assertRaises(ValueError):evaluate(f,80)

def controls(package):
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(SpatialControls);assert suite.countTestCases()==12
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    write(package/'spatial-controls.json',dict(testsRun=result.testsRun,passed=result.wasSuccessful(),analyticSyntheticInputs=True,bodyModelsExecuted=False))
    if not result.wasSuccessful():raise RuntimeError('Analytic controls failed; do not interpret saved capture.')

def point_velocity(body,p):
    return add(values(vector(body['velocity'])),cross(values(vector(body['angular'])),sub(p,values(vector(body['center'])))))

def sample(path,bodies,fixture):
    # Reconstruct velocities from the actual saved rigid-body velocities and
    # centers. Do not use candidate path velocity or native power as input.
    with mp.workdps(110):
        points={p['id']:p for p in path['points']};parent=bodies[fixture['parent']];child=bodies[fixture['child']]
        a,b,c=[values(vector(points[k]['positionBits'])) for k in ('origin','patella','insertion')]
        origin=values(vector(path['pivotBits']));u=values(vector(path['uBits']));v=values(vector(path['vBits']));axis=cross(u,v)
        omega=values(vector(parent['angular']));relative=sub(values(vector(child['angular'])),omega);rate=dot(axis,relative)
        va,vc,vo=point_velocity(parent,a),point_velocity(child,c),point_velocity(parent,origin)
        vb=add(point_velocity(parent,b),mul(cross(axis,sub(b,origin)),rate))
        ideal=add(point_velocity(parent,c),mul(cross(axis,sub(c,origin)),rate));residual=sub(vc,ideal)
        direction=mul(sub(c,b),1/norm(sub(c,b)))
        # Keep these as binary64 inputs for both precisions. No intermediate
        # trajectory/reference is substituted into the saved body records.
        args=dict(a=a,b=b,c=c,va=va,vb=vb,vc=vc,origin=origin,vo=vo,u=u,v=v,omega=omega,radius=2*mp.mpf(real(fixture['scaleBits'])))
        args={k:float(x) if k=='radius' else [float(y) for y in x] for k,x in args.items()}
        point_errors={k:float(norm(sub(speed,values(vector(points[k]['velocityBits']))))) for k,speed in [('origin',va),('patella',vb),('insertion',vc)]}
        diag=dict(idealHingeRate=2*real(fixture['scaleBits'])*float(rate),recordedRelativeSpeed=real(path['relativeSpeedBits']),
            recordedNativeCoordinateSpeed=real(path['nativeJointSpeedBits']),insertionVelocityClosureError=[float(x) for x in residual],
            projectedClosureError=float(dot(residual,direction)),reconstructedPointVelocityErrors=point_errors,
            transverseAngularSpeed=float(norm(sub(relative,mul(axis,rate)))))
        return args,diag

def compare(package):
    cfg=read(package/'configuration.json');assert read(package/'spatial-controls.json')['passed']
    source=package/'capture';original=read(source/'configuration.json');limits=original['Limits']
    rows=[];powers=[];reference_rows=[]
    for pose in ('original','bent-knees'):
        for case in original['Cases']:
            folder=source/'native'/pose/case;report=read(folder/'routed-native-result.json');fixtures={f['muscleId']:f for f in report['fixtures']}
            for i in range(7):
                record=read(folder/f'step-{i:02}.json');bodies={b['id']:b for b in json.loads(record['beforeState'])['bodies']};expected_power=mp.mpf(0)
                with mp.workdps(110):
                    for path in record['paths']:
                        args,diag=sample(path,bodies,fixtures[path['muscleId']]);lo,hi=evaluate(args,80),evaluate(args,110)
                        agreement=max(abs(mp.mpf(lo[k])-mp.mpf(hi[k])) for k in ('length','rate'))
                        length_error=abs(mp.mpf(real(path['lengthBits']))-mp.mpf(hi['length']));rate_error=abs(mp.mpf(real(path['velocityBits']))-mp.mpf(hi['rate']))
                        ideal_error=real(path['velocityBits'])-diag['idealHingeRate'];unexplained=ideal_error-diag['projectedClosureError']
                        passed=agreement<=mp.mpf('1e-60') and length_error<=limits['lengthMeters'] and rate_error<=limits['velocityMetersPerSecond'] and max(diag['reconstructedPointVelocityErrors'].values())<=limits['velocityMetersPerSecond']
                        key=dict(pose=pose,case=case,step=i,muscle=path['muscleId'])
                        reference_rows.append(dict(**key,inputs=args,reference80=lo,reference110=hi))
                        rows.append(dict(**key,passed=bool(passed),referenceAgreement=str(agreement),lengthErrorMeters=float(length_error),rateErrorMetersPerSecond=float(rate_error),
                            originalIdealRateError=ideal_error,idealErrorAfterClosureAccounting=unexplained,diagnostics=diag))
                        expected_power-=mp.mpf(real(path['tensionBits']))*mp.mpf(hi['rate'])
                    observed=mp.mpf(real(json.loads(record['loadJson'])['nativeBoundaryPowerBits']));error=abs(observed-expected_power)
                    powers.append(dict(pose=pose,case=case,step=i,expectedPowerWatts=str(expected_power),recordedPowerWatts=float(observed),errorWatts=float(error),passed=bool(error<=limits['powerWatts'])))
            print('SAVED SPATIAL ROUTE '+pose+' '+case,flush=True)
    assert len(rows)==196 and len(powers)==98
    failed=read(package/'failure-review/review.json')
    result=dict(completed=True,spatialReferenceCriteriaPassed=all(r['passed'] for r in rows+powers),
        referencesPerPrecision=196,powerRecords=98,referenceDigits=[80,110],bounds=limits,
        originalMotionStudyStatus='FAILED',originalIdealHingeCriteriaPassed=False,originalFailureCounts=failed['failedCheckCounts'],
        originalBoundsChanged=False,originalFailurePreserved=True,spatialReferences=rows,powerChecks=powers,
        maximumRateErrorMetersPerSecond=max(r['rateErrorMetersPerSecond'] for r in rows),maximumPowerErrorWatts=max(r['errorWatts'] for r in powers),
        maximumIdealErrorAfterClosureAccounting=max(abs(r['idealErrorAfterClosureAccounting']) for r in rows),
        nativeKinematicClosureQualified=False,finiteTimeTrajectoryQualified=False,movingLoadStudyRequalified=False,
        anatomicalCalibrationQualified=False,neuronalAuthorityQualified=False,avatarStandingQualified=False,modelsExecuted=False,nativePlayerExecuted=False)
    write(package/'spatial-reference-values.json',reference_rows);write(package/'analysis.json',result)
    print('All 196 saved paths and 98 power records compared; spatial criteria: '+str(result['spatialReferenceCriteriaPassed'])+'. Original ideal-hinge failure remains FAILED.',flush=True)
    if not result['spatialReferenceCriteriaPassed']:raise RuntimeError('Spatial criteria failed; preserve original evidence and all limits.')

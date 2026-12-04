"""Independent high-precision fixed hip attachment mapping, run only in PowerShell."""
from decimal import Decimal as D,localcontext
import importlib.util
import json
from pathlib import Path
import xml.etree.ElementTree as ET
path=Path(__file__).with_name('muscle_frame_reference.py');spec=importlib.util.spec_from_file_location('hip_reference_math',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
POINT_BOUND=D('1e-12');REFERENCE_BOUND=D('1e-60')
def pelvis(left,right,hand):
    axis=m.unit(m.sub(right,left));hint=(D(0),D(1),D(0));up=m.unit(m.sub(hint,m.mul(axis,m.dot(hint,axis))))
    return m.mul(m.add(left,right),D('.5')),(m.mul(m.cross(up,axis),D(hand)),up,axis)
def mapped(fixture,side,point,precision):
    with localcontext() as context:
        context.prec=precision;l,r=fixture['sides'];hint=(D(0),D(1),D(0))
        if point['parentFrame']=='/bodyset/pelvis':
            sl,sr=[m.textvec(s['sourceHipInPelvis']) for s in (l,r)]
            tl,tr=[m.vec(s['nativeThighGeometry']['parentAnchorPosition']) for s in (l,r)]
            so,sb=pelvis(sl,sr,1);to,tb=pelvis(tl,tr,-1);scale=m.norm(m.sub(tr,tl))/m.norm(m.sub(sr,sl));target='pelvis'
        else:
            so=m.textvec(side['sourceHipInFemur']);sd=m.textvec(side['sourceKneeInFemur'])
            to=m.vec(side['nativeThighGeometry']['anchorPosition']);td=m.vec(side['nativeShinGeometry']['parentAnchorPosition'])
            sb=m.basis(so,sd,(D(1),D(0),D(0)),1);tb=m.basis(to,td,(D(0),D(0),D(1)),-1)
            scale=m.norm(m.sub(to,td))/m.norm(m.sub(so,sd));target=side['nativeThighGeometry']['id']
        original=tuple(m.number(v) for v in point['locationMeters']);local=m.sub(original,so)
        coordinates=[m.dot(local,axis)*scale for axis in sb]
        return tuple(to[i]+sum(coordinates[j]*tb[j][i] for j in range(3)) for i in range(3)),target
def compare(package):
    fixture=m.read(package/'hip-input/binding-input.json');ns={'t':'http://microsoft.com/schemas/VisualStudio/TeamTest/2010'};captures=[]
    for output in ET.parse(package/'test-results/focused.trx').findall('.//t:UnitTestResult/t:Output/t:StdOut',ns):
        for line in (output.text or '').splitlines():
            if line.strip().startswith('HIP_PATH_JSON '):captures.append(json.loads(line.strip().removeprefix('HIP_PATH_JSON ')))
    originals={muscle['name']:(side,muscle) for side in fixture['sides'] for muscle in side['muscles']}
    assert len(captures)==len(originals)==14 and {r['Path']['MuscleId'] for r in captures}==set(originals)
    rows=[]
    for capture in captures:
        path=capture['Path'];side,muscle=originals[path['MuscleId']]
        assert capture['Side']==side['side'] and path['BodyGeometryFingerprint']==fixture['originalNativeGeometrySha256']
        assert path['Provenance']==capture['Maps']['Fingerprint'] and len(path['Anchors'])==len(muscle['points'])
        assert m.path_digest(dict(path,Version='fixed-anchor-musculotendon-polyline-v1'))==path['Fingerprint']
        for key in ('Pelvis','LeftFemur','RightFemur'):
            frame=capture['Maps'][key];assert frame['SourceDefinitionSha256']==fixture['sourceSha256']
            assert frame['TargetGeometrySha256']==fixture['originalNativeGeometrySha256'] and frame['OrientationParity']==-1
            assert frame['ScaleProvenance']==('paired-left-right-hip-landmark-ratio' if key=='Pelvis' else 'paired-hip-knee-landmark-ratio')
        for original,native in zip(muscle['points'],path['Anchors'],strict=True):
            a,target=mapped(fixture,side,original,80);b,target2=mapped(fixture,side,original,110)
            assert target==target2==native['BodyId'] and original['name']==native['AttachmentId']
            candidate=tuple(m.number(native['LocalPositionMeters'][k]) for k in ('X','Y','Z'))
            with localcontext() as context:
                context.prec=110;agreement=max(abs(x-y) for x,y in zip(a,b,strict=True));error=max(abs(x-y) for x,y in zip(candidate,b,strict=True))
            rows.append(dict(muscle=muscle['name'],attachment=original['name'],targetBody=target,
                originalSourceMeters=original['locationMeters'],candidateMeters=[float(v) for v in candidate],
                reference80Meters=[str(v) for v in a],reference110Meters=[str(v) for v in b],
                maximumCoordinateErrorMeters=str(error),referenceAgreementMeters=str(agreement),passed=error<=POINT_BOUND and agreement<=REFERENCE_BOUND))
    assert len(rows)==30
    result=dict(completed=True,passed=all(r['passed'] for r in rows),muscles=14,points=30,sourceSha256=fixture['sourceSha256'],
        bodyGeometrySha256=fixture['originalNativeGeometrySha256'],referencePrecisions=[80,110],pointBoundMeters=str(POINT_BOUND),referenceBoundMeters=str(REFERENCE_BOUND),
        originalOrderAndSidePreserved=True,wrappedPathsImported=False,muscleDynamicsImported=False,nativeBodyExecuted=False,
        anatomicalFitQualified=False,standingQualified=False,rows=rows)
    for name,value in [('hip-analysis.json',result),('mapped-hip-paths.json',dict(version='declared-fixed-hip-paths-v1',runtimeSelected=False,anatomyQualified=False,paths=captures))]:
        with (package/name).open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
    assert result['passed'],'Hip mapping failed; retain original landmarks, points and bounds.'
    print('14 fixed hip paths / 30 original points reconciled at 80/110 digits. Native delivery, anatomical fit and standing remain separate.',flush=True)
    return result

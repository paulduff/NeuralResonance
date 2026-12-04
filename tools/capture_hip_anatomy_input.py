"""Preserve original hip muscle points and material landmarks; no model execution."""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
SELECTED=('glmed1','glmed2','glmed3','glmin1','glmin2','glmin3','piri')
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def capture(output):
    assert not output.exists();output.mkdir(parents=True)
    source=module('hip_original_source',ROOT/'tools/capture_muscle_anatomy_source.py')
    helper=module('hip_preservation',ROOT/'tools/native_articulated_head_study.py')
    lower=module('hip_original_frames',ROOT/'tools/capture_lower_leg_anatomy_input.py')
    helper.protected_copy(ROOT/'artifacts/muscle-anatomy-source-20261123',output/'source-evidence',['Rajagopal2016.osim','anatomy-catalog.json','provenance.json'])
    helper.protected_copy(ROOT/'artifacts/lower-leg-anatomy-input-20261123',output/'body-evidence',['binding-input.json'])
    helper.protected_copy(ROOT/'artifacts/named-muscle-native-20261123-998900-review',output/'native-review',['review.json'])
    review=read(output/'native-review/review.json');assert review['operatorReportedCompletion'] and review['namedNativeForceAccountingPassed']
    raw=(output/'source-evidence/Rajagopal2016.osim').read_bytes()
    assert hashlib.sha256(raw).hexdigest().upper()==source.MODEL_SHA256 and b'<!DOCTYPE' not in raw and b'<!ENTITY' not in raw
    model=ET.fromstring(raw).find('Model');joints={j.attrib['name']:j for j in model.findall('JointSet/objects/*')}
    muscles={m['name']:m for m in read(output/'source-evidence/anatomy-catalog.json')['muscles']}
    xmlmuscles={m.attrib['name']:m for m in model.findall('ForceSet/objects/*') if 'Muscle' in m.tag}
    original=read(output/'body-evidence/binding-input.json')['originalNativeEndpointJson'];endpoint=json.loads(original)
    geometry=json.loads(endpoint['geometryJson']);state=json.loads(endpoint['stateJson'])
    assert endpoint['physicsStep']==0 and endpoint['paused'] and endpoint['isolated'] and not endpoint['connected']
    assert hashlib.sha256(endpoint['geometryJson'].encode()).hexdigest().upper()==endpoint['bodyFingerprint']
    assert hashlib.sha256(endpoint['stateJson'].encode()).hexdigest().upper()==endpoint['stateHash']
    links={r['id']:r for r in geometry['links']};poses={r['id']:r for r in state['links']}
    sides=[]
    for side,target in [('l','left'),('r','right')]:
        hip=joints['hip_'+side];knee=joints['walker_knee_'+side]
        pelvis=lower.frame(hip,'socket_parent_frame');proximal=lower.frame(hip,'socket_child_frame');distal=lower.frame(knee,'socket_parent_frame')
        assert pelvis['parent']=='/bodyset/pelvis' and proximal['parent']==distal['parent']=='/bodyset/femur_'+side
        assert pelvis['orientationText']==proximal['orientationText']=='0 0 0'
        coordinates=list(hip.findall('coordinates/Coordinate'));assert coordinates and all(float(c.findtext('default_value'))==0 for c in coordinates)
        thigh=links[target+'_thigh'];shin=links[target+'_shin']
        assert thigh['parent']=='pelvis' and shin['parent']==thigh['id']
        selected=[]
        for stem in SELECTED:
            name=stem+'_'+side;muscle=muscles[name];xml=xmlmuscles[name]
            assert not muscle['requiresWrapping'] and not muscle['wrapping']
            assert {p['parentFrame'] for p in muscle['points']}=={'/bodyset/pelvis','/bodyset/femur_'+side}
            points=list(xml.findall('GeometryPath/PathPointSet/objects/*'))
            assert len(points)==len(muscle['points']) and all(p.tag=='PathPoint' for p in points)
            for p,record in zip(points,muscle['points'],strict=True):
                assert p.attrib['name']==record['name'] and p.findtext('socket_parent_frame')==record['parentFrame']
                assert p.findtext('location').strip()==record['originalLocationText']
            selected.append(muscle)
        sides.append(dict(side=side,targetSide=target,sourceHipInPelvis=pelvis,sourceHipInFemur=proximal,sourceKneeInFemur=distal,
            originalHipJoint=source.node(hip),originalKneeJoint=source.node(knee),nativeThighGeometry=thigh,nativeShinGeometry=shin,
            nativeThighInitialPose=poses[thigh['id']],muscles=selected))
    result=dict(version='paired-hip-anatomical-input-v1',createdUtc=datetime.now(timezone.utc).isoformat(),
        sourceUrl=source.MODEL_URL,sourceSha256=source.MODEL_SHA256,originalNativeGeometrySha256=endpoint['bodyFingerprint'],
        originalNativeStateSha256=endpoint['stateHash'],originalNativeEndpointJson=original,nativePelvisGeometry=links['pelvis'],
        nativePelvisInitialPose=poses['pelvis'],sides=sides,selectedMuscles=14,selectedPathPoints=30,
        proposedPelvisMapping='Both original hip centres, superior hint and explicit handedness; uniform inter-hip length ratio.',
        proposedFemurMapping='Original hip and knee material origins, anterior hint and explicit handedness; separate per-thigh length ratios.',
        scaleScope='Declared similarity of attachment geometry only; force, mass, fibre/tendon length and motor populations are not scaled or imported.',
        wrappedOrConditionalPathsImported=False,kneeMechanicsImported=False,mappedCoordinatesProduced=False,
        modelsExecuted=False,testsExecuted=False,runtimeSelected=False,anatomyQualified=False,standingQualified=False)
    assert sum(len(m['points']) for s in sides for m in s['muscles'])==30
    with (output/'binding-input.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    shutil.copyfile(__file__,output/Path(__file__).name)
    print(json.dumps(dict(output=str(output),muscles=14,originalPoints=30,mappedCoordinatesProduced=False,modelsExecuted=False,testsExecuted=False)),flush=True)
if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser();parser.add_argument('output',type=Path);args=parser.parse_args();capture(args.output.resolve())

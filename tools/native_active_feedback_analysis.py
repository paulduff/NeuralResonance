"""Reconcile saved original neurons, muscle forces and actual native receipts. No integration."""
from collections import Counter
import gzip
import hashlib
import importlib.util
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
n=module('active_feedback_native_arithmetic',ROOT/'tools/named_muscle_native_analysis.py')
identity=module('active_feedback_geometry',ROOT/'tools/native_geometry_identity.py')
archive=module('active_feedback_archive',ROOT/'tools/native_evidence_text_archive.py')
read=n.read
def rows(path):
    with (gzip.open(path,'rt',encoding='utf-8-sig') if path.suffix=='.gz' else path.open(encoding='utf-8-sig')) as stream:
        for line in stream:yield json.loads(line)
def checked(row):
    key='CanonicalJson' if 'CanonicalJson' in row else 'canonicalJson';sha='Sha256' if 'Sha256' in row else 'sha256'
    assert n.sha(row[key])==row[sha];return json.loads(row[key])
def checked_population_plan(row):
    # This writer deliberately stores Fingerprint, whereas packet envelopes
    # store Sha256. Keep both contracts strict instead of guessing hash fields.
    if not isinstance(row,dict) or set(row)!={'canonicalJson','fingerprint'}:
        raise ValueError('Population plan needs its exact canonicalJson/fingerprint envelope.')
    text,digest=row['canonicalJson'],row['fingerprint']
    if not isinstance(text,str) or not isinstance(digest,str) or n.sha(text)!=digest:
        raise ValueError('Population plan canonical bytes differ from their original fingerprint.')
    return archive.loads(text)

def fold(value):
    if isinstance(value,dict):return {k.lower():fold(v) for k,v in value.items()}
    if isinstance(value,list):return [fold(v) for v in value]
    return value

def case(package,condition,paths,limits):
    folder=package/'native'/condition['name'];saved=archive.Reader(folder)
    initial=saved.read(folder/'initial.json');final=saved.read(folder/'final.json');result=saved.read(folder/'result.json')
    assert result['completed'] and result['condition']==condition and result['physicalIntervals']==8
    assert initial['worldStartsPaused'] and initial['condition']==condition
    assert not any(result[k] for k in ('originalNeuronalEventsSuppliedByFixture','tendonForcesSuppliedByFixture','independentCoupledAccuracyQualified','physiologicalControlQualified','standingQualified'))
    plan_record=saved.read(folder/'population-plan.json');plan=checked_population_plan(plan_record);assert len(plan['Bindings'])==294
    assert plan_record['fingerprint']==initial['planFingerprint'],'Population plan and original initialization disagree.'
    original_initial=json.loads(initial['loop']['retainedEvidenceJson'])
    assert not original_initial['MotorState']['Body']['Running']
    assert len(initial['sources'])==2 and all(s['cell']['completedSteps']==0 for s in initial['sources'])
    owners={b['Motor']['Instance']:b for b in plan['Bindings']};assert len(owners)==294
    observed={};packet_events={};published={};delivered={};steps=Counter();packet_steps=Counter();closed=[];sequence=0;active_input=None;previous_more=False;batch_count=0
    last_head={};packet_sequences=Counter();packet_receipts=0
    for row in saved.rows(folder/'feedback.jsonl.gz'):
        sequence+=1;assert row['sequence']==sequence
        if sequence==1 or sequence%16==0:print(condition['name'],'saved feedback frame',sequence,'/',result['publications'],flush=True)
        f=checked(row);assert f['Failure'] is None and f['CompletedIntervals']==len(closed)
        head=f['ObservedHead'];native=json.loads(f['NativeReplyJson']);physical=len(closed)+2
        assert native['physicsStep']==head['PhysicsStep']==physical and native['stateHash']==head['BodyStateSha256'] and native['observationsHash']==head['ObservationsSha256']
        if physical in last_head:assert head==last_head[physical]
        last_head[physical]=head
        for s in f['SensorySteps']:
            cell=s['CellId'];actual=s['Original'];assert actual['Start']['SourceStep']==steps[cell] and actual['End']['SourceStep']==steps[cell]+1
            steps[cell]+=1;assert s['State']['CompletedSteps']==steps[cell] and all(math.isfinite(v) for v in s['State']['Values'])
            event=actual['Observation']['Event']
            if event is not None:
                assert event['MessageId'] not in observed and event['CellId']==cell and event['CompletedStep']==steps[cell]
                observed[event['MessageId']]=event
        if f['OriginalNucleus'] is not None:
            assert not previous_more
            nucleus=checked(f['OriginalNucleus']);active_input=f['Projected'];source_receipts=f['ActualSourceReceipts']
            assert nucleus['ReceiverTimePolicy']=='ObservedHeadEndpoint' and nucleus['Failure'] is None
            assert nucleus['ReceiverThroughMs']<=nucleus['ObservedHeadThroughMs']==head['NeuralMs']
            assert active_input['SourceFrameSha256']==f['OriginalNucleus']['Sha256'] and active_input['CompletedThroughMs']==nucleus['ReceiverThroughMs']
            for packet in nucleus['Packets']:
                cell=packet['Source']['CellId'];assert packet['StartingStep']==packet_steps[cell] and packet['CompletedStep']==steps[cell]
                packet_steps[cell]=packet['CompletedStep']
                for event in packet['Events']:
                    key=event['MessageId'];assert key not in packet_events;original=observed[key]
                    assert all(event[k]==original[k] for k in ('MessageId','Ordinal','CompletedStep'))
                    assert event['CrossingTimeMs']==original['Crossing']['TimeMs'];packet_events[key]=event
            packets={p['TargetInstance']:p for p in active_input['Packets']};assert len(packets)==len(source_receipts)==2
            for receipt in source_receipts:
                packet=packets[receipt['TargetInstance']];checked(packet)
                assert receipt['PacketSha256']==packet['Sha256'] and receipt['AcceptedEvents']==packet['EventCount']
                assert receipt['SourceSequence']==packet['SourceSequence']==active_input['Sequence']
                assert receipt['SourceFrameSha256']==packet['SourceFrameSha256']==active_input['SourceFrameSha256']
                packet_receipts+=1
        else:
            assert previous_more and not f['SensorySteps'] and f['Projected'] is None and f['ActualSourceReceipts'] is None
        motor=f['MotorFrame'];m=checked(motor);assert m['Failure'] is None and m['Input']==active_input
        assert m['SourceReceipts']==source_receipts
        outputs=[]
        for output in m['MotorFrames']:
            captured=checked(output);assert captured['MotorBatches']==output['MotorBatches']
            known={e['MessageId']:e for cell in captured['Cells'] for e in cell['Emissions']}
            for batch in output['MotorBatches']:
                owner=batch['SourceInstanceKey'];assert owner in owners
                packet_sequences[owner]+=1;assert batch['Sequence']==packet_sequences[owner]
                outputs.append(batch);batch_count+=1
                for spike in batch['Spikes']:
                    key=spike['MessageId'];assert key not in published;event=known[key]
                    for field in ('MessageId','Ordinal','FiredAtNeuralMs','SourceNeuronId','ProjectionId','SourceSynapseId'):assert spike[field]==event[field],field
                    assert owner==event['SourceInstanceKey'] and event['SourceNeuronId']==owners[owner]['Motor']['Neuron']
                    assert event['ProjectionId']==owners[owner]['Motor']['Projection'] and event['SourceSynapseId']==owners[owner]['Motor']['Synapse']
                    assert not spike['IsSyntheticBackground'] and not spike['IsFeedback'];published[key]=event
        assert len(outputs)==len(m['BodyReceipts'])
        for batch,receipt in zip(outputs,m['BodyReceipts'],strict=True):
            assert receipt['Original']==batch
            for field in ('Version','SessionId','SourceInstanceKey','AnatomyFingerprint','Sequence'):assert receipt['Actual'][field]==batch[field]
        assert motor['CloseBodyIntervalRequested']==m['CloseBodyIntervalRequested']
        previous_more=motor['MoreKnownWork'];assert previous_more==m['MoreKnownWork']
        assert row['intervalComplete']==f['IntervalComplete']==(motor['ClosedStep'] is not None)
        for s in f['SensoryState']['Sources']:assert s['CompletedSteps']==s['AcknowledgedSteps']==steps[s['CellId']]
        if motor['ClosedStep'] is not None:
            assert not previous_more and motor['CloseBodyIntervalRequested'] and motor['Outcome']==2
            value=motor['ClosedStep'];assert value==m['ClosedStep'] and value['After']==f['PhysicalStep']['After']
            assert value['Before']['PhysicsStep']==physical-1 and value['After']['PhysicsStep']==physical
            assert set(steps.values())=={(len(closed)+1)*condition['sensorySteps']}
            for arrival in value['Arrivals']:
                key=arrival['MessageId'];assert key in published and key not in delivered;event=published[key]
                for field in ('MessageId','Ordinal','FiredAtNeuralMs','SourceInstanceKey','SourceNeuronId','ProjectionId','SourceSynapseId'):assert arrival[field]==event[field]
                assert value['Before']['PhysicalTimeMs']<arrival['ArrivalAtBodyMs']<=value['After']['PhysicalTimeMs']
                assert abs(arrival['ArrivalAtBodyMs']-(event['FiredAtNeuralMs']-1000+2.0625))<=1e-12
                delivered[key]=arrival
            assert m['Body']['DeliveredEvents']==len(delivered)
            assert sum(u['Arrivals'] for muscle in value['Muscles'].values() for u in muscle['Units'])==len(delivered)
            assert all(len(muscle['Units'])==147 for muscle in value['Muscles'].values())
            closed.append(value)
    assert len(closed)==8 and len(steps)==2 and set(steps.values())=={8*condition['sensorySteps']} and packet_steps==steps
    assert observed.keys()==packet_events.keys() and set(packet_sequences)==set(owners)
    assert sequence==result['publications'] and sum(steps.values())==result['sensorySteps']
    assert final['loop']['completedIntervals']==8 and final['loop']['pending'] is None and final['loop']['failure'] is None
    original={e['messageId']:e for cell in final['motor']['cells'] for e in cell['emissions']}
    assert published.keys()==original.keys()
    for key,event in published.items():assert fold(event)==fold(original[key])
    expected_due={key for key,event in published.items() if event['FiredAtNeuralMs']-1000+2.0625<=closed[-1]['After']['PhysicalTimeMs']}
    assert expected_due==delivered.keys()
    archive_proof=saved.verify_all()
    wire=wire_case(package,folder,initial,closed,paths,limits,saved)
    wire['textArchive']=archive_proof
    return dict(name=condition['name'],feedbackFrames=sequence,sensorySteps=sum(steps.values()),observedSensoryEvents=len(observed),
        projectedPacketReceipts=packet_receipts,originalMotorEvents=len(published),motorBatches=batch_count,deliveredMotorEvents=len(delivered),
        maximumActiveForceNewtons=max(m['Forces']['ActiveFiberForceNewtons'] for s in closed for m in s['Muscles'].values()),**wire)

def wire_case(package,folder,initial,closed,paths,limits,saved):
    wire=folder/'tendon-bridge';config=read(folder/'input.json');text=(folder/'input.json').read_text(encoding='utf-8-sig')
    assert config==read(wire/'configuration.json') and config['protocol']=='named-avatar-tendon-wire-v1'
    assert config['mechanicsMode']=='no-joint-friction' and config['passivePreludeSteps']==1
    ack=list(rows(folder/'acknowledged.jsonl'));heads=list(saved.rows(folder/'heads.jsonl'));assert len(ack)==len(heads)==10
    previous=read(wire/'hello.json');assert previous==ack[0];dt=n.real(config['stepSeconds'])*1000;assert dt==4.999999888241291
    raw=previous['geometryJson'];geometry=json.loads(raw);assert n.sha(raw)==previous['bodyFingerprint']
    token='"version":"declared-named-avatar-tendon-paths-v1"';assert raw.count(token)==1
    canonical,_,_,_=identity.geometry_identity(raw.replace(token,'"version":"declared-full-avatar-tendon-paths-v2"',1))
    original=json.loads(read(package/'inputs/binding.json')['originalNativeEndpointJson']);old_geometry=json.loads(original['geometryJson'])
    old_canonical,_,_,_=identity.geometry_identity(original['geometryJson'])
    quoted=json.dumps(geometry['declarationsJson'],ensure_ascii=False);assert canonical.count(quoted)==1
    assert canonical.replace(quoted,json.dumps(old_geometry['declarationsJson'],ensure_ascii=False),1)==old_canonical
    original_quiet=list(rows(package/'inputs/quiet.jsonl'))
    assert [a['stateJson'] for a in ack[:2]]==[a['stateJson'] for a in original_quiet[:2]]
    declarations=json.loads(geometry['declarationsJson'])['paths']
    assert declarations==[dict(id=d['muscleId'],provenance=d['provenance'],anchors=[dict(id=a['id'],bodyId=a['bodyId'],
        xBits=a['x']['bits'],yBits=a['y']['bits'],zBits=a['z']['bits']) for a in d['anchors']]) for d in config['declarations']]
    hashes={d['id']:identity.path_digest(d,previous['bodyFingerprint']) for d in declarations}
    for declared,path in zip(config['declarations'],paths,strict=True):
        assert declared['muscleId']==path['MuscleId'] and declared['provenance']==path['Provenance']
        for a,b in zip(declared['anchors'],path['Anchors'],strict=True):
            assert a['id']==b['AttachmentId'] and a['bodyId']==b['BodyId']
            assert tuple(n.real(a[k]) for k in ('x','y','z'))==tuple(b['LocalPositionMeters'][k] for k in ('X','Y','Z'))
    requests=sorted(wire.glob('request-*.json'));replies=sorted(wire.glob('reply-*.json'));assert len(requests)==len(replies)
    by_sequence={0:previous};operations=Counter();step=0;force_checks=0
    for ordinal,(qf,rf) in enumerate(zip(requests,replies,strict=True),1):
        q=read(qf);r=read(rf);op=q['operation'];operations[op]+=1
        assert q['sequence']==r['sequence']==ordinal and q['operation']==r['operation']
        assert q['sessionId']==r['sessionId']==config['sessionId'] and q['configurationHash']==r['configurationHash']==n.sha(text)
        assert q['expectedStep']==previous['physicsStep'] and q['stateHash']==previous['stateHash']
        assert r['bodyFingerprint']==previous['bodyFingerprint'] and r['geometryJson']==previous['geometryJson']
        assert r['physicsStep']==previous['physicsStep']+(op in ('step','prelude'))
        assert n.real(q['startTimeMs'])==previous['physicsStep']*dt and n.real(q['endTimeMs'])==n.real(r['physicalTimeMs'])==r['physicsStep']*dt
        assert r['paused'] and r['isolated'] and not r['connected'] and r['unity']=='6000.3.19f1'
        assert r['stateHash']==n.sha(r['stateJson']) and r['observationsHash']==n.sha(r['observationsJson'])
        assert [(p['muscleId'],p['pathFingerprint']) for p in r['paths']]==list(hashes.items())
        if op not in ('step','prelude'):assert all(r[k]==previous[k] for k in ('stateJson','observationsJson','applicationsJson','paths'))
        if op=='step':
            s=closed[step];before=fold(initial['muscles'] if step==0 else closed[step-1]['Muscles']);step+=1
            assert s['Before']['PhysicsStep']==previous['physicsStep'] and s['After']['PhysicsStep']==r['physicsStep']
            assert q['effortId'].replace('-','')==r['lastAppliedEffortId'].replace('-','')==s['Effort']['EffortId'].replace('-','')
            tensions={t['muscleId']:n.real(t['axialNewtons']) for t in q['tensions']}
            assert tensions=={t['MuscleId']:t['AxialNewtons'] for t in s['Effort']['Tensions']}
            assert tensions=={key:m['forces']['tendonaxialforcenewtons'] for key,m in before.items()}
            assert [(p['MuscleId'],p['LengthMeters']) for p in s['Before']['Paths']]==[(p['muscleId'],n.real(p['lengthMeters'])) for p in previous['paths']]
            assert [(p['MuscleId'],p['LengthMeters']) for p in s['After']['Paths']]==[(p['muscleId'],n.real(p['lengthMeters'])) for p in r['paths']]
            assert all(s['Muscles'][p['muscleId']]['MusculotendonLengthMeters']==n.real(p['lengthMeters']) for p in r['paths'])
            work=sum(tensions[a['MuscleId']]*(a['LengthMeters']-b['LengthMeters']) for a,b in zip(s['Before']['Paths'],s['After']['Paths'],strict=True))
            assert abs(work-s['HeldTensionWorkOnBodyJoules'])<=1e-12
            apps=json.loads(r['applicationsJson'])['points'];assert len(apps)==8
            states={state['id']:state for state in json.loads(previous['stateJson'])['links']};index=0
            for path,measurement in zip(paths,previous['paths'],strict=True):
                points=apps[index:index+4];index+=4;positions=[n.bitsvec(a['pointBits']) for a in points];directions=[];length=0.
                for a,b in zip(positions,positions[1:]):
                    delta=n.sub(b,a);distance=math.sqrt(n.dot(delta,delta));assert distance>0;length+=distance;directions.append(n.mul(delta,1/distance))
                assert abs(length-n.real(measurement['lengthMeters']))<=limits['pathLengthMeters']
                for i,(a,anchor) in enumerate(zip(points,path['Anchors'],strict=True)):
                    assert a['muscleId']==path['MuscleId'] and a['attachmentId']==anchor['AttachmentId'] and a['bodyId']==anchor['BodyId']
                    state=states[a['bodyId']];local=tuple(n.f32(anchor['LocalPositionMeters'][k]) for k in ('X','Y','Z'));rot=n.bitsvec(state['rotationBits']);v=rot[:3]
                    expected=n.add(n.bitsvec(state['positionBits']),n.add(local,n.mul(n.cross(v,n.add(n.cross(v,local),n.mul(local,rot[3]))),2)))
                    assert max(abs(x-y) for x,y in zip(expected,positions[i],strict=True))<=limits['nativePointMeters']
                    force=(0.,0.,0.);tension=tensions[path['MuscleId']]
                    if i:force=n.sub(force,n.mul(directions[i-1],tension))
                    if i<len(directions):force=n.add(force,n.mul(directions[i],tension))
                    requested=tuple(n.real(a[k]) for k in ('requestedXBits','requestedYBits','requestedZBits'))
                    assert max(abs(x-y) for x,y in zip(force,requested,strict=True))<=limits['forceNewtons']
                    assert n.bitsvec(a['appliedBits'])==tuple(n.f32(x) for x in requested);force_checks+=1
        by_sequence[ordinal]=r;previous=r
    assert step==operations['step']==8 and operations['prelude']==operations['bind']==operations['stop']==1 and previous['operation']=='stop'
    for index,(a,head) in enumerate(zip(ack,heads,strict=True)):
        assert by_sequence[a['sequence']]==a and a['physicsStep']==head['physicsStep']==index
        assert a['stateHash']==head['bodyStateSha256'] and a['observationsJson']==head['originalObservationsJson']
        observation=json.loads(a['observationsJson']);assert len(observation['skullJson'])==len(head['samples'])==3
        for sample,raw in zip(head['samples'],observation['skullJson'],strict=True):assert sample['originalNativeJson']==raw and sample['nativeSha256']==n.sha(raw)
    heartbeats=list(rows(folder/'keepalive.jsonl'))
    for index,beat in enumerate(heartbeats,1):
        assert beat['Ordinal']==index and beat['EndpointUnchanged'] and beat['CommandResent'] is False
        before=json.loads(beat['BeforeJson']);after=json.loads(beat['AfterJson'])
        assert by_sequence[before['sequence']]==before and by_sequence[after['sequence']]==after and after['operation']=='inspect'
        assert before['physicsStep']==after['physicsStep'] and before['stateJson']==after['stateJson'] and before['observationsJson']==after['observationsJson']
    assert len(heartbeats)==read(folder/'result.json')['inspectionCount']
    return dict(physicalIntervals=8,originalHeadReceipts=30,nativePointForces=force_checks,readOnlyHeartbeats=len(heartbeats))

def compare(package,output=None):
    cfg=read(package/'configuration.json');mapping=read(package/'inputs/mapping.json')
    overall=read(package/'native/result.json')
    assert overall['completed'] and overall['completedCases']==overall['expectedCases']==2 and overall['actualUnityExecuted'] is True
    paths=sorted([r['path'] for r in mapping['paths'] if r['path']['MuscleId'] in ('tibant_l','tibant_r')],key=lambda p:p['MuscleId'])
    results=[case(package,c,paths,cfg['NativeLimits']) for c in cfg['Cases']]
    assert sum(r['sensorySteps'] for r in results)==393216 and sum(r['nativePointForces'] for r in results)==128
    result=dict(completed=True,cases=results,originalSourceAndNativeAccountingPassed=True,actualUnityExecuted=True,
        independentCoupledAccuracyQualified=False,physiologicalControlQualified=False,standingQualified=False)
    destination=package/'native-analysis.json' if output is None else Path(output)
    with destination.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print('Two actual full-population feedback cases and 393,216 original sensory steps reconciled. Event counts are reported separately; standing and physiology remain unqualified.',flush=True)
    return result

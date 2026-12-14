"""Account for the four-source, two-muscle native plantar bridge.

The earlier eight-interval reader must remain frozen for its original
capture. Carry its force checks forward here with the new recording schema.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyse_feedback_cost as cost
import feedback_blocks as blocks
from native_active_feedback_analysis import checked_population_plan,fold,identity,n,rows
from native_plantar_receipts import Touch,Pathway,VERSION,EPOCH,DT,INTERVALS,identity as fingerprint
from native_evidence_text_archive import loads
from vestibular_load_replay import selection

read=cost.read
CASES=[dict(name=f'{arm}-{steps}',sensorySteps=steps,muscleSubsteps=160)
       for steps in (8192,16384) for arm in ('cut','touch')]
LIMITS=dict(nativePointMeters=2e-6,pathLengthMeters=2e-12,forceNewtons=1e-10)


def checked(row):
    content=row['canonicalJson'] if 'canonicalJson' in row else row['CanonicalJson']
    sha=row['sha256'] if 'sha256' in row else row['Sha256']
    assert n.sha(content)==sha
    return loads(content)


def case(package,root,condition,paths,limits):
    if not __debug__:raise RuntimeError("Assertions required")
    folder=root/condition['name']
    saved=blocks.Reader(folder)
    settings=read(folder/'cost-settings.json')
    dt=read(folder/'cost-duration.json')
    session=read(folder/'input.json')['sessionId']
    assert uuid.UUID(settings['session']).hex==session
    assert settings['profile']==(root.name=='profile') and settings['condition']==condition
    assert settings['cpuReference'] and settings['visible'] and not settings['liveServices']
    assert settings['motorCells']==settings['unitBindings']==settings['motorContacts']==294
    assert settings['muscles']==2 and settings['vestibularFibres']==4 and settings['plantarFibres']==8
    assert dt['frequency']>0 and dt['wallTicks']>0 and dt['completedIntervals']==INTERVALS
    assert dt['bodyMs']==INTERVALS*DT and settings['physicsStepMs']==DT
    touch=Touch(folder,condition,session)
    initial=saved.read(folder/'initial.json');final=saved.read(folder/'final.json');result=saved.read(folder/'result.json')
    assert result['completed'] and result['condition']==condition and result['physicalIntervals']==INTERVALS
    assert initial['worldStartsPaused'] and initial['condition']==condition
    assert not any(result[k] for k in ('originalNeuronalEventsSuppliedByFixture','tendonForcesSuppliedByFixture','independentCoupledAccuracyQualified','physiologicalControlQualified','standingQualified'))
    plan_record=saved.read(folder/'population-plan.json');plan=checked_population_plan(plan_record);assert len(plan['Bindings'])==294
    assert plan_record['fingerprint']==initial['planFingerprint'],'Population plan and original initialization disagree.'
    original_initial=json.loads(initial['loop']['retainedEvidenceJson'])
    assert original_initial['Version']==VERSION and not original_initial['Feedback']['MotorState']['Body']['Running']
    assert original_initial['Feedback']['Version']=='native-mixed-vestibular-recurrent-motor-loop-v1'
    assert not plan['PrescribedPopulationEventsImported'] and not plan['AnatomicalRecruitmentCalibrated']
    otolith=saved.read(folder/'otolith-initial.json')
    assert otolith['selection']==selection() and len(otolith['cells'])==2
    assert all(s['initial']['completedSteps']==0 for s in otolith['cells'])
    sensory_ids={s['source']['cellId'] for s in initial['sources']+otolith['cells']}
    assert len(sensory_ids)==4 and {s['cellId'] for s in otolith['contacts']}==sensory_ids
    assert {s['mount']['sensorId'] for s in otolith['cells']}=={'left','right'}
    assert len(initial['sources'])==2 and all(s['cell']['completedSteps']==0 for s in initial['sources'])
    owners={b['Motor']['Instance']:b for b in plan['Bindings']};assert len(owners)==294
    pathway=Pathway(touch,owners,read(package/'inputs/connectivity.json'))
    assert len({b['Contact']['MotorUnitId'] for b in owners.values()})==294
    assert Counter(b['MuscleId'] for b in owners.values())==dict(tibant_l=147,tibant_r=147)
    assert all(b['Contact']['ConductionDelayMs']==2.0625 for b in owners.values())
    assert len({b['Motor']['Neuron'] for b in owners.values()})==294
    assert [b['ReticularSourceIndex'] for b in plan['Bindings']]==[i%256 for i in range(294)]
    active_cells={k:hashlib.sha256() for k in sensory_ids}
    observed={};packet_events={};published={};delivered={};steps=Counter();packet_steps=Counter();closed=[];sequence=0;active_input=None;previous_more=False;batch_count=0
    last_head={};packet_sequences=Counter();packet_receipts=0
    for row in saved.rows(folder/'feedback.jsonl.gz'):
        sequence+=1;assert row['sequence']==sequence
        if sequence==1 or sequence%16==0:print(condition['name'],'saved feedback frame',sequence,'/',result['publications'],flush=True)
        outer=checked(row)
        touch.record(outer,len(closed)+1)
        f=outer['Feedback']
        assert f['Failure'] is None and f['CompletedIntervals']==len(closed)
        assert f['Fingerprint']==original_initial['Feedback']['Fingerprint']
        head=f['ObservedHead'];native=json.loads(f['NativeReplyJson']);physical=len(closed)+2
        assert native['physicsStep']==head['PhysicsStep']==physical and native['stateHash']==head['BodyStateSha256'] and native['observationsHash']==head['ObservationsSha256']
        assert native['sessionId']==session and native['stateHash']==touch.ack[physical]['stateHash']
        assert native['observationsHash']==touch.ack[physical]['observationsHash']
        if physical in last_head:assert head==last_head[physical]
        last_head[physical]=head
        for s in f['SensorySteps']:
            cell=s['CellId'];actual=s['Original'];assert actual['Start']['SourceStep']==steps[cell] and actual['End']['SourceStep']==steps[cell]+1
            steps[cell]+=1;assert s['State']['CompletedSteps']==steps[cell] and all(math.isfinite(v) for v in s['State']['Values'])
            assert s['State']['Failure'] is None and s['State']['CellId']==cell
            assert actual['End']['SourceNeuralMs']==s['State']['TimeMs']
            # Retain a compact exact signature of every recorded voltage, ion
            # and compensation state, independent of trial-local identifiers.
            active_cells[cell].update(struct.pack('<d',s['State']['TimeMs']))
            for key in ('Values','AdditionResiduals','Ledgers','LedgerAdditionResiduals'):
                v=s['State'][key]
                assert all(map(math.isfinite,v))
                active_cells[cell].update(struct.pack('<I'+str(len(v))+'d',len(v),*v))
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
            pathway.vestibular(nucleus,active_input,checked)
            assert {p['Source']['CellId'] for p in nucleus['Packets']}==sensory_ids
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
        for record in m['NeuronalFrames']:
            network=checked(record)
            assert network['Failure'] is None
            for transfer in network['Transfers']:
                pathway.recurrent(transfer,checked(transfer['Original']),checked)
        outputs=[]
        for output in m['MotorFrames']:
            captured=checked(output);assert captured['MotorBatches']==output['MotorBatches']
            pathway.motor(captured,checked)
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
            pathway.arrivals(value)
            closed.append(value)
    assert len(closed)==INTERVALS and set(steps)==sensory_ids
    assert set(steps.values())=={INTERVALS*condition['sensorySteps']} and packet_steps==steps
    assert observed.keys()==packet_events.keys() and set(packet_sequences)==set(owners)
    assert sequence==result['publications'] and sum(steps.values())+8*INTERVALS*touch.divisions==result['sensorySteps']
    assert final['loop']['completedIntervals']==INTERVALS and final['loop']['pending'] is None and final['loop']['failure'] is None
    original={e['messageId']:e for cell in final['motor']['cells'] for e in cell['emissions']}
    assert published.keys()==original.keys()
    for key,event in published.items():assert fold(event)==fold(original[key])
    expected_due={key for key,event in published.items() if event['FiredAtNeuralMs']-1000+2.0625<=closed[-1]['After']['PhysicalTimeMs']}
    assert expected_due==delivered.keys()
    assert len(final['motor']['cells'])==294 and len(final['sources'])==4
    assert all(s['completedSteps']==steps[s['cellId']] for s in final['sources'])
    assert all(not s['faulted'] and not s['cell']['faulted'] for s in final['motor']['cells'])
    evidence=pathway.finish(final,m['CircuitState'])
    evidence['sole']=touch.finish()
    evidence['motorEmissions']=sorted((e['FiredAtNeuralMs'],e['SourceInstanceKey'],e['Ordinal']) for e in published.values())
    evidence['motorArrivals']=sorted((e['ArrivalAtBodyMs'],e['MotorUnitId'],e['Ordinal']) for e in delivered.values())
    evidence['sensoryTrajectories']={k:v.hexdigest() for k,v in active_cells.items()}
    evidence['bindings']=fingerprint(plan['Bindings'])
    evidence['forces']=[dict(step=s['After']['PhysicsStep'],ms=s['After']['PhysicalTimeMs'],
                            applied={t['MuscleId']:t['AxialNewtons'] for t in s['Effort']['Tensions']},
                            active={name:m['Forces']['ActiveFiberForceNewtons'] for name,m in s['Muscles'].items()},
                            tendon={name:m['Forces']['TendonAxialForceNewtons'] for name,m in s['Muscles'].items()})
                        for s in closed]
    archive_proof=saved.verify_all()
    wire=wire_case(package,folder,initial,closed,paths,limits,saved)
    wire['textArchive']=archive_proof
    return dict(name=condition['name'],session=session,evidence=evidence,elapsedSeconds=dt['wallTicks']/dt['frequency'],
        feedbackFrames=sequence,sensorySteps=result['sensorySteps'],observedSensoryEvents=len(observed),
        projectedPacketReceipts=packet_receipts,originalMotorEvents=len(published),motorBatches=batch_count,deliveredMotorEvents=len(delivered),
        maximumActiveForceNewtons=max(m['Forces']['ActiveFiberForceNewtons'] for s in closed for m in s['Muscles'].values()),**wire)

def wire_case(package,folder,initial,closed,paths,limits,saved):
    wire=folder/'tendon-bridge';config=read(folder/'input.json');text=(folder/'input.json').read_text(encoding='utf-8-sig')
    assert config==read(wire/'configuration.json') and config['protocol']=='named-avatar-tendon-wire-v1'
    assert config['mechanicsMode']=='no-joint-friction' and config['passivePreludeSteps']==1
    ack=list(rows(folder/'acknowledged.jsonl'));heads=list(saved.rows(folder/'heads.jsonl'));assert len(ack)==len(heads)==INTERVALS+2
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
    placement={}
    if (package/'inputs/floor-reference.json').exists():
        from native_floor_input import audit_player
        placement['floorAttachment']=audit_player(package,folder,initial,ack)
    else:
        assert not (folder/'floor-attachment.json').exists() and not list(wire.glob('start-*.json'))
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
    assert step==operations['step']==INTERVALS and operations['prelude']==operations['bind']==operations['stop']==1 and previous['operation']=='stop'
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
    assert force_checks==8*INTERVALS
    return dict(physicalIntervals=INTERVALS,originalHeadReceipts=len(heads)*3,nativePointForces=force_checks,
                readOnlyHeartbeats=len(heartbeats),**placement)


def first_difference(left,right,time):
    # Compare complete lists, including a genuine extra or missing event.
    for a,b in zip(left,right):
        if a!=b:return min(time(a),time(b))
    n=min(len(left),len(right))
    if len(left)>n:return time(left[n])
    if len(right)>n:return time(right[n])
    return None


def effect(cut,touch):
    """Express event times relative to physical placement in milliseconds."""
    a,b=cut['sole'],touch['sole']
    assert not a['emitted'] and not a['received'] and a['firstAppliedInputMs'] is None
    assert cut['bindings']==touch['bindings'] and cut['receiverTicks']==touch['receiverTicks']
    assert len(a['loads'])==len(b['loads'])==INTERVALS+2
    assert len(a['targets'])==len(b['targets'])>0
    assert len(cut['motorMembranes'])==len(touch['motorMembranes'])>0
    first=b['firstAppliedInputMs']
    delivered=min((event[0] for event in b['received']),default=None)
    # The baseline initializes geometry. The last endpoint has no following
    # active interval. Neither is a measured input used by these fibres.
    for arm in (a,b):
        assert [r['ms'] for r in arm['loads']]==[k*DT for k in range(INTERVALS+2)]
        assert arm['firstMeasuredContactMs']==next((r['ms'] for r in arm['loads'] if r['peakPa']>0),None)
    used=next((i for i in range(1,INTERVALS+1) if b['loads'][i]['peakPa']>0),None)
    until=INTERVALS+2 if used is None else used+1
    assert a['loads'][:until]==b['loads'][:until],'Unmatched load through first usable contact'
    assert first==(None if used is None else EPOCH+used*DT)
    assert all(first is not None and event[0]>first for event in b['emitted'])
    assert len(b['emitted'])==len(b['received'])+b['pending']
    physical_end=b['loads'][-1]['ms']
    after_end=sum(t>EPOCH+physical_end for t,*_ in b['received'])
    remaining=None if delivered is None else max(0.,physical_end-(delivered-EPOCH))
    first_target=None
    peak=0.
    for u,v in zip(a['targets'],b['targets'],strict=True):
        assert u['TimeMs']==v['TimeMs'] and u['Tick']==v['Tick']
        for x,y in zip(u['Targets'],v['Targets'],strict=True):
            assert x['Index']==y['Index']
            peak=max(peak,abs(x['VoltageMv']-y['VoltageMv']))
            if x!=y:
                assert delivered is not None and u['TimeMs']>=delivered,'Targets differ before touch delivery'
                if first_target is None:first_target=u['TimeMs']-EPOCH
    changes={}
    for name in ('spinal','reticular','nucleus'):
        changes[name+'Spike']=first_difference(cut['outgoing'][name],touch['outgoing'][name],
                                               lambda e:e['TimestampMs']-EPOCH)
    for kind in ('motorMembranes','motorEmissions','motorArrivals'):
        offset=0 if kind=='motorArrivals' else EPOCH
        changes[kind]=first_difference(cut[kind],touch[kind],lambda v:v[0]-offset)
    for key in ('active','tendon','applied'):
        changes[key+'Force']=first_difference([(r['ms'],r[key]) for r in cut['forces']],
                                              [(r['ms'],r[key]) for r in touch['forces']],
                                              lambda r:r[0]-(DT if key=='applied' else 0))
    changes['bodyState']=first_difference([(r['ms'],r['state']) for r in a['loads']],
                                          [(r['ms'],r['state']) for r in b['loads']],lambda r:r[0])
    changes['contactPoints']=first_difference([(r['ms'],r['points']) for r in a['loads']],
                                              [(r['ms'],r['points']) for r in b['loads']],lambda r:r[0])
    for name,t in changes.items():
        if t is not None:
            assert delivered is not None and t>=delivered-EPOCH,('Divergence before delivery',name,t)
    # Both cases have the same mechanics. A different pose without a
    # preceding difference in applied tension invalidates causal attribution.
    for key in ('bodyState','contactPoints'):
        if changes[key] is not None:
            assert changes['appliedForce'] is not None and changes[key]>changes['appliedForce']
    if changes['appliedForce'] is not None:
        assert changes['motorArrivals'] is not None and changes['motorArrivals']<=changes['appliedForce']
    if changes['motorArrivals'] is not None:
        assert changes['motorEmissions'] is not None
        assert abs(changes['motorArrivals']-changes['motorEmissions']-2.0625)<=1e-12
    for key in ('activeForce','tendonForce'):
        if changes[key] is not None:
            assert changes['motorArrivals'] is not None and changes[key]>=changes['motorArrivals']
    if changes['motorMembranes'] is not None:
        assert changes['reticularSpike'] is not None and changes['reticularSpike']<=changes['motorMembranes']
    if changes['motorEmissions'] is not None:
        assert changes['reticularSpike'] is not None and changes['reticularSpike']<=changes['motorEmissions']
    if changes['reticularSpike'] is not None:
        assert changes['spinalSpike'] is not None and changes['spinalSpike']<=changes['reticularSpike']
    return dict(firstMeasuredContactMs=b['firstMeasuredContactMs'],
                firstUsedLoadMs=None if first is None else first-EPOCH,
                matchedLoadUsed=used is not None,physicalEndMs=physical_end,
                spinalDeliveryObserved=delivered is not None,postPhysicalHorizonDeliveries=after_end,
                responseWindowMsRemaining=remaining,
                # Optimistic bound. Even instantaneous recruitment still needs
                # conduction and a subsequent physical step driven by tension.
                timeForAxonAndNextStep=remaining is not None and remaining>=2.0625+DT,
                firstSpinalArrivalMs=None if delivered is None else delivered-EPOCH,
                firstTargetDifferenceMs=first_target,peakTargetVoltageDifferenceMv=peak,
                touchSpikes=len(b['emitted']),touchDeliveries=len(b['received']),pending=b['pending'],
                learningUpdates=b['localUpdates'],weightsChanged=b['weightsChanged'],
                firstDifferenceMs=changes,motorCounts=[len(c['motorEmissions']) for c in (cut,touch)],
                motorSpikesChanged=changes['motorEmissions'] is not None,
                appliedTensionChanged=changes['appliedForce'] is not None,
                poseChanged=changes['bodyState'] is not None,standingQualified=False)


def save(path,value):
    with path.open('x',encoding='utf-8') as stream:
        json.dump(value,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')


def analyse(package,destination):
    if not __debug__:raise RuntimeError('Assertions required')
    mapping=read(package/'inputs/mapping.json')
    paths=sorted((r['path'] for r in mapping['paths'] if r['path']['MuscleId'] in ('tibant_l','tibant_r')),key=lambda p:p['MuscleId'])
    assert len(paths)==2 and sum(len(p['Anchors']) for p in paths)==8
    assert read(package/'inputs/otoliths.json')==selection()
    destination.mkdir()
    results={}
    sessions=set()
    for mode in ('plain','profile'):
        root=package/mode
        protocol=read(root/'protocol.json')
        overall=read(root/'result.json')
        assert protocol['protocol']==dict(version=VERSION,bodyIntervals=INTERVALS,cases=CASES)
        assert protocol['visible'] and protocol['sourcePacketSteps']==256
        assert not any(protocol[k] for k in ('prescribedNeuronalEvents','prescribedTendonForces','standingQualified'))
        assert overall['completed'] and overall['completedCases']==overall['expectedCases']==4
        assert overall['actualUnityExecuted'] and overall['originalActiveSensoryCellsPerCase']==12
        assert overall['distinctMotorCellsPerCase']==294 and overall['originalSlowUnitsPerMuscle']==147
        summary={}
        for spec in CASES:
            name=spec['name']
            assert read(root/name/'cost-settings.json')['profile']==(mode=='profile')
            if mode=='plain':
                assert not (root/name/'cost.jsonl').exists() and not any((root/name/'tendon-bridge').glob('cost-*.json'))
            print('RECONCILE',mode,name,flush=True)
            value=case(package,root,spec,paths,LIMITS)
            assert value['session'] not in sessions
            sessions.add(value['session'])
            save(destination/(mode+'-'+name+'.json'),value)
            summary[name]=value
        results[mode]=summary
    times=cost.analyse(package/'profile')
    differences={}
    for spec in CASES:
        name=spec['name']
        l,r=(results[mode][name]['evidence'] for mode in ('plain','profile'))
        assert l.keys()==r.keys()
        differences[name]=[k for k in l if l[k]!=r[k]]
    save(destination/'profile-differences.json',differences)
    assert not any(differences.values()),('Profiling changed recorded biology or mechanics',differences)
    effects={}
    for steps in (8192,16384):
        for mode in ('plain','profile'):
            key=mode+'-'+str(steps)
            effects[key]=effect(*(results[mode][arm+'-'+str(steps)]['evidence'] for arm in ('cut','touch')))
            print(key,json.dumps(effects[key]),flush=True)
        assert effects['plain-'+str(steps)]==effects['profile-'+str(steps)]
    plain={name:item['elapsedSeconds'] for name,item in results['plain'].items()}
    report=dict(complete=True,originalDeliveryReconciled=True,profileSignalsMatched=True,
                measuredSessions=len(sessions),effects=effects,plainElapsedSeconds=plain,profile=times,
                speedupMeasured=False,anatomicalCalibration=False,independentTrajectoryAccuracy=False,
                balanceQualified=False,standingQualified=False)
    save(destination/'result.json',report)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('package',type=Path)
    parser.add_argument('destination',type=Path)
    args=parser.parse_args()
    analyse(args.package.resolve(),args.destination.resolve())

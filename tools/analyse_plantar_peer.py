"""Check the original foot-to-spinal handoffs against the 22-interval managed protocol peer."""
import gzip
import hashlib
import json
import math


def unpack(frame):
    text=frame['CanonicalJson']
    assert hashlib.sha256(text.encode('utf-8')).hexdigest().upper()==frame['Sha256']
    return json.loads(text)


def analyse_peer(path,projection):
    assert __debug__
    prior=sources=None
    sent=[];actual=[];updates=[];crossings=[]
    count=0
    with gzip.open(path,'rt',encoding='utf-8') as file:
        for k,line in enumerate(file,1):
            frame=json.loads(line)
            assert frame['Sequence']==k and frame['IntervalComplete']
            row=unpack(frame)
            assert row['Version']=='native-plantar-spinal-feedback-v1'
            status=row['PlantarState']
            assert status['CompletedIntervals']==k and not status['Cut'] and status['Divisions']==4
            assert status['Failure'] is None and status['Sending'] is None
            assert len(status['Fibres'])==8 and all(f['CompletedSteps']==4*k and not f['Pending'] for f in status['Fibres'])
            foot=row['PlantarInterval'];held=foot['Held'];new=foot['Next']
            assert held['Load']['Step']==k and new['Load']['Step']==k+1
            if prior is not None:
                assert prior==held
            prior=new
            feedback=row['Feedback']
            assert feedback['CompletedIntervals']==k-1 and feedback['IntervalComplete']
            native=json.loads(feedback['NativeReplyJson'])
            body=feedback['PhysicalStep'];head=feedback['ObservedHead']
            assert body['Before']['PhysicsStep']==body['Effort']['StartStep']==k
            assert body['After']['LastAppliedEffortId']==body['Effort']['EffortId']
            assert head['PhysicsStep']==native['physicsStep']==body['After']['PhysicsStep']==k+1
            assert head['BodyStateSha256']==native['stateHash']==new['StateHash']
            assert head['ObservationsSha256']==native['observationsHash']==new['ObservationsHash']
            # This fixed peer has no keepalive. Prelude, bind, initial geometry
            # and resume consume commands 1..4. Each interval inspects the
            # starting pose, steps once, reads the new pose, then verifies
            # that same endpoint before closing the motor interval.
            assert held['CommandSequence']==(1 if k==1 else 4*k-2)
            assert new['CommandSequence']==4*k+2
            assert native['operation']=='inspect' and native['sequence']==new['CommandSequence']+2
            assert native['lastAppliedEffortId']==body['Effort']['EffortId'].replace('-','')
            for endpoint in (held,new):
                p=json.loads(endpoint['OriginalPointJson'])
                assert p['sequence']==endpoint['CommandSequence'] and p['physicsStep']==endpoint['Load']['Step']
                assert p['sessionId']==native['sessionId'] and p['stateHash']==endpoint['StateHash']
                assert p['observationsHash']==endpoint['ObservationsHash']
                assert [f['site'] for f in p['feet']]==['left_foot','right_foot']
                assert [len(f['pairs']) for f in p['feet']]==([1,0] if p['physicsStep']==1 else [0,0])
            start=held['Load']['AvailableAtMs'];end=new['Load']['AvailableAtMs']
            assert end==held['Load']['UntilMs']==head['NeuralMs']
            assert len(foot['Steps'])==32 and len(foot['Admissions'])==8
            cells=[p['Packet']['Source'] for p in foot['Admissions']]
            if sources is None:
                sources=cells
                assert len({c['CellId'] for c in cells})==8
                assert [(c['Plantar']['Side'],c['Plantar']['Region']) for c in cells]==[
                    (side,region) for side in ('Left','Right') for region in ('HeelMedial','HeelLateral','ForefootMedial','ForefootLateral')]
            assert sources==cells
            for i,adm in enumerate(foot['Admissions']):
                packet=adm['Packet'];receipt=adm['Receipt']
                assert packet['StartingStep']==4*(k-1) and packet['CompletedStep']==receipt['SourceCompletedStep']==4*k
                assert packet['StartMs']==start and packet['EndMs']==receipt['SourceCompletedMs']==end
                assert packet['Fingerprint']==receipt['PacketFingerprint']
                t=start
                for j,step in enumerate(foot['Steps'][i::8]):
                    assert step['StartingStep']==4*(k-1)+j and step['StartMs']==t<step['EndMs']<=end
                    assert step['Input']==held['Load']['Fields'][i]['Pascals']
                    assert all(math.isfinite(v) and v>=0 for v in step['Input'].values())
                    if k!=1 or i>=4:assert not any(step['Input'].values())
                    if step['Spike'] is not None:crossings.append((k,i,step['Spike']))
                    t=step['EndMs']
                assert t==end
                for e,d in zip(packet['Events'],receipt['Deliveries'],strict=True):
                    assert k==1 and i==0 and d['OriginalEventId']==e['MessageId']
                    assert d['SourceTimeMs']==e['CrossingTimeMs'] and start<d['SourceTimeMs']<=end
                    assert d['ScheduledArrivalMs']==d['SourceTimeMs']+2.5 and d['ProjectionId']==projection
                    sent.append(d)
            motor=unpack(feedback['MotorFrame'])
            assert motor['ClosedStep']['After']==body['After']
            for neuronal in motor['NeuronalFrames']:
                for transfer in unpack(neuronal)['Transfers']:
                    received=unpack(transfer['Original'])
                    if 'Plantar' not in received:continue
                    updates.extend(received['Plantar']['Learning'])
                    for delivery in received['ActualDeliveries']:
                        msg=json.loads(delivery['OriginalJson'])
                        if msg['ProjectionId']==projection:actual.append((delivery,msg))
            count=k
    assert count==22 and len(crossings)==len(sent)==len(actual)==len(updates)==1
    k,i,spike=crossings[0];d=sent[0];delivery,msg=actual[0];local=updates[0]
    assert k==1 and i==0 and spike['CellId']==sources[0]['CellId']
    assert spike['EventId']==d['OriginalEventId'] and spike['TimeMs']==d['SourceTimeMs']==msg['TimestampMs']
    assert msg['SourceNeuronId']==sources[0]['NeuronId'] and msg['SourceInstanceKey']==sources[0]['InstanceKey']
    assert not (msg['IsSyntheticBackground'] or msg['IsRightingCircuitSpike'] or msg['IsFeedback'])
    assert d['DeliveryId']==msg['MessageId']==delivery['OriginalMessageId']==local['MessageId']
    assert d['ContactId']==msg['SynapseId']==delivery['ReceivingContactId']==local['ContactId']
    assert d['TargetCell']==delivery['ActualTargetIndex']==local['Target']==8
    assert d['ScheduledArrivalMs']==delivery['ArrivalAtMs']==delivery['AppliedAtMs']==local['ProcessedMs']==local['ScheduledMs']
    before={s['ContactId']:s for s in local['Before']};after={s['ContactId']:s for s in local['After']}
    key=d['ContactId']
    assert before.keys()==after.keys() and after[key]['Updates']==before[key]['Updates']+1
    assert all(x==after[c] for c,x in before.items() if c!=key)
    print('22 closed intervals, 176 packets and one original delayed spinal contact reconciled on the prescribed peer.',flush=True)
    return dict(accountingPassed=True,intervals=count,packets=count*8,endingSteps=count*32,spikes=1,received=1,
                sourceTimeMs=d['SourceTimeMs'],arrivalMs=d['ScheduledArrivalMs'],originalContact=key,
                prescribedPeer=True,nativeUnity=False,standingQualified=False)

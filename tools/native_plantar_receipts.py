"""Audit a completed plantar record without advancing a neuron or replaying the body."""
from collections import Counter
from decimal import Decimal
import hashlib
import json
import math
import uuid

import plantar_transfer_study as skin
import native_evidence_text_archive as text

VERSION='native-plantar-spinal-feedback-v1'
EPOCH=1000
DT=4.999999888241291
INTERVALS=16


def identity(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def unique(items,key):
    indexed={item[key]:item for item in items}
    assert len(items)==len(indexed),('duplicate',key)
    return indexed


def packet_events(admission,events,source,start,stop,first,last,target,delay,projection):
    packet=admission['Packet']
    receipt=admission['Receipt']
    assert packet['Source']==source
    assert packet['StartingStep']==first and packet['CompletedStep']==receipt['SourceCompletedStep']==last
    assert packet['StartMs']==start and packet['EndMs']==receipt['SourceCompletedMs']==stop
    assert packet['Fingerprint']==receipt['PacketFingerprint']
    assert len(events)==len(packet['Events'])==len(receipt['Deliveries'])
    for spike,event,route in zip(events,packet['Events'],receipt['Deliveries'],strict=True):
        assert spike['EventId']==event['MessageId']==route['OriginalEventId']
        assert spike['CellId']==source['CellId']
        assert all(spike[k]==event[k] for k in ('Ordinal','CompletedStep','InitiatingClusterSize'))
        assert start<spike['TimeMs']==event['CrossingTimeMs']==route['SourceTimeMs']<=stop
        assert route['ScheduledArrivalMs']==route['SourceTimeMs']+delay
        assert route['TargetCell']==target and route['ProjectionId']==projection
        assert uuid.UUID(route['DeliveryId']).int and uuid.UUID(route['ContactId']).int


def actual_contact(source,route,delivery,update):
    message=text.loads(delivery['OriginalJson'])
    assert message['ProjectionId']==route['ProjectionId']==skin.PROJECTION
    assert message['SourceNeuronId']==source['NeuronId'] and message['SourceInstanceKey']==source['InstanceKey']
    assert route['SourceTimeMs']==message['TimestampMs'] and route['ScheduledArrivalMs']==message['TimestampMs']+skin.DELAY
    assert not (message['IsFeedback'] or message['IsSyntheticBackground'] or message['IsRightingCircuitSpike'])
    assert message['MessageId']==route['DeliveryId']==delivery['OriginalMessageId']==update['MessageId']
    syn=route['ContactId']
    assert syn==message['SynapseId']==delivery['ReceivingContactId']==update['ContactId']
    assert route['TargetCell']==delivery['ActualTargetIndex']==update['Target']
    assert route['ScheduledArrivalMs']==delivery['ArrivalAtMs']==delivery['AppliedAtMs']==update['ScheduledMs']==update['ProcessedMs']
    before=unique(update['Before'],'ContactId')
    after=unique(update['After'],'ContactId')
    assert before.keys()==after.keys() and syn in after
    assert all(before[k]==after[k] for k in before if k!=syn)
    assert after[syn]['Updates']==before[syn]['Updates']+1
    assert after[syn]['SourceNeuron']==source['NeuronId'] and not after[syn]['Synthetic']
    return before[syn]['Weight']!=after[syn]['Weight']


class Touch:
    def __init__(self,folder,condition,session):
        self.folder=folder
        self.config=cfg=text.loads((folder/'plantar-configuration.json').read_text(encoding='utf-8-sig'))
        self.cut=condition['name'].startswith('cut-')
        assert cfg['version']==VERSION and cfg['cut']==self.cut and not cfg['calibratedSkin']
        assert cfg['geometry']==dict(depthM=.002,insetM=.015)
        self.divisions={8192:32,16384:64}[condition['sensorySteps']]
        assert cfg['divisions']==self.divisions and len(cfg['inputs'])==8
        self.session=session
        self.sources=None
        self.contacts={}
        self.events=[]
        self.ordinals=Counter()
        self.spike_ids=set()
        self.scheduled={}
        self.pending={}
        self.received=[]
        self.weight_changes=0
        self.sent=[]
        self.accepted=[]
        self.targets=[]
        self.fibre_state=hashlib.sha256()
        self.loads=[]
        self.last=None
        self.steps=0
        self.first_input=None
        self.max_error=0.
        self.spinal_through=EPOCH+DT
        self.digests=set()
        self.ack=[text.loads(line) for line in (folder/'acknowledged.jsonl').read_text(encoding='utf-8-sig').splitlines()]
        assert len(self.ack)==INTERVALS+2
        points=folder/'tendon-bridge'
        assert {p.name for p in points.glob('plantar-*.json')}=={f'plantar-{k:06d}.json' for k in range(len(self.ack))}
        self.endpoint(cfg['baseline'],0,web=True)

    def endpoint(self,observation,step,web=False):
        # The two startup documents are Web JSON. The nested evidence uses
        # the original .NET property names with numeric field enums.
        def get(o,k):return o[k[0].lower()+k[1:] if web else k]
        saved=(self.folder/'tendon-bridge'/f'plantar-{step:06d}.json').read_text(encoding='utf-8-sig')
        assert get(observation,'OriginalPointJson')==saved
        raw=text.loads(saved)
        ack=self.ack[step]
        assert raw['sessionId']==ack['sessionId']==self.session
        assert raw['physicsStep']==ack['physicsStep']==step==len(self.loads)
        assert raw['stateHash']==ack['stateHash']==get(observation,'StateHash')
        assert raw['observationsHash']==ack['observationsHash']==get(observation,'ObservationsHash')
        assert raw['sequence']==get(observation,'CommandSequence')
        # A validated pose inspection can carry the endpoint. It cannot be
        # the original capture. Require the actual prelude/step command.
        sequence=raw['sequence']
        wire=self.folder/'tendon-bridge'
        path=wire/('hello.json' if step==0 else f'reply-{sequence:06d}.json')
        original=text.loads(path.read_text(encoding='utf-8-sig'))
        assert original['operation']==('hello' if step==0 else 'prelude' if step==1 else 'step')
        assert original['sequence']==sequence<=ack['sequence']
        for key in ('sessionId','physicsStep','stateHash','observationsHash'):
            assert original[key]==raw[key]
        load=get(observation,'Load')
        assert get(load,'Step')==step and get(load,'AvailableAtMs')==EPOCH+step*DT
        assert get(load,'UntilMs')==EPOCH+(step+1)*DT
        digest=get(load,'SourceDigest')
        assert digest not in self.digests and len(digest)==64
        self.digests.add(digest)
        points=json.loads(saved,parse_float=Decimal)
        assert len(points['feet'])==2
        expected=skin.pressure(points,DT,2,15)
        fields=get(load,'Fields')
        stresses=[]
        for i,(field,ref) in enumerate(zip(fields,expected,strict=True)):
            side,region=skin.FIELDS[i]
            assert get(field,'Field')==(dict(side=side,region=region) if web else dict(Side=i//4,Region=i%4))
            for site,value in ref.items():
                actual=get(get(field,'Pascals'),site)
                assert math.isfinite(actual) and actual>=0
                error=abs(actual-value)
                assert error<=skin.BOUNDS['stressPa']+skin.BOUNDS['relativeStress']*abs(value),(step,i,site,error)
                self.max_error=max(self.max_error,error)
                stresses.append(actual)
        assert len(stresses)==32
        self.loads.append(dict(step=step,ms=step*DT,peakPa=max(stresses),fields=identity(stresses),
                               points=identity(raw['feet']),state=raw['stateHash']))

    def record(self,outer,number):
        assert outer['Version']==VERSION
        state=outer['PlantarState']
        assert state['Fingerprint']==self.config['fingerprint'] and state['Cut']==self.cut
        assert state['Version']==VERSION and state['CompletedIntervals']==number
        assert state['Failure'] is state['Sending'] is state['Attempted'] is state['PartialNext'] is None
        assert state['PartialSteps']==state['Accepted']==[]
        part=outer['PlantarInterval']
        if number>self.steps:
            assert part is not None and number==self.steps+1
            if self.last is None:
                passive=text.loads((self.folder/'plantar-passive.json').read_text(encoding='utf-8-sig'))
                self.endpoint(passive,1,web=True)
                held=part['Held']
                assert held['OriginalPointJson']==passive['originalPointJson']
                assert held['CommandSequence']==passive['commandSequence']
                for key in ('StateHash','ObservationsHash'):
                    assert held[key]==passive[key[0].lower()+key[1:]]
                load=held['Load']
                assert load['Step']==1 and load['SourceDigest']==passive['load']['sourceDigest']
                for i,v in enumerate(load['Fields']):
                    assert v['Field']==dict(Side=i//4,Region=i%4)
                assert identity([v['Pascals'][k] for v in load['Fields'] for k in skin.SITES])==self.loads[1]['fields']
            else:
                assert part['Held']==self.last
            self.endpoint(part['Next'],number+1)
            self.interval(part,number)
            self.last=part['Next']
            self.steps=number
        else:assert part is None
        assert state['HeldStep']==number+1 and state['SourceDigest']==self.last['Load']['SourceDigest']
        assert state['Divisions']==self.divisions and state['TotalFibreSteps']==number*self.divisions*8
        for i,(row,source) in enumerate(zip(state['Fibres'],self.sources,strict=True)):
            assert row['CellId']==source['CellId'] and row['CompletedSteps']==number*self.divisions
            assert row['EventCount']==self.ordinals[i] and not row['Pending']

    def interval(self,part,number):
        load=part['Held']['Load']
        end=part['Next']['Load']['AvailableAtMs']
        start=load['AvailableAtMs']
        assert load['Step']==number and start==EPOCH+number*DT and end==load['UntilMs']==start+DT
        div=self.divisions
        admissions=part['Admissions']
        assert len(admissions)==8 and len(part['Steps'])==8*div
        sources=[a['Packet']['Source'] for a in admissions]
        if self.sources is None:
            assert len(unique(sources,'CellId'))==8
            for i,(declared,source) in enumerate(zip(self.config['inputs'],sources,strict=True)):
                expected={k[0].lower()+k[1:]:v for k,v in source.items()}
                expected['plantar']=dict(zip(('side','region'),skin.FIELDS[i],strict=True))
                assert declared['source']==expected
                route,=declared['routes']
                assert route==dict(projectionId=skin.PROJECTION,targetCell=8+i//2,
                    targetInstanceKey=SPINAL,
                    remainingDelayMs=skin.DELAY,releaseQuanta=1,reuptakeRate=8)
            self.sources=sources
        assert sources==self.sources
        for i,(a,source) in enumerate(zip(admissions,sources,strict=True)):
            side,region=skin.FIELDS[i]
            assert source['Plantar']==dict(Side=side,Region=region)
            assert uuid.UUID(source['SessionId']).hex==self.session
            assert source['EpochMs']==EPOCH+DT and source['StepMs']==DT/div
            stress=dict.fromkeys(skin.SITES,0) if self.cut else load['Fields'][i]['Pascals']
            if self.first_input is None and any(stress.values()):self.first_input=start
            events=[]
            for offset,step in enumerate(part['Steps'][i::8]):
                first=(number-1)*div+offset
                assert step['StartingStep']==first and step['Input']==stress
                assert step['StartMs']==start+offset*DT/div and step['EndMs']==start+(offset+1)*DT/div<=end
                assert 0<=step['RefractoryRemainingMs']<=1
                for site,node in zip(skin.SITES,step['Heminodes'],strict=True):
                    assert node['StressPa']==stress[site] and all(map(math.isfinite,node.values()))
                    assert 0<=node['VoltageMv']<=30 and node['CurrentPicoampsPerComplex']>=0
                self.fibre_state.update(bytes.fromhex(identity([i,first,step['Heminodes'],step['RefractoryRemainingMs']])))
                spike=step['Spike']
                if spike is None:continue
                assert not self.cut and self.first_input is not None
                self.ordinals[i]+=1
                assert spike['Ordinal']==self.ordinals[i] and spike['CompletedStep']==first+1
                assert step['StartMs']<spike['TimeMs']<=step['EndMs']
                assert spike['InitiatingClusterSize'] in (8,5,3,1)
                assert spike['EventId'] not in self.spike_ids
                self.spike_ids.add(spike['EventId'])
                events.append(spike)
                self.events.append((spike['TimeMs'],i,spike['Ordinal'],spike['InitiatingClusterSize']))
            packet_events(a,events,source,start,end,(number-1)*div,number*div,8+i//2,skin.DELAY,skin.PROJECTION)
            self.sent.append(a)
            for route in a['Receipt']['Deliveries']:
                key=route['DeliveryId']
                assert key not in self.scheduled
                assert self.contacts.setdefault(i,route['ContactId'])==route['ContactId']
                self.scheduled[key]=(i,route)
                self.pending[key]=route

    def receive(self,record):
        receipt=record['Plantar']
        self.accepted.extend(receipt['Admissions'])
        assert self.accepted==self.sent[:len(self.accepted)]
        updates=unique(receipt['Learning'],'MessageId')
        through=record['CompletedThroughMs']
        assert self.spinal_through<=through<=receipt['SafeThroughMs']
        for delivery in record['ActualDeliveries']:
            message=text.loads(delivery['OriginalJson'])
            if message['ProjectionId']!=skin.PROJECTION:continue
            key=delivery['OriginalMessageId']
            assert key in self.pending and key in updates
            i,route=self.scheduled[key]
            assert self.spinal_through<route['ScheduledArrivalMs']<=through
            self.weight_changes+=actual_contact(self.sources[i],route,delivery,updates.pop(key))
            self.received.append((delivery['AppliedAtMs'],i,delivery['ActualTargetIndex']))
            del self.pending[key]
        assert not updates and self.pending==unique(receipt['Waiting'],'DeliveryId')
        assert all(d['ScheduledArrivalMs']>through for d in self.pending.values())
        assert len(receipt['Targets'])==len(record['ReceiverStepJson'])
        for tick in receipt['Targets']:
            assert tick['Tick']==len(self.targets)+1 and tick['TimeMs']==EPOCH+DT+tick['Tick']*.125
            assert [t['Index'] for t in tick['Targets']]==[8,9,10,11]
            for c in tick['Targets']:
                assert all(math.isfinite(c[k]) for k in ('VoltageMv','Ampa','Nmda','NetSynapticCurrent'))
            self.targets.append(tick)
        assert len(self.targets)==record['CompletedTicks'] and through==EPOCH+DT+len(self.targets)*.125
        self.spinal_through=through

    def finish(self):
        assert self.steps==INTERVALS and len(self.loads)==INTERVALS+2
        assert len(self.sent)==INTERVALS*8 and self.sent==self.accepted
        assert len(set(self.contacts.values()))==len(self.contacts)
        assert len(self.events)==len(self.received)+len(self.pending)
        final=text.loads((self.folder/'plantar-final.json').read_text(encoding='utf-8-sig'))
        assert final['completedIntervals']==INTERVALS and final['failure'] is None
        assert final['sourceDigest']==self.last['Load']['SourceDigest'] and final['totalFibreSteps']==INTERVALS*8*self.divisions
        return dict(pressureErrorPa=self.max_error,loads=self.loads,firstAppliedInputMs=self.first_input,
                    fibreStateSha256=self.fibre_state.hexdigest(),
                    firstMeasuredContactMs=next((v['ms'] for v in self.loads if v['peakPa']>0),None),
                    emitted=sorted(self.events),received=sorted(self.received),pending=len(self.pending),
                    localUpdates=len(self.received),weightsChanged=self.weight_changes,
                    spinalThroughMs=self.spinal_through,targets=self.targets,packets=len(self.sent))


def spike_signature(event):
    # Each original message keeps its own ID inside a trial. New isolated
    # sessions can assign different message IDs to the same biological spike.
    assert uuid.UUID(event['MessageId']).int
    return {k:v for k,v in event.items() if k!='MessageId'}


NUCLEUS='isolated-native-feedback-nucleus'
SPINAL='isolated-plantar-spinal-'+NUCLEUS
RETICULAR=NUCLEUS+'-reticular'
POOL='isolated-native-feedback-motor-pool'


def projection_events(events,payload,projection):
    # Each of the four declared central tracts carries every original
    # event once. A count derived from the packet itself cannot prove this.
    rows=payload['Events']
    assert len(events)==len(rows),'Missing or extra event on a declared collateral'
    routed=[]
    for original,row in zip(events.values(),rows,strict=True):
        assert text.loads(row['OriginalEventJson'])==original
        value=text.loads(row['RoutedEventJson'])
        assert row['ProjectionId']==value['ProjectionId']==projection
        assert uuid.UUID(value['MessageId']).int and value['MessageId']!=original['MessageId']
        assert value['SourceInstanceKey']==payload['SourceInstance'] and not value['IsSyntheticBackground']
        # Routing assigns a fresh delivery identity and selects the tract
        # and anatomical destination. Cellular target and chemistry stay fixed.
        assert {**original,**{k:value[k] for k in ('MessageId','TargetStructure','ProjectionId')}}==value
        routed.append((value['MessageId'],row['RoutedEventJson']))
    return routed


class CentralRoutes:
    def __init__(self,catalog,*,nucleus=NUCLEUS,pool=POOL):
        self.spinal='isolated-plantar-spinal-'+nucleus
        self.reticular=nucleus+'-reticular'
        self.pool=pool
        self.projections={}
        for source,region,targets in (
                (nucleus,'VestibularNuclei',[(self.reticular,'ReticularFormation'),(self.spinal,'SpinalCordMotor')]),
                (self.spinal,'SpinalCordMotor',[(self.reticular,'ReticularFormation')]),
                (self.reticular,'ReticularFormation',[(self.spinal,'SpinalCordMotor'),(pool,'SpinalCordMotor')])):
            entry,=[e for e in catalog if e['source']==region]
            self.projections[source]={}
            for target,binding in targets:
                route,=[r for r in entry['connections'] if r['target']==binding]
                self.projections[source][target]=str(uuid.UUID(route['synapseId']))
        self.seen=set()
        self.pending={}
        self.received=[]
        self.enqueued=0
        self.progress={}

    def publish(self,source,events,frame,checked):
        packets=unique(frame['Packets'],'TargetInstance')
        assert packets.keys()==self.projections[source].keys()
        seq,tick=self.progress.get(source,(0,0))
        assert frame['Sequence']==seq+1 and frame['CompletedTick']>=tick
        self.progress[source]=frame['Sequence'],frame['CompletedTick']
        for target,packet in packets.items():
            payload=checked(packet)
            assert payload['SourceInstance']==source and payload['TargetInstance']==target
            assert payload['SourceFrameSha256']==packet['SourceFrameSha256']==frame['SourceFrameSha256']
            assert payload['SourceSequence']==packet['SourceSequence']==frame['Sequence']
            assert payload['StartingTick']==tick and payload['CompletedTick']==frame['CompletedTick']
            assert payload['CompletedThroughMs']==frame['CompletedThroughMs']
            assert packet['EventCount']==len(events)
            for key,raw in projection_events(events,payload,self.projections[source][target]):
                assert key not in self.seen
                self.seen.add(key)
                if target!=self.pool:
                    self.pending[target,key]=(raw,packet['Sha256'])
                    self.enqueued+=1

    def receive(self,record):
        target=record['SourceInstance']
        for row in record['ActualDeliveries']:
            event=text.loads(row['OriginalJson'])
            if event['ProjectionId']==skin.PROJECTION:
                assert target==self.spinal
                continue  # Checked separately at the original plantar synapse.
            key=row['OriginalMessageId']
            assert event['MessageId']==key and row['OriginalJson']==self.pending.pop((target,key))[0]
            assert event['TimestampMs']<=row['ArrivalAtMs']==row['AppliedAtMs']<=record['CompletedThroughMs']
            assert row['ActualTargetIndex']>=0 and uuid.UUID(row['ReceivingContactId']).int
            self.received.append((target,spike_signature(event),row['ArrivalAtMs'],
                                  row['ActualTargetIndex'],row['ReceivingContactId']))

    def finish(self,status):
        waiting=[]
        for role,target in (('Reticular',self.reticular),('Spinal',self.spinal)):
            receiver=status[role]
            retained=text.loads(receiver['RetainedEvidenceJson'])
            assert retained['SourceInstance']==target and not retained['DispatchingEvents']
            assert not receiver['Failure'] and not receiver['Pending']
            assert receiver['CompletedThroughMs']==retained['CompletedThroughMs']
            for item in retained['WaitingEvents']:
                event=text.loads(item['MessageJson'])
                assert self.pending.pop((target,event['MessageId']))==(item['MessageJson'],item['PacketSha256'])
                assert item['Arrival']>receiver['CompletedThroughMs']
                waiting.append((target,spike_signature(event),item['Arrival']))
        assert not self.pending and len(waiting)+len(self.received)==self.enqueued
        return dict(nonMotorRouted=self.enqueued,received=self.received,waiting=waiting)


class Pathway:
    def __init__(self,touch,owners,catalog):
        self.central=CentralRoutes(catalog)
        self.touch=touch
        self.owners=owners
        self.ticks=Counter()
        self.outgoing={k:[] for k in ('nucleus','spinal','reticular')}
        self.routes={}
        self.admitted=set()
        self.cells=Counter()
        self.membranes={}
        self.motor_targets=Counter()
        self.admitted_by_contact=Counter()
        self.owner_contact={}
        self.nucleus_pending={}
        self.vestibular_events=[]
        self.vestibular_received=[]
        self.originals=set()
        self.axons=Counter()
        self.latest={}

    def activity(self,name,record):
        events={}
        for raw in record['ReceiverStepJson']:
            step=text.loads(raw)
            self.ticks[name]+=1
            assert step['Ack']['Tick']==self.ticks[name]
            for event in step['OutboundSpikes']:
                key=event['MessageId']
                assert key not in self.originals
                self.originals.add(key)
                events[key]=event
                self.outgoing[name].append(spike_signature(event))
        return events

    def vestibular(self,frame,projection,checked):
        assert len(frame['Packets'])==len(frame['Admissions'])==4
        for packet,ack in zip(frame['Packets'],frame['Admissions'],strict=True):
            source=packet['Source']
            assert packet['Fingerprint']==ack['PacketFingerprint']
            assert packet['CompletedStep']==ack['SourceCompletedStep']==packet['StartingStep']+256
            assert packet['EndMs']==ack['SourceCompletedMs']
            for e,d in zip(packet['Events'],ack['Deliveries'],strict=True):
                assert d['OriginalEventId']==e['MessageId'] and d['SourceTimeMs']==e['CrossingTimeMs']
                assert d['ScheduledArrivalMs']==e['CrossingTimeMs']+.25
                key=d['DeliveryId']
                assert key not in self.originals
                self.originals.add(key)
                self.nucleus_pending[key]=d,source
                self.vestibular_events.append((source['CellId'],d['SourceTimeMs'],e['Ordinal']))
        for actual in frame['ActualDeliveries']:
            msg=text.loads(actual['OriginalJson'])
            d,src=self.nucleus_pending.pop(actual['OriginalMessageId'])
            assert msg['MessageId']==d['DeliveryId'] and msg['TimestampMs']==d['SourceTimeMs']
            assert msg['SourceNeuronId']==src['NeuronId'] and msg['ProjectionId']==d['ProjectionId']
            assert actual['AppliedAtMs']==d['ScheduledArrivalMs']==actual['ArrivalAtMs']
            assert actual['ReceivingContactId']==d['ContactId']==msg['SynapseId']
            assert actual['ActualTargetIndex']==d['TargetCell']
            self.vestibular_received.append((src['CellId'],actual['AppliedAtMs'],d['TargetCell']))
        assert all(d['ScheduledArrivalMs']>frame['ReceiverThroughMs'] for d,_ in self.nucleus_pending.values())
        self.central.publish(NUCLEUS,self.activity('nucleus',frame),projection,checked)
        assert frame['ReceiverTicks']==self.ticks['nucleus']
        assert projection['CompletedTick']==frame['ReceiverTicks']

    def recurrent(self,transfer,record,checked):
        spinal='Plantar' in record
        name='spinal' if spinal else 'reticular'
        assert record['Failure'] is None
        events=self.activity(name,record)
        assert record['SourceInstance']==(SPINAL if spinal else RETICULAR)
        self.central.receive(record)
        if spinal:self.touch.receive(record)
        source=transfer['Original']
        sent=transfer['Projection']
        assert self.ticks[name]==record['CompletedTicks']==source['CompletedTicks']==sent['CompletedTick']
        assert sent['CompletedThroughMs']==record['CompletedThroughMs']==source['CompletedThroughMs']
        assert sent['SourceFrameSha256']==source['Sha256']
        self.central.publish(record['SourceInstance'],events,sent,checked)
        receipts=unique(transfer['Receipts'],'TargetInstance')
        assert len(receipts)==len(sent['Packets'])==(1 if spinal else 2)
        for packet in sent['Packets']:
            target=packet['TargetInstance']
            ack=receipts.pop(target)
            payload=checked(packet)
            assert ack['SourceFrameSha256']==packet['SourceFrameSha256']==source['Sha256']
            assert ack['SourceSequence']==packet['SourceSequence']==sent['Sequence']
            assert ack['PacketSha256']==packet['Sha256'] and payload['TargetInstance']==target
            assert packet['EventCount']==ack['AcceptedEvents']==len(payload['Events'])
            assert payload['SourceInstance']==record['SourceInstance']
            if target==POOL:
                assert not spinal and packet['Sha256'] not in self.routes
                self.routes[packet['Sha256']]=packet

    def motor(self,captured,checked):
        assert captured['Failure'] is None and captured['OutputAttached']
        for admission in captured['Admissions']:
            packet=admission['Original']
            key=packet['Sha256']
            assert key not in self.admitted and packet==self.routes[key]
            self.admitted.add(key)
            payload=checked(packet)
            targets=Counter(text.loads(e['RoutedEventJson'])['TargetNeuronId'] for e in payload['Events'])
            contacts=unique(admission['Contacts'],'ContactId')
            assert len(contacts)==len(self.owners)
            self.motor_targets.update(targets)
            for contact in contacts.values():
                self.admitted_by_contact[contact['ContactId']]+=contact['Events']
            assert all(a['Sequence']==packet['SourceSequence'] and a['CompleteThroughSourceMs']==payload['CompletedThroughMs']
                       for a in contacts.values())
            assert sum(a['Events'] for a in contacts.values())==packet['EventCount']
            assert set(targets).issubset({b['Motor']['Neuron'] for b in self.owners.values()})
        for sample in captured['MotorSamples']:
            owner=sample['Instance']
            state=sample['State']
            cell=state['Cell']
            self.cells[owner]+=1
            tick=self.cells[owner]
            assert owner in self.owners and state['CompletedSamples']==tick
            assert not state['Faulted'] and not cell['Faulted']
            lane,=cell['InputLanes']
            assert self.owner_contact.setdefault(owner,lane['ContactId'])==lane['ContactId']
            assert lane['AdmittedEvents']==cell['AdmittedEvents'] and lane['DeliveredEvents']==cell['DeliveredEvents']
            assert cell['TimeMs']==EPOCH+DT+.125*tick
            assert all(map(math.isfinite,cell['MembraneState']))
            # The scheduler may interleave cells differently. Use each
            # motor identity once at its own original sample number.
            by_cell=self.membranes.setdefault(tick,{})
            assert owner not in by_cell
            by_cell[owner]=identity(cell['MembraneState'])

    def arrivals(self,step):
        for a in step['Arrivals']:
            contact=self.owners[a['SourceInstanceKey']]['Contact']
            assert contact['MotorUnitId']==a['MotorUnitId'] and contact['ContactId']==a['ContactId']
            self.axons[a['MotorUnitId']]+=1
            self.latest[a['MotorUnitId']]=a['MessageId']
        for muscle in step['Muscles'].values():
            for unit in muscle['Units']:
                key=unit['MotorUnitId']
                assert unit['Arrivals']==self.axons[key]
                if unit['Arrivals']:assert unit['LastMessageId']==self.latest[key]

    def finish(self,final,status):
        assert self.admitted==self.routes.keys() and self.admitted
        assert set(self.cells)==self.owners.keys() and len(set(self.cells.values()))==1
        assert all(row.keys()==self.owners.keys() for row in self.membranes.values())
        assert all(self.ticks[name]>0 for name in self.outgoing)
        contacts={value:key for key,value in self.owner_contact.items()}
        assert len(contacts)==len(self.owners) and set(contacts)==self.admitted_by_contact.keys()
        seen=set()
        received=0
        for state in final['motor']['cells']:
            lane,=state['cell']['inputLanes']
            key=lane['contactId']
            assert key not in seen
            seen.add(key)
            owner=contacts[key]
            assert state['completedSamples']==self.cells[owner]
            assert lane['admittedEvents']==self.admitted_by_contact[key]==self.motor_targets[self.owners[owner]['Motor']['Neuron']]
            assert 0<=lane['deliveredEvents']<=lane['admittedEvents']
            received+=lane['deliveredEvents']
        assert seen==contacts.keys()
        return dict(outgoing=self.outgoing,central=self.central.finish(status),
                    motorMembranes=[(EPOCH+DT+.125*k,identity(self.membranes[k]))
                    for k in sorted(self.membranes)],vestibularEvents=self.vestibular_events,
                    vestibularReceived=self.vestibular_received,vestibularPending=len(self.nucleus_pending),
                    descendingAdmitted=sum(self.motor_targets.values()),descendingDelivered=received,
                    receiverTicks=dict(self.ticks),motorPackets=len(self.admitted))

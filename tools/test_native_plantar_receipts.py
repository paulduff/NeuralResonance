"""Analytic controls for the native response reader. No model or live recordings."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_plantar_analysis import effect,first_difference
from native_plantar_receipts import DT,EPOCH,INTERVALS,actual_contact,packet_events,skin,unique
from native_plantar_receipts import CentralRoutes,projection_events,SPINAL,RETICULAR


def trial():
    loads=[dict(ms=k*DT,state='same',points='same',peakPa=100 if k else 0) for k in range(INTERVALS+2)]
    return dict(bindings='same',receiverTicks={'spinal':1},
        sole=dict(loads=loads,emitted=[],received=[],pending=0,firstAppliedInputMs=None,
                  firstMeasuredContactMs=DT,targets=[dict(Tick=1,TimeMs=1010,
                  Targets=[dict(Index=8,VoltageMv=-65)])],localUpdates=0,weightsChanged=0),
        outgoing=dict(nucleus=[],spinal=[],reticular=[]),motorMembranes=[(1011,'same')],
        motorEmissions=[],motorArrivals=[],
        forces=[dict(ms=k*DT,applied=0,active=0,tendon=0) for k in range(2,INTERVALS+2)])


class Attribution(unittest.TestCase):
    def setUp(self):
        self.a=trial()
        self.b=deepcopy(self.a)
        self.b['sole'].update(firstAppliedInputMs=EPOCH+DT,emitted=[(1006.,0,1,8)],
                              received=[(1008.5,0,8)],localUpdates=1)
        self.b['sole']['targets'][0]['Targets'][0]['VoltageMv']=-59.

    def changed(self):
        self.b['outgoing'].update(spinal=[dict(TimestampMs=1010)],reticular=[dict(TimestampMs=1011)])
        self.b['motorEmissions']=[(1012,'left',1)]
        self.b['motorArrivals']=[(14.0625,'unit',1)]
        self.b['forces'][1].update(active=1,tendon=.5)
        self.b['forces'][2].update(applied=.5)
        self.b['sole']['loads'][4]['state']='response'

    def test_local_response_and_common_motor_firing(self):
        self.a['motorEmissions']=[(1011.,'right',1)]
        self.b['motorEmissions']=deepcopy(self.a['motorEmissions'])
        result=effect(self.a,self.b)
        self.assertEqual(result['peakTargetVoltageDifferenceMv'],6.)
        self.assertIsNone(result['firstDifferenceMs']['motorEmissions'])
        self.assertTrue(result['spinalDeliveryObserved'] and result['timeForAxonAndNextStep'])
        self.assertFalse(result['motorSpikesChanged'])
        self.assertFalse(result['appliedTensionChanged'])

    def test_force_first_applied_in_following_interval(self):
        self.changed()
        result=effect(self.a,self.b)
        self.assertTrue(result['poseChanged'])
        self.assertEqual(result['firstDifferenceMs']['appliedForce'],3*DT)
        self.assertEqual(result['firstDifferenceMs']['bodyState'],4*DT)

    def test_pending_tail_is_distinct_from_delivery(self):
        self.b['sole'].update(received=[],pending=1,localUpdates=0,targets=deepcopy(self.a['sole']['targets']))
        result=effect(self.a,self.b)
        self.assertIsNone(result['firstSpinalArrivalMs'])
        self.assertIsNone(result['responseWindowMsRemaining'])
        self.assertEqual((result['pending'],result['touchDeliveries']),(1,0))

    def test_final_contact_cannot_be_used(self):
        for arm in (self.a,self.b):
            arm['sole']['firstMeasuredContactMs']=(INTERVALS+1)*DT
            for item in arm['sole']['loads'][:-1]:item['peakPa']=0
        self.b=deepcopy(self.a)
        result=effect(self.a,self.b)
        self.assertFalse(result['matchedLoadUsed'] or result['spinalDeliveryObserved'])
        self.assertIsNone(result['firstUsedLoadMs'])

    def test_different_first_stress_rejected(self):
        self.a['sole']['loads'][1]['peakPa']=101
        with self.assertRaises(AssertionError):effect(self.a,self.b)

    def test_delivery_too_late_for_next_pose(self):
        for time in (1084.,1085.25):
            self.b['sole'].update(received=[(time,0,8)],emitted=[(time-2.5,0,1,8)],
                                  targets=deepcopy(self.a['sole']['targets']))
            result=effect(self.a,self.b)
            self.assertTrue(result['spinalDeliveryObserved'])
            self.assertFalse(result['timeForAxonAndNextStep'])
            self.assertEqual(result['postPhysicalHorizonDeliveries'],int(time>1085))
            self.assertEqual(result['responseWindowMsRemaining'],max(0,(INTERVALS+1)*DT-(time-EPOCH)))

    def test_difference_before_touch_rejected(self):
        self.b['sole']['targets'][0]['TimeMs']=self.a['sole']['targets'][0]['TimeMs']=1007
        with self.assertRaises(AssertionError):effect(self.a,self.b)

    def test_applying_next_tension_early_rejected(self):
        self.changed()
        self.b['forces'][1]['applied']=.5
        with self.assertRaises(AssertionError):effect(self.a,self.b)

    def test_motor_arrival_without_source_rejected(self):
        self.changed()
        self.b['motorEmissions']=[]
        with self.assertRaises(AssertionError):effect(self.a,self.b)

    def test_false_difference_from_mechanics_rejected(self):
        self.b['sole']['loads'][-1]['state']='unrelated motion'
        with self.assertRaises(AssertionError):effect(self.a,self.b)

    def test_changed_axon_delay_rejected(self):
        self.changed()
        self.b['motorArrivals']=[(14.,'unit',1)]
        with self.assertRaises(AssertionError):effect(self.a,self.b)

    def test_different_bindings_rejected(self):
        self.b['bindings']='rewired'
        with self.assertRaises(AssertionError):effect(self.a,self.b)

    def test_missing_final_spike_at_either_side(self):
        for x,y in (([1,2],[1]),([1],[1,2])):
            self.assertEqual(first_difference(x,y,float),2)


class Contacts(unittest.TestCase):
    def setUp(self):
        self.source=dict(NeuronId='heel',InstanceKey='left',CellId='cell')
        key='12345678-4444-2bbb-7777-00000000000a'
        syn='12345678-4444-2bbb-7777-00000000000b'
        self.route=dict(DeliveryId=key,OriginalEventId='e',ContactId=syn,TargetCell=8,SourceTimeMs=1006.,
                        ScheduledArrivalMs=1008.5,ProjectionId=skin.PROJECTION)
        msg=dict(ProjectionId=skin.PROJECTION,SourceNeuronId='heel',SourceInstanceKey='left',TimestampMs=1006.,
                 IsFeedback=False,IsSyntheticBackground=False,IsRightingCircuitSpike=False,MessageId=key,SynapseId=syn)
        self.delivery=dict(OriginalJson=json.dumps(msg),OriginalMessageId=key,ActualTargetIndex=8,
                           ReceivingContactId=syn,ArrivalAtMs=1008.5,AppliedAtMs=1008.5)
        before=[dict(ContactId=syn,SourceNeuron='heel',Synthetic=False,Updates=0,Weight=1),dict(ContactId='other',Updates=2)]
        after=deepcopy(before)
        after[0].update(Updates=1,Weight=1.1)
        self.update=dict(MessageId=key,Target=8,ContactId=syn,ScheduledMs=1008.5,ProcessedMs=1008.5,Before=before,After=after)
        self.spike=dict(CellId='cell',EventId='e',TimeMs=1006.,Ordinal=1,CompletedStep=1,InitiatingClusterSize=3)
        event=dict(MessageId='e',CrossingTimeMs=1006.,Ordinal=1,CompletedStep=1,InitiatingClusterSize=3)
        packet=dict(Source=self.source,StartingStep=0,CompletedStep=2,StartMs=1005.,EndMs=1010.,Fingerprint='p',Events=[event])
        ack=dict(PacketFingerprint='p',SourceCompletedStep=2,SourceCompletedMs=1010.,Deliveries=[self.route])
        self.admission=dict(Packet=packet,Receipt=ack)

    def packet(self):
        packet_events(self.admission,[self.spike],self.source,1005.,1010.,0,2,8,2.5,skin.PROJECTION)

    def contact(self):return actual_contact(self.source,self.route,self.delivery,self.update)

    def test_preserves_one_update(self):
        self.packet()
        self.assertTrue(self.contact())

    def test_wrong_source_side(self):
        self.source['InstanceKey']='right'
        with self.assertRaises(AssertionError):self.contact()

    def test_extra_contact_update(self):
        self.update['After'][1]['Updates']+=1
        with self.assertRaises(AssertionError):self.contact()

    def test_duplicate_delivery_ids(self):
        with self.assertRaises(AssertionError):unique([self.route,self.route],'DeliveryId')

    def test_event_retimed_in_packet(self):
        self.spike['TimeMs']+=.01
        with self.assertRaises(AssertionError):self.packet()

    def test_contact_delayed_to_receiver_tick(self):
        self.delivery['AppliedAtMs']+=.125
        with self.assertRaises(AssertionError):self.contact()

    def test_changed_destination(self):
        self.route['TargetCell']=10
        with self.assertRaises(AssertionError):self.packet()


class Projection(unittest.TestCase):
    def setUp(self):
        self.route='7d6ddce9-0bfb-40bd-b5ca-cf8662fe44dd'
        self.event=dict(MessageId='03fb1d69-85ca-4ce2-bb23-85066c47dd71',TimestampMs=1006.,
            ProjectionId='source',SourceInstanceKey=SPINAL,TargetStructure=1,IsSyntheticBackground=False,
            SourceNeuronId='spinal-8',TargetNeuronId='reticular-17',VesicleQuanta=2.)
        self.delivery=dict(self.event,ProjectionId=self.route,TargetStructure=2,
                           MessageId='b04d6b0d-6042-4a35-8653-c2702d57f131')
        self.events={self.event['MessageId']:self.event}
        self.message=json.dumps(self.delivery)
        self.row=dict(OriginalEventJson=json.dumps(self.event),ProjectionId=self.route,RoutedEventJson=self.message)
        self.payload=dict(SourceInstance=SPINAL,Events=[self.row])

    def packet(self):
        return projection_events(self.events,self.payload,self.route)

    def test_original_and_routed_identity(self):
        self.assertEqual(self.packet(),[(self.delivery['MessageId'],self.message)])

    def test_branch_omits_original(self):
        self.payload['Events']=[]
        with self.assertRaises(AssertionError):self.packet()

    def test_matching_total_with_duplicate_rejected(self):
        second=dict(self.event,MessageId='d1380d9d-9c48-472b-af29-25d1039beaa9')
        self.events[second['MessageId']]=second
        self.payload['Events'].append(self.row)
        with self.assertRaises(AssertionError):self.packet()

    def test_changed_quanta_rejected(self):
        self.row['RoutedEventJson']=json.dumps(dict(self.delivery,VesicleQuanta=3.))
        with self.assertRaises(AssertionError):self.packet()

    def retained(self,arrival=None):
        def entry(name,destinations):
            return dict(source=name,connections=[dict(target=t,synapseId=self.route) for t in destinations])
        ledger=CentralRoutes([entry('VestibularNuclei',['SpinalCordMotor','ReticularFormation']),
            entry('ReticularFormation',['SpinalCordMotor']),entry('SpinalCordMotor',['ReticularFormation'])])
        packet=dict(self.payload,TargetInstance=RETICULAR,SourceSequence=1,SourceFrameSha256='frame',
                    Sha256='packet',StartingTick=0,CompletedTick=8,CompletedThroughMs=1006.,EventCount=1)
        ledger.publish(SPINAL,self.events,dict(Packets=[packet],SourceFrameSha256='frame',
                       Sequence=1,CompletedTick=8,CompletedThroughMs=1006.),lambda p:p)
        def status(name,waiting):
            record=dict(SourceInstance=name,WaitingEvents=waiting,DispatchingEvents=[],CompletedThroughMs=1007.)
            return dict(RetainedEvidenceJson=json.dumps(record),Failure=None,Pending=None,CompletedThroughMs=1007.)
        tail=[] if arrival is None else [dict(MessageJson=self.message,PacketSha256='packet',Arrival=arrival)]
        return ledger.finish(dict(Reticular=status(RETICULAR,tail),Spinal=status(SPINAL,[])))

    def test_retained_in_transit(self):
        result=self.retained(1008.)
        self.assertEqual(result['nonMotorRouted'],1)
        self.assertEqual(result['received'],[])
        self.assertEqual(result['waiting'][0][-1],1008.)

    def test_lost_or_overdue_in_transit_rejected(self):
        for when in (None,1007.):
            with self.assertRaises(AssertionError):self.retained(when)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    assert suite.countTestCases()==26
    result=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(suite)
    if not result.wasSuccessful() or result.testsRun!=26 or result.skipped:raise SystemExit(1)

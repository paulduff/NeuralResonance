"""Analytic saved-trajectory controls; no body or neuron is integrated."""
import importlib.util
import json
from pathlib import Path
import struct
import unittest

ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('refinement_analytic_target',ROOT/'tools/routed_refinement_analysis.py')
a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
class Controls(unittest.TestCase):
    def test_linear_coordinates(self):
        self.assertEqual(a.slope([1,2,-3],[2,0,1],.5),[2,-4,8])
    def test_quadratic_central_time(self):
        for h in (.5,.25,.125):
            t=2; self.assertEqual(a.slope([(t-h)**2],[(t+h)**2],2*h),[2*t])
    def test_cubic_central_error_refines(self):
        errors=[]
        for h in (.5,.25,.125):
            t=2; error=a.slope([(t-h)**3],[(t+h)**3],2*h)[0]-3*t*t
            self.assertEqual(error,h*h);errors.append(error)
        self.assertEqual(errors[1],errors[0]/4);self.assertEqual(errors[2],errors[1]/4)
    def test_invalid_elapsed_time_or_coordinates(self):
        for dt in (0,-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError):a.slope([0],[1],dt)
        for x,y in (([],[]),([0],[0,1]),([0],[float('inf')])):
            with self.assertRaises(ValueError):a.slope(x,y,1)
    def test_only_wall_clock_metadata_is_excluded(self):
        def value(time,force=4,sequence=8):return json.dumps(dict(physicsStep=8,
            bodyJson=json.dumps(dict(timestampMs=time,sequence=sequence,energy=5)),
            contactsJson=[json.dumps(dict(timestampMs=time+1,sequence=8,force=force))],skullJson=['unaltered']))
        self.assertEqual(a.observation_content(value(1)),a.observation_content(value(99)))
        self.assertNotEqual(a.observation_content(value(1)),a.observation_content(value(1,force=5)))
        self.assertNotEqual(a.observation_content(value(1)),a.observation_content(value(1,sequence=9)))
    def test_temporal_rows_retain_force_switch_samples(self):
        def bits(v):return struct.pack('>d',float(v)).hex().upper()
        samples=[]
        for i in range(5):
            t=i*.125
            samples.append(dict(step=i+2,path=dict(qBits=bits(t*t),nativeJointSpeedBits=bits(2*t),relativeSpeedBits=bits(2*t),
                lengthBits=bits(t*t),velocityBits=bits(2*t),points=[dict(id='insertion',positionBits=[bits(t*t),bits(0),bits(0)],velocityBits=[bits(2*t),bits(0),bits(0)])])))
        rows=a.temporal_rows(samples,.125,2)
        self.assertEqual([r['atForceSwitch'] for r in rows],[False,True,False])
        self.assertEqual([r['elapsedSeconds'] for r in rows],[.375,.5,.625])
        for row in rows:
            self.assertEqual(row['insertionCentralErrorMetersPerSecond'],0)
            self.assertEqual(row['coordinateCentralErrorRadiansPerSecond'],0)
            self.assertEqual(row['lengthCentralErrorMetersPerSecond'],0)

def controls(package):
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Controls);assert suite.countTestCases()==6
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    a.write(package/'refinement-controls.json',dict(testsRun=result.testsRun,passed=result.wasSuccessful(),modelsExecuted=False))
    if not result.wasSuccessful():raise RuntimeError('Refinement analytic controls failed.')

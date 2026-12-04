"""Audit a reported-completed coordinate study, without remapping or model execution."""
from collections import Counter
from datetime import datetime,timezone
from decimal import Decimal as D,localcontext
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=Path('D:/DNNE-build-work/hip-muscle-mapping-20261204-b2ee23')
REVISION='6751b7a4862eb032ed2d9b1bd7766d03ba9f870c'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    assert __debug__ and '--operator-reported-complete' in sys.argv
    out=ROOT/'artifacts'/(PACKAGE.name+'-review');backup=Path('D:/DNNE-desktop-runs/UnityWorld')/out.name
    assert not out.exists() and not backup.exists()
    c=module('hip_review_files',ROOT/'tools/review-olive-and-motor-20261109.py')
    archive=module('hip_review_archive',ROOT/'tools/review-spindle-root-and-causal-motor-20261113.py')
    proof=c.verify(PACKAGE,['test-binaries.json','probe-binaries.json'],REVISION,progress_every=1000)
    proof['verifiedGitFiles']=archive.source_archive(c,PACKAGE,REVISION)
    frozen=module('hip_review_frozen',PACKAGE/'source/tools/hip_muscle_study.py');frozen.preflight(PACKAGE)
    assert c.digest(PACKAGE/'managed-runtime-before.json')==c.digest(PACKAGE/'managed-runtime-after.json')
    def compare_saved(path,value):assert value==c.read(path)
    frozen.write=compare_saved;frozen.check_tests(PACKAGE)
    status=c.read(PACKAGE/'window-status.json');assert status['PassedTests']==44 and status['IndependentGeometryChecksPassed'] and not status['NativeUnityExecuted']
    fixtures=c.read(PACKAGE/'hip-input/binding-input.json');hip=c.read(PACKAGE/'hip-analysis.json');mapped=c.read(PACKAGE/'mapped-hip-paths.json')
    assert hip['completed'] and hip['passed'] and hip['muscles']==14 and hip['points']==30 and len(hip['rows'])==30
    assert hip['pointBoundMeters']=='1E-12' and hip['referenceBoundMeters']=='1E-60' and hip['referencePrecisions']==[80,110]
    assert hip['sourceSha256']==fixtures['sourceSha256'] and hip['bodyGeometrySha256']==fixtures['originalNativeGeometrySha256']
    assert hip['originalOrderAndSidePreserved'] and not any(hip[k] for k in ('wrappedPathsImported','muscleDynamicsImported','nativeBodyExecuted','anatomicalFitQualified','standingQualified'))
    originals={m['name']:(s,m) for s in fixtures['sides'] for m in s['muscles']}
    assert len(mapped['paths'])==14 and not mapped['runtimeSelected'] and not mapped['anatomyQualified']
    fingerprint=module('hip_saved_path_hash',PACKAGE/'source/tools/muscle_frame_reference.py').path_digest
    seen=set()
    for row in mapped['paths']:
        path=row['Path'];name=path['MuscleId'];assert name not in seen;seen.add(name);side,original=originals[name]
        assert row['Side']==side['side'] and path['BodyGeometryFingerprint']==fixtures['originalNativeGeometrySha256']
        assert fingerprint(dict(path,Version='fixed-anchor-musculotendon-polyline-v1'))==path['Fingerprint']
        assert path['Provenance']==row['Maps']['Fingerprint']
        for p,a in zip(original['points'],path['Anchors'],strict=True):
            assert p['name']==a['AttachmentId']
            expected='pelvis' if p['parentFrame']=='/bodyset/pelvis' else side['nativeThighGeometry']['id']
            assert a['BodyId']==expected
    assert seen==set(originals)
    lower=c.read(PACKAGE/'frame-analysis.json');assert lower['passed'] and lower['muscles']==10 and lower['points']==44
    old=c.read(ROOT/'artifacts/muscle-frames-20261123-581e1f-review/mapped-lower-leg-paths.json')
    assert c.read(PACKAGE/'mapped-lower-leg-paths.json')==old,'Existing lower-leg mapped evidence changed.'
    for analysis in (hip,lower):
        for row in analysis['rows']:
            assert row['passed'] and D(row['maximumCoordinateErrorMeters'])<=D('1e-12') and D(row['referenceAgreementMeters'])<=D('1e-60')
            with localcontext() as context:
                context.prec=110
                actual=max(abs(D.from_float(v)-D(r)) for v,r in zip(row['candidateMeters'],row['reference110Meters'],strict=True))
                assert actual==D(row['maximumCoordinateErrorMeters']) if analysis is hip else actual<=D('1e-12')
    result=dict(reviewedUtc=datetime.now(timezone.utc).isoformat(),operatorReportedCompletion=True,package=str(PACKAGE),revision=REVISION,preservation=proof,
        passedTests=44,hipMuscles=14,hipPoints=30,lowerLegMuscles=10,lowerLegPoints=44,fixedHipMappingArithmeticPassed=True,
        originalLowerLegMappingExact=True,originalPathOrderAndSidePreserved=True,
        maximumHipCoordinateErrorMeters=str(max(D(r['maximumCoordinateErrorMeters']) for r in hip['rows'])),
        maximumLowerLegCoordinateErrorMeters=str(max(D(r['maximumCoordinateErrorMeters']) for r in lower['rows'])),
        originalBoundsUnchanged=True,newModelsExecuted=False,newTestsExecuted=False,referencesRecomputed=False,
        nativeHipForceDeliveryQualified=False,anatomicalFitQualified=False,neuronalRecruitmentQualified=False,standingQualified=False)
    out.mkdir();(out/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    names=['analysis.json','hip-analysis.json','mapped-hip-paths.json','frame-analysis.json','mapped-lower-leg-paths.json','window-status.json']
    for name in names:shutil.copyfile(PACKAGE/name,out/name)
    backup.mkdir();entries=[]
    for p in sorted(out.iterdir()):
        target=backup/p.name;shutil.copyfile(p,target);assert c.digest(p)==c.digest(target)
        entries.append(dict(Path=p.name,Bytes=p.stat().st_size,Sha256=c.digest(p),LogByteSnapshot=False))
    text=json.dumps(dict(CapturedUtc=datetime.now(timezone.utc).isoformat(),Source=str(out),Destination=str(backup),Files=entries),indent=2)+'\n'
    for directory in (out,backup):(directory/'backup-manifest.json').write_text(text,encoding='utf-8')
    print(json.dumps(dict(preservation=proof,passedTests=44,hipPoints=30,oldLowerLegMappingExact=True,
        maximumHipCoordinateErrorMeters=result['maximumHipCoordinateErrorMeters'],reviewFiles=len(entries),reviewBackup=str(backup))),flush=True)
if __name__=='__main__':main()

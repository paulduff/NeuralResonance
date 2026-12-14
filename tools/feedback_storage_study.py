"""Verify lossless storage against all 388 original feedback texts, without model integration."""
import argparse
from datetime import datetime,timezone
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import native_avatar_tendon_study as h
import native_feedback_reanalysis as original
import native_feedback_signal as signal
import feedback_blocks as blocks
import native_evidence_text_archive as legacy
from plantar_observation_study import archive_source

BASE='78feb087ff6cc0b7d764e13b0d03c32d8ae30391'
FILES=["tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj","tools/NativeMotorBridgeProbe/NativeActiveFeedbackStudy.cs","tools/NativeMotorBridgeProbe/NativeEvidenceTextArchive.cs","tools/NativeMotorBridgeProbe/NativeFeedbackArchiveStudy.cs","tools/NativeMotorBridgeProbe/NativeFeedbackBlockStore.cs","tools/NativeMotorBridgeProbe/Program.cs"]
SCOPES=['Structures','ControlProgram','Protocol','Shared.Contracts','src','tests','UnityWorld','connectivity','tools/NativeMotorBridgeProbe']
EXPECTED={'sensory-8192':(130,17420628518),'sensory-16384':(258,33412731871)}

def dependencies():
    return dict(python=h.python_runtime(),compression=zlib.ZLIB_RUNTIME_VERSION,
                libraries={str(m.__file__):h.digest(m.__file__) for m in (zlib,gzip) if getattr(m,'__file__',None)})

def prepare():
    assert not h.git('status','--porcelain')
    revision=h.git('rev-parse','HEAD')
    assert revision==h.git('rev-parse','origin/main')
    changed=h.git('diff','--name-only',BASE,revision,'--',*SCOPES).splitlines()
    assert sorted(changed)==FILES,changed
    proof=original.critical_original()
    assert proof['originalManifestSha256']==signal.CAPTURE
    signal.prerequisite(original.ORIGINAL)
    name='feedback-storage-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=original.ORIGINAL.parent/name
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/name
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    archive_source(pkg,revision)
    subprocess.run(['git','archive','--format=zip','--output='+str(pkg/'original-reference-source.zip'),
                    original.ORIGINAL_REVISION],cwd=ROOT,check=True)
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    h.write(pkg/'original-review.json',proof)
    dotnet=Path(shutil.which('dotnet'))
    h.write(pkg/'configuration.json',dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,
        OriginalCapture=str(original.ORIGINAL),OriginalManifestSha256=signal.CAPTURE,
        StorageOnly=True,NoLiveMonitoring=True,ExpectedLargeTexts=388,ExpectedUtf8Bytes=sum(v[1] for v in EXPECTED.values()),
        BackupDestination=str(backup),PythonExecutable=sys.executable,PythonExecutableSha256=h.digest(sys.executable),
        PythonRuntime=dependencies(),DotnetExecutable=str(dotnet),DotnetExecutableSha256=h.digest(dotnet),
        PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=h.digest(p)) for p in sorted(pkg.rglob('*')) if p.is_file()]))
    preflight(pkg)
    print(pkg,flush=True)


def preflight(pkg):
    c=h.read(pkg/'configuration.json')
    assert c['StorageOnly'] and c['NoLiveMonitoring'] and c['ExpectedLargeTexts']==388
    assert c['BaseRevision']==BASE and sorted(c['ChangedFiles'])==FILES
    assert c['ExpectedUtf8Bytes']==sum(v[1] for v in EXPECTED.values())
    assert c['OriginalCapture']==str(original.ORIGINAL) and c['OriginalManifestSha256']==signal.CAPTURE
    for f in c['PackageFiles']:assert h.digest(pkg/f['Path'])==f['Sha256'],f['Path']
    for key in ('Dotnet','Python'):assert h.digest(c[key+'Executable'])==c[key+'ExecutableSha256']
    assert c['PythonRuntime']==dependencies()
    assert original.critical_original()==h.read(pkg/'original-review.json')
    signal.prerequisite(original.ORIGINAL)
    print('Frozen storage sources, original failed capture and completed accounting identities preserved. No model executed.',flush=True)


def controls(pkg):
    folder=pkg/'packed/controls'
    reader=blocks.Reader(folder)
    rows=list(reader.rows(folder/'records.jsonl'))
    edge='x'*legacy.LIMIT
    big='z'*524287+'\U0001F9E0'+'z'*524288+'\r\n\u03b1\0'
    assert rows==['',edge,edge+'!',big,big,'shift'+big]
    meta=reader.verify_all()
    assert len(reader.entries)==3
    raw=(folder/'records.jsonl').read_text(encoding='utf-8').splitlines()
    assert isinstance(legacy.loads(raw[1]),str) and legacy.loads(raw[3])==legacy.loads(raw[4])
    def reject(action):
        try:action()
        except ValueError:return
        raise AssertionError('Corruption accepted')
    with tempfile.TemporaryDirectory(dir=pkg) as temp:
        copy=Path(temp)/'text-evidence'
        shutil.copytree(folder/'text-evidence',copy)
        def check():blocks.Reader(temp).verify_all()
        pack=copy/'blocks.bin'
        source=pack.read_bytes()
        for data in (b'INVALID!'+source[8:],source[:-1],source+b'\x00',
                     source[:-1]+bytes([source[-1]^1]),source+source[8:]):
            pack.write_bytes(data)
            reject(check)
        pack.write_bytes(source)
        recipe=copy/(legacy.loads(raw[3])['sha256']+'.blocks')
        order=recipe.read_bytes()
        assert len(order)>=64
        offset=next(j for j in range(32,len(order),32) if order[j:j+32]!=order[:32])
        swapped=order[offset:offset+32]+order[32:offset]+order[:32]+order[offset+32:]
        for data in (order[32:],bytes(32)+order[32:],swapped,order[:-1]):
            recipe.write_bytes(data)
            reject(check)
        recipe.write_bytes(order)
        index=copy/'index.jsonl'
        first=index.read_text(encoding='utf-8').splitlines()[0]
        with index.open('a',encoding='utf-8') as stream:stream.write(first+'\n')
        reject(check)
    h.write(pkg/'controls.json',dict(exactStrings=6,corruptionsRejected=10,**meta))
    print('Six boundary and Unicode records recovered. Ten damaged copies rejected.',flush=True)

def compare(pkg):
    assert h.read(pkg/'controls.json')['corruptionsRejected']==10
    results=[]
    for name,(count,total) in EXPECTED.items():
        prior=original.ORIGINAL/'native'/name
        current=pkg/'packed'/name
        reader=blocks.Reader(current)
        old=legacy.Reader(prior)
        assert old.entries.keys()==reader.entries.keys() and len(old.entries)==count
        assert all(all(reader.entries[key][field]==entry[field] for field in ('sha256','utf16CodeUnits','utf8Bytes'))
                   for key,entry in old.entries.items())
        with (current/'records.jsonl').open(encoding='utf-8') as handle:
            for i,(line,key) in enumerate(zip(handle,old.entries,strict=True),1):
                item=legacy.loads(line)
                assert item['sha256']==key
                restored=reader.inflate(item)
                # Compare bytes, including any JSON whitespace and original escaping.
                with gzip.open(prior/old.entries[key]['path'],'rb') as before:
                    for start in range(0,len(restored),1048576):
                        piece=restored[start:start+1048576].encode('utf-8')
                        assert before.read(len(piece))==piece,(name,i,start)
                    assert before.read(1)==b''
                del restored
                if i==1 or i%8==0 or i==count:print('VERIFY EXACT BYTES',name,i,'/',count,flush=True)
        proof=reader.verify_all()
        assert proof['originalUtf8Bytes']==total and proof['exactTextBlobs']==count
        bytes_before=sum(p.stat().st_size for p in (prior/'text-evidence').iterdir())
        results.append(dict(name=name,previousBytes=bytes_before,ratio=proof['packedBytes']/bytes_before,**proof))
        print(name,'old and new archive bytes',bytes_before,proof['packedBytes'],flush=True)
    old=sum(r['previousBytes'] for r in results)
    new=sum(r['packedBytes'] for r in results)
    # Four conditions per resolution over two recording modes, twice as many
    # intervals and twice as many sensory packets = 16x the old two cases.
    # Different firing, contact and history sizes can change the actual footprint.
    result=dict(complete=True,exactBytes=True,largeRecords=sum(r['exactTextBlobs'] for r in results),
        originalUtf8Bytes=sum(r['originalUtf8Bytes'] for r in results),cases=results,
        previousBytes=old,packedBytes=new,storageReduced=new<old,relativeSize=new/old,
        scenarioBytesAtOldPackedBytesPerPacketWithBackup=32*new,
        capacityGuaranteed=False,modelsExecuted=False,performanceQualified=False,standingQualified=False)
    h.write(pkg/'storage.json',result)
    print('Every original large text reconstructed byte for byte. Storage ratio',new/old,flush=True)
    print('This measures recording space only. No live body, neurons or speed claim.',flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('stage')
    parser.add_argument('package',nargs='?',type=Path)
    a=parser.parse_args()
    if a.stage=='prepare':prepare()
    else:
        dict(preflight=preflight,controls=controls,compare=compare,
             **{'verify-before':original.verify_originals,'verify-after':lambda p:original.verify_originals(p,True)})[a.stage](a.package.resolve())

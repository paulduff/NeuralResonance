"""Independent readback and rejection controls for the C# archive captures."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile

def check(package):
    path=Path(__file__).with_name('native_evidence_text_archive.py')
    spec=importlib.util.spec_from_file_location('archive_controls_reader',path);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    root=package/'text-archive-evidence';names={'small','threshold','nested','original-size','existing','invalid'}
    assert {p.name for p in root.iterdir()}==names
    reports=[]
    for name in sorted(names):
        reader=a.Reader(root/name)
        if name=='invalid':
            assert not (root/name/'record.json').exists() and not reader.entries
        else:
            row=reader.read(root/name/'record.json')
            if name=='small':assert row==dict(text='quotes" slash\\ newline\n null\0 Ω 🧠',null=None,names=['a','b'],map={'quoted"key':'value'})
            elif name=='threshold':assert row==dict(inline='x'*a.LIMIT,archived='x'*a.LIMIT+'y')
            elif name=='nested':
                text='z'*a.LIMIT+'🧠\n"\\Ω'
                assert row==dict(sha256=a.hashlib.sha256(text.encode()).hexdigest().upper(),canonicalJson=text,nested=dict(original=text))
            elif name=='original-size':assert row==dict(canonicalJson='x'*197_008_951+'Ω🧠\n"\\')
            elif name=='existing':assert row==dict(text='x'*(a.LIMIT+1))
            del row
        reports.append(dict(name=name,**reader.verify_all()))
    reader=a.Reader(root/'threshold');reference=json.loads((root/'threshold/record.json').read_text())['archived'];negative=[]
    def rejected(name,action):
        try:action()
        except (ValueError,OSError,EOFError,UnicodeError):negative.append(name)
        else:raise AssertionError('Expected archive rejection: '+name)
    for name,key,value in [('traversal','path','../outside'),('hash','sha256','A'*64),('bytes','utf8Bytes',reference['utf8Bytes']+1),
        ('characters','utf16CodeUnits',reference['utf16CodeUnits']+1),('marker','$nativeEvidenceText',True),('extra','unexpected',1)]:
        changed=dict(reference);changed[key]=value;rejected(name,lambda:reader.inflate(changed))
    with tempfile.TemporaryDirectory(prefix='native-text-controls-',dir=package) as tmp:
        target=Path(tmp);shutil.copytree(root/'threshold/text-evidence',target/'text-evidence')
        corrupted=a.Reader(target);blob=target/reference['path'];blob.write_bytes(b'not gzip')
        rejected('corrupt-blob',lambda:corrupted.inflate(reference));blob.unlink()
        rejected('missing-blob',lambda:a.Reader(target))
    assert len(negative)==8
    result=dict(completed=True,nativeCaptureControls=6,independentRejections=negative,exactReadback=reports,
        originalFailureLengthExceeded=True,originalCanonicalStringsUnchanged=True,modelsExecuted=False,neuronalStateLoaded=False)
    with (package/'text-archive-analysis.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print('Six native archive controls read back exactly, including 197,008,951 characters plus Unicode; eight corrupt-reference/blob cases rejected. No neuronal integration.',flush=True)
    return result

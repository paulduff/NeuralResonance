"""Frozen editor checks, no live service or Unity project."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import plantar_point_study as point

h=point.h
BASE='bc373ba3d86ace750623ff0745761a7b5ca8d08d'
FILES=[
    "src/NRE.BlazorEditor/Components/App.razor",
    "src/NRE.BlazorEditor/Components/Pages/Editor.razor",
    "src/NRE.BlazorEditor/Services/WorldStateReader.cs",
    "src/NRE.BlazorEditor/wwwroot/app.css",
    "src/NRE.BlazorEditor/wwwroot/js/world-editor.js",
    "src/NRE.WorldSim/HeadlessWorldRuntime.cs",
    "src/NRE.WorldSim/WorldSimulationSnapshot.cs",
    "tests/NeuralResonanceEngine.DNNE.Tests/BlazorEditorHostTests.cs",
    "tests/NeuralResonanceEngine.DNNE.Tests/WorldSupportTests.cs"
]
COUNTS=dict(BlazorEditorHostTests=12,WorldSupportTests=3,ExternalWorldLeaseTests=2)
RENDERER=['estimates and balance','zero and small positive','missing region','host rejected sum',
    'invalid numbers','missing articulation','paused sample then reset','old or stale source',
    'Unity handoff','offline and recovery','superseded response and error','disposed renderer']

def inventory():return point.inventory(COUNTS)

def prepare():
    assert not h.git('status','--porcelain')
    revision=h.git('rev-parse','HEAD')
    assert revision==h.git('rev-parse','origin/main')
    changed=h.git('diff','--name-only',BASE,revision,'--','src','Shared.Contracts','tests','Structures','Protocol','ControlProgram').splitlines()
    assert sorted(changed)==FILES,changed
    methods=inventory()
    key='editor-support-'+datetime.now(timezone.utc).strftime('%Y%m%d')+'-'+uuid.uuid4().hex[:6]
    pkg=Path('D:/DNNE-build-work')/key
    backup=Path('D:/DNNE-desktop-runs/UnityWorld')/key
    assert not pkg.exists() and not backup.exists()
    pkg.mkdir()
    point.paired.archive_source(pkg,revision)
    shutil.copyfile(pkg/'source/tools/backup-unity-run.ps1',pkg/'backup-run.ps1')
    cfg=dict(Revision=revision,BaseRevision=BASE,ChangedFiles=changed,BackupDestination=str(backup),
        NoLiveMonitoring=True,EditorSupportStudy=True,PlantarPointStudy=False,PlacementStudy=False,
        ExpectedTestCases=sum(COUNTS.values()),ExpectedTestMethods=methods,ExpectedRendererCases=len(RENDERER),
        RendererChecks=RENDERER,TestFilter='|'.join('FullyQualifiedName~'+name for name in COUNTS),
        PythonRuntime=h.python_runtime(),PackageFiles=[dict(Path=p.relative_to(pkg).as_posix(),Sha256=h.digest(p))
        for p in sorted(pkg.rglob('*')) if p.is_file()])
    for key,path in [('Python',sys.executable),('Dotnet',shutil.which('dotnet')),('Node',shutil.which('node'))]:
        cfg[key+'Executable']=path
        cfg[key+'ExecutableSha256']=h.digest(Path(path))
    h.write(pkg/'configuration.json',cfg)
    preflight(pkg)
    print(pkg,flush=True)

def preflight(pkg):
    cfg=h.read(pkg/'configuration.json')
    assert cfg['EditorSupportStudy'] and cfg['NoLiveMonitoring'] and not cfg['PlantarPointStudy']
    assert cfg['BaseRevision']==BASE and sorted(cfg['ChangedFiles'])==FILES
    assert cfg['ExpectedTestCases']==17 and cfg['ExpectedTestMethods']==inventory()
    assert cfg['ExpectedRendererCases']==len(RENDERER)==12 and cfg['RendererChecks']==RENDERER
    assert cfg['PythonRuntime']==h.python_runtime()
    for row in cfg['PackageFiles']:assert h.digest(pkg/row['Path'])==row['Sha256'],row['Path']
    for key in ('Python','Node','Dotnet'):assert h.digest(Path(cfg[key+'Executable']))==cfg[key+'ExecutableSha256']
    print('Editor sources and dependencies verified. No model or test executed by preflight.',flush=True)

def renderer(pkg):
    lines=(pkg/'editor.log').read_text(encoding='utf8').splitlines()
    report=json.loads(lines[-1])
    assert report==dict(passed=RENDERER,liveWorld=False,browserLayoutTested=False)
    assert [line[5:] for line in lines if line.startswith('PASS ')]==RENDERER
    h.write(pkg/'editor-display.json',report)
    print('All 12 editor display cases passed using the polling module and a local DOM fixture.',flush=True)

if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('package',nargs='?',type=Path);a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:{'preflight':preflight,'runtime':point.v.epoch.runtime,'check-renderer':renderer,
          'check-tests':point.paired.check_tests}[a.stage](a.package.resolve())

import importlib.util,os,subprocess,sys,json
from pathlib import Path
import pytest
@pytest.mark.skipif(importlib.util.find_spec('PySide6') is None, reason='PySide6 not installed; Windows build script requires this smoke test')
def test_native_qml(tmp_path):
    marker=tmp_path/'qml.json';root=Path(__file__).resolve().parents[1]
    r=subprocess.run([sys.executable,str(root/'main.py'),'--self-test-output',str(marker)],cwd=root,timeout=60,capture_output=True,text=True)
    assert r.returncode==0, r.stdout+r.stderr
    assert json.loads(marker.read_text(encoding='utf-8'))['qml_loaded'] is True

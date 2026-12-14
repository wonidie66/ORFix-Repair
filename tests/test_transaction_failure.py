from engine import transaction as tx
import pytest

def test_failed_second_write_restores_first(tmp_path,monkeypatch):
    a=tmp_path/'a.ini';b=tmp_path/'b.buf';a.write_bytes(b'old-a');b.write_bytes(b'old-b');original=tx.atomic
    def injected(p,data):
        if p==b and data==b'new-b':raise OSError('simulated write failure')
        return original(p,data)
    monkeypatch.setattr(tx,'atomic',injected)
    with pytest.raises(OSError):tx.commit(tmp_path,[(a,b'old-a',b'new-a'),(b,b'old-b',b'new-b')],tx.stamp())
    assert a.read_bytes()==b'old-a' and b.read_bytes()==b'old-b'

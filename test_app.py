import db
from app import app

def test_flow(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB", str(tmp_path / "t.db"))
    w = app.test_client()
    w.post("/drug", data=dict(barcode="890", name="Paracetamol", reorder="10"))
    for b, e, q in [("LATE", "2099-01-01", "20"), ("SOON", "2098-01-01", "5")]:
        w.post("/receive", data=dict(barcode="890", batch=b, expiry=e, qty=q, party="D1"))
    w.post("/dispatch", data=dict(barcode="890", qty="8", party="P1"))
    c = db.connect()
    assert dict(c.execute("SELECT batch_no,qty FROM batches").fetchall()) == {"LATE": 17, "SOON": 0}
    w.post("/dispatch", data=dict(barcode="890", qty="99", party="P1"))
    assert c.execute("SELECT SUM(qty) FROM batches").fetchone()[0] == 17
    assert b"Paracetamol" in w.get("/?barcode=890").data

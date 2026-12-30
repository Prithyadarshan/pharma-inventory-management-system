import sqlite3
from datetime import date, timedelta

DB = "inventory.db"
SCHEMA = """
CREATE TABLE IF NOT EXISTS drugs(barcode TEXT PRIMARY KEY, name TEXT NOT NULL, reorder_level INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS batches(id INTEGER PRIMARY KEY, barcode TEXT REFERENCES drugs, batch_no TEXT,
  expiry TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty>=0), UNIQUE(barcode,batch_no));
CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY, ts TEXT DEFAULT CURRENT_TIMESTAMP,
  batch_id INTEGER REFERENCES batches, kind TEXT, qty INTEGER, party TEXT);
"""

def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c

def add_drug(c, barcode, name, reorder):
    if not barcode or not name or reorder < 0:
        raise ValueError("Enter a barcode, a name and a reorder level of 0 or more.")
    with c:
        c.execute("INSERT INTO drugs VALUES(?,?,?)", (barcode, name, reorder))

def receive(c, barcode, batch_no, expiry, qty, distributor):
    date.fromisoformat(expiry)
    if qty <= 0:
        raise ValueError("Quantity must be more than 0.")
    if expiry <= date.today().isoformat():
        raise ValueError("This batch has expired. Do not accept it.")
    if not c.execute("SELECT 1 FROM drugs WHERE barcode=?", (barcode,)).fetchone():
        raise ValueError("Unknown barcode. Add the drug first.")
    with c:
        row = c.execute("SELECT * FROM batches WHERE barcode=? AND batch_no=?", (barcode, batch_no)).fetchone()
        if row and row["expiry"] != expiry:
            raise ValueError("Expiry does not match the earlier receipt of this batch.")
        if row:
            bid = row["id"]
            c.execute("UPDATE batches SET qty=qty+? WHERE id=?", (qty, bid))
        else:
            bid = c.execute("INSERT INTO batches(barcode,batch_no,expiry,qty) VALUES(?,?,?,?)",
                            (barcode, batch_no, expiry, qty)).lastrowid
        c.execute("INSERT INTO movements(batch_id,kind,qty,party) VALUES(?,'received',?,?)", (bid, qty, distributor))

def dispatch(c, barcode, qty, pharmacy):
    """First-expiry-first-out; expired batches are never sent."""
    if qty <= 0:
        raise ValueError("Quantity must be more than 0.")
    with c:
        c.execute("BEGIN IMMEDIATE")
        rows = c.execute("SELECT * FROM batches WHERE barcode=? AND qty>0 AND expiry>? ORDER BY expiry",
                         (barcode, date.today().isoformat())).fetchall()
        if sum(r["qty"] for r in rows) < qty:
            raise ValueError("Not enough unexpired stock.")
        for r in rows:
            take = min(qty, r["qty"])
            c.execute("UPDATE batches SET qty=qty-? WHERE id=?", (take, r["id"]))
            c.execute("INSERT INTO movements(batch_id,kind,qty,party) VALUES(?,'dispatched',?,?)", (r["id"], take, pharmacy))
            qty -= take
            if not qty:
                break

def alerts(c, days=90):
    today = date.today()
    low = c.execute("""SELECT d.name, d.reorder_level, COALESCE(SUM(b.qty),0) stock FROM drugs d
        LEFT JOIN batches b ON b.barcode=d.barcode AND b.expiry>? GROUP BY d.barcode
        HAVING stock<=d.reorder_level""", (today.isoformat(),)).fetchall()
    exp = c.execute("""SELECT d.name, b.batch_no, b.expiry, b.qty FROM batches b JOIN drugs d USING(barcode)
        WHERE b.qty>0 AND b.expiry<=? ORDER BY b.expiry""", ((today + timedelta(days)).isoformat(),)).fetchall()
    return low, exp

def history(c, barcode=""):
    return c.execute("""SELECT m.ts, d.name, b.batch_no, m.kind, m.qty, m.party FROM movements m
        JOIN batches b ON b.id=m.batch_id JOIN drugs d USING(barcode)
        WHERE ?='' OR d.barcode=? ORDER BY m.id DESC LIMIT 50""", (barcode, barcode)).fetchall()

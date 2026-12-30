import sqlite3
from flask import Flask, request, redirect, render_template, flash, g
import db

app = Flask(__name__)
app.secret_key = "local-demo-only"

@app.before_request
def open_db():
    g.c = db.connect()

@app.teardown_request
def close_db(_):
    g.c.close()

@app.get("/")
def home():
    low, exp = db.alerts(g.c)
    stock = g.c.execute("""SELECT d.barcode, d.name, b.batch_no, b.expiry, b.qty FROM drugs d
        LEFT JOIN batches b USING(barcode) ORDER BY d.name, b.expiry""").fetchall()
    code = request.args.get("barcode", "").strip()
    return render_template("index.html", low=low, exp=exp, stock=stock, log=db.history(g.c, code), code=code)

@app.post("/<action>")
def act(action):
    f = {k: v.strip() for k, v in request.form.items()}
    try:
        if action == "drug":
            db.add_drug(g.c, f["barcode"], f["name"], int(f["reorder"]))
        elif action == "receive":
            db.receive(g.c, f["barcode"], f["batch"], f["expiry"], int(f["qty"]), f["party"])
        elif action == "dispatch":
            db.dispatch(g.c, f["barcode"], int(f["qty"]), f["party"])
        else:
            return "Not found", 404
        flash("Saved.")
    except sqlite3.IntegrityError:
        flash("That barcode already exists.")
    except ValueError as e:
        flash(str(e))
    return redirect("/")

if __name__ == "__main__":
    app.run()

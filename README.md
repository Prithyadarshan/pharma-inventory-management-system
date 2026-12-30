# Drug Inventory and Supply Chain Tracking System
Python, Flask, SQLite.

## Run
    pip install flask pytest
    python app.py        # open http://127.0.0.1:5000
    python -m pytest

## Use
A USB barcode scanner types into the focused box like a keyboard (you can also type the code).
Add a drug, receive a batch, then send stock to a pharmacy.

## How it works
- drugs -> batches -> movements tables; every receipt and dispatch is logged.
- Dispatch uses first-expiry-first-out inside one transaction and skips expired stock.
- Alerts: stock at or below reorder level, and batches expiring within 90 days.

## Limits
Single-user local demo: no login, no CSRF protection, no camera scanning. Alerts show on screen only.

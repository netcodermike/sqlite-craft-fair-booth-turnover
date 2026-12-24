# SQLite Craft Fair Booth Turnover

Audit synthetic booth sales and replenishment per vendor and show items that ran out during the day.

![Output from the bundled sample run](docs/demo.webp)

## Run

Use Python 3.11 or newer with its bundled SQLite.

```sh
python app.py sample.json
```

Define opening stock per vendor and item. List sales and restocks with positive quantities and timestamps that include an offset. The SQLite query orders a ledger by UTC time, using input row order to break ties. The report shows closing stock, whether stock reached zero or below, and row numbers that ended in a deficit.

Run `python check.py` with Python 3.11 or newer to verify the sample and validation behavior.

## Report addition `restockList`

Vendor and item pairs with zero or negative stock at closing, sorted by vendor and item.

Every JSON object must have unique field names, including nested records.

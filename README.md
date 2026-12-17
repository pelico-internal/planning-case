# Planning

A small production planning dataset.

```
data/    ERP extract (CSV files)
etl/     Python 3: validates the extract and loads it into SQLite (planning.db)
```

## Run

```
./run.sh
```

This creates `planning.db`. Query it with Python's built-in `sqlite3` module, nothing else to install.

## Test

```
(cd etl && python3 -m unittest)
```

## Data

| File | Content |
|---|---|
| items.csv | Items. `MAKE` items are built by work orders, `BUY` items are purchased with a lead time in days. |
| bom.csv | Bill of materials: quantity of each component per unit of parent. |
| work_orders.csv | Work orders: item, quantity, site, planned start and due dates. |
| stock.csv | Quantity on hand per item and site. |
| supply.csv | Open purchase orders: item, site, quantity, expected arrival. |

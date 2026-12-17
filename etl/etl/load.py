"""Validates the ERP extract (CSV files) and loads it into SQLite.

Usage: python3 -m etl.load --data ../data --db ../planning.db
"""
import argparse
import csv
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

# table -> (file, [(column, type)], primary key)
TABLES = {
    "items": ("items.csv", [("item", "text"), ("description", "text"), ("type", "text"),
                            ("lead_time_days", "int")], ["item"]),
    "bom": ("bom.csv", [("parent", "text"), ("component", "text"), ("qty_per", "int")],
            ["parent", "component"]),
    "work_orders": ("work_orders.csv", [("wo", "text"), ("item", "text"), ("qty", "int"),
                                        ("site", "text"), ("start_date", "date"),
                                        ("due_date", "date"), ("status", "text")], ["wo"]),
    "stock": ("stock.csv", [("item", "text"), ("site", "text"), ("on_hand", "int")],
              ["item", "site"]),
    "supply": ("supply.csv", [("po", "text"), ("item", "text"), ("site", "text"),
                              ("qty", "int"), ("eta", "date")], ["po"]),
}

# (table, column) that must reference an existing item
ITEM_REFS = [("bom", "parent"), ("bom", "component"), ("work_orders", "item"),
             ("stock", "item"), ("supply", "item")]

SQL_TYPES = {"text": "TEXT", "int": "INTEGER", "date": "TEXT"}


class ValidationError(Exception):
    pass


def parse(value, kind, where):
    if kind == "int":
        try:
            return int(value)
        except ValueError:
            raise ValidationError(f"{where}: '{value}' is not an integer")
    if kind == "date":
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            raise ValidationError(f"{where}: '{value}' is not a date (YYYY-MM-DD)")
    if value == "":
        raise ValidationError(f"{where}: empty value")
    return value


def read_table(data_dir, table):
    filename, columns, _ = TABLES[table]
    path = Path(data_dir) / filename
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        expected = [c for c, _ in columns]
        if reader.fieldnames != expected:
            raise ValidationError(f"{filename}: header {reader.fieldnames}, expected {expected}")
        rows = []
        for line, raw in enumerate(reader, start=2):
            rows.append(tuple(parse(raw[c], kind, f"{filename}:{line} {c}") for c, kind in columns))
        return rows


def validate(tables):
    errors = []
    for table, rows in tables.items():
        _, columns, pk = TABLES[table]
        names = [c for c, _ in columns]
        idx = [names.index(c) for c in pk]
        seen = set()
        for row in rows:
            key = tuple(row[i] for i in idx)
            if key in seen:
                errors.append(f"{table}: duplicate key {key}")
            seen.add(key)

    items = {row[0] for row in tables["items"]}
    for table, column in ITEM_REFS:
        names = [c for c, _ in TABLES[table][1]]
        i = names.index(column)
        for row in tables[table]:
            if row[i] not in items:
                errors.append(f"{table}.{column}: unknown item {row[i]}")
    if errors:
        raise ValidationError("\n".join(errors))


def write_db(tables, db_path):
    tmp = f"{db_path}.tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    try:
        for table, rows in tables.items():
            _, columns, pk = TABLES[table]
            cols = ", ".join(f"{c} {SQL_TYPES[k]} NOT NULL" for c, k in columns)
            con.execute(f"CREATE TABLE {table} ({cols}, PRIMARY KEY ({', '.join(pk)}))")
            marks = ", ".join("?" for _ in columns)
            con.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
        con.commit()
    finally:
        con.close()
    os.replace(tmp, db_path)


def load(data_dir, db_path):
    tables = {t: read_table(data_dir, t) for t in TABLES}
    validate(tables)
    write_db(tables, db_path)
    return {t: len(rows) for t, rows in tables.items()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="directory with the CSV extract")
    parser.add_argument("--db", required=True, help="SQLite file to write")
    args = parser.parse_args(argv)
    try:
        counts = load(args.data, args.db)
    except ValidationError as e:
        print(f"etl: invalid extract\n{e}", file=sys.stderr)
        return 1
    print("etl: loaded " + ", ".join(f"{t}={n}" for t, n in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

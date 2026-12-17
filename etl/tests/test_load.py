import csv
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from etl.load import ValidationError, load

DATA = Path(__file__).resolve().parents[2] / "data"


class LoadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data = self.tmp / "data"
        shutil.copytree(DATA, self.data)
        self.db = self.tmp / "planning.db"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_loads_sample_extract(self):
        counts = load(self.data, self.db)
        self.assertGreater(counts["work_orders"], 0)
        con = sqlite3.connect(self.db)
        n = con.execute("SELECT COUNT(*) FROM work_orders").fetchone()[0]
        con.close()
        self.assertEqual(n, counts["work_orders"])

    def test_rejects_unknown_item(self):
        with open(self.data / "stock.csv", "a", newline="") as f:
            csv.writer(f).writerow(["NOPE-1", "LYON", 3])
        with self.assertRaises(ValidationError):
            load(self.data, self.db)

    def test_rejects_bad_date(self):
        path = self.data / "supply.csv"
        text = path.read_text().splitlines()
        cells = text[1].split(",")
        cells[-1] = "31/12/2026"
        text[1] = ",".join(cells)
        path.write_text("\n".join(text) + "\n")
        with self.assertRaises(ValidationError):
            load(self.data, self.db)

    def test_failed_load_keeps_previous_db(self):
        load(self.data, self.db)
        with open(self.data / "bom.csv", "a", newline="") as f:
            csv.writer(f).writerow(["ACT-100", "NOPE-2", 1])
        with self.assertRaises(ValidationError):
            load(self.data, self.db)
        self.assertTrue(self.db.exists())


if __name__ == "__main__":
    unittest.main()

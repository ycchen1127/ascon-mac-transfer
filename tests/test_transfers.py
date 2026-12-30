"""One independent unittest per reference scenario and variant."""
import csv
import secrets
import unittest
from pathlib import Path

from protocol import VARIANTS
from scenarios import run_cases


def make_test(variant, index):
    def test(self):
        # Reproduce the same sequence before checking this case. No shared test state.
        rows = list(run_cases(variant, secrets.token_bytes(16), 1000, verbose=False))
        self.assertEqual(len(rows), 10)
        actual = rows[index]
        self.assertEqual(actual[0:4], [variant, self.reference[variant][index]["case"],
                                      self.reference[variant][index]["expected"],
                                      self.reference[variant][index]["actual"]])
        self.assertTrue(actual[-1])
    return test


class TransferTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "results" / "tests.csv"
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        cls.reference = {v: [row for row in rows if row["variant"] == v] for v in VARIANTS}


CASES = ("changed_amount", "changed_recipient", "changed_id", "wrong_key",
         "mac_first", "mac_repeat", "id_first", "id_repeat", "new_payment", "empty_log")
for variant in VARIANTS:
    for i, name in enumerate(CASES):
        test_name = f"test_{variant.replace('-', '_')}_{i+1:02}_{name}"
        setattr(TransferTest, test_name, make_test(variant, i))

if __name__ == "__main__":
    unittest.main()

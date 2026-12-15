
"""Kiểm thử hai hàm reference độc lập."""

import json
import unittest

from pathlib import Path

from turing.machine import Status

from turing.reference import (
    reference_m1,
    reference_m2
)


TEST_DATA_DIR = Path(__file__).parent / "test_data"


class TestReferenceM1(unittest.TestCase):
    """Kiểm thử reference_m1."""

    @classmethod
    def setUpClass(cls):
        path = TEST_DATA_DIR / "m1_cases.json"

        with path.open(
            "r",
            encoding="utf-8"
        ) as file:
            cls.cases = json.load(file)

    def test_all_required_cases(self):
        for case in self.cases:

            with self.subTest(input=case["input"]):

                expected = (
                    case["status"],
                    case["output"]
                )

                actual = reference_m1(
                    case["input"]
                )

                self.assertEqual(actual, expected)

    def test_invalid_non_string_input(self):
        self.assertEqual(
            reference_m1(None),
            (Status.REJECT, None)
        )

    def test_leading_zero_normalization(self):
        self.assertEqual(
            reference_m1("00000101"),
            (Status.ACCEPT, "101")
        )

    def test_zero_output(self):
        self.assertEqual(
            reference_m1("1#-1"),
            (Status.ACCEPT, "0")
        )


class TestReferenceM2(unittest.TestCase):
    """Kiểm thử reference_m2."""

    @classmethod
    def setUpClass(cls):
        path = TEST_DATA_DIR / "m2_cases.json"

        with path.open(
            "r",
            encoding="utf-8"
        ) as file:
            cls.cases = json.load(file)

    def test_all_required_cases(self):
        for case in self.cases:

            with self.subTest(input=case["input"]):

                actual = reference_m2(
                    case["input"]
                )

                self.assertEqual(
                    actual,
                    case["status"]
                )

    def test_invalid_non_string_input(self):
        self.assertEqual(
            reference_m2(None),
            Status.REJECT
        )

    def test_adjacent_intervals(self):
        self.assertEqual(
            reference_m2(
                "01000-01010,01010-01100"
            ),
            Status.ACCEPT
        )

    def test_full_day(self):
        self.assertEqual(
            reference_m2("00000-11000"),
            Status.ACCEPT
        )


if __name__ == "__main__":
    unittest.main()

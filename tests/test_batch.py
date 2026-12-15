

import csv
import io
import json
import threading
import tempfile
import unittest
from pathlib import Path

from turing.batch import (BatchCase, benchmark_by_input_length, build_batch_report,
                          export_batch_csv, export_batch_json, parse_input_lines,
                          read_cases_csv, run_batch, run_case, summarize_batch)
from turing.jff_loader import load_jff
from turing.machine import Simulation, TuringMachine


ROOT = Path(__file__).resolve().parents[1]


class TestBatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m1 = load_jff(ROOT / "machines" / "m1.jff")
        cls.m2 = load_jff(ROOT / "machines" / "m2.jff")
        cls.sample = load_jff(ROOT / "machines" / "sample_adder.jff")

    def test_line_input_keeps_empty_cases(self):
        cases = parse_input_lines("alpha\n\nbeta")
        self.assertEqual([case.input for case in cases], ["alpha", "", "beta"])

    def test_csv_requires_input_and_keeps_names_and_commas(self):
        cases = read_cases_csv(io.StringIO('name,input\n"range, one","00000-00001,00001-00010"\n'))
        self.assertEqual(cases[0].name, "range, one")
        self.assertEqual(cases[0].input, "00000-00001,00001-00010")
        with self.assertRaises(ValueError):
            read_cases_csv(io.StringIO("name,value\na,b\n"))

    def test_m1_batch_matches_reference_and_collects_real_metrics(self):
        results = run_batch(self.m1, [BatchCase("zero", "0"), BatchCase("invalid", "bad")],
                            100000, "m1")
        self.assertEqual(results[0].comparison, "MATCH")
        self.assertEqual(results[1].comparison, "MATCH")
        self.assertGreater(results[0].steps, 0)
        self.assertGreaterEqual(results[0].time_ms, 0)
        self.assertGreater(results[0].visited_states, 0)
        self.assertEqual(summarize_batch(results)["MATCH"], 2)

    def test_m2_reference_and_unknown_are_not_reject(self):
        result = run_case(self.m2, BatchCase("valid", "00000-00001"), 100000, "m2")
        self.assertEqual(result.comparison, "MATCH")
        limited = run_case(self.m1, BatchCase("limited", "1"), 1, "m1")
        self.assertEqual(limited.tm_status, "UNKNOWN")
        self.assertEqual(limited.comparison, "UNKNOWN")

    def test_batch_uses_an_independent_simulation(self):
        active = Simulation(self.m1, "0", 100000)
        before = active.snapshot()
        run_case(self.m1, BatchCase("batch", "1"), 100000, "m1")
        self.assertEqual(active.snapshot(), before)

    def test_stop_event_interrupts_a_long_running_case(self):
        looping = TuringMachine(
            states={"q"}, sigma={"0"}, gamma={"0", "□"},
            transitions={("q", "0"): ("q", "0", "R"),
                         ("q", "□"): ("q", "□", "R")},
            start_state="q", blank="□", accept_states=set())
        stop = threading.Event()
        timer = threading.Timer(0.01, stop.set)
        timer.start()
        try:
            result = run_case(looping, BatchCase("loop", "0"), 10_000_000,
                              cancel_event=stop)
        finally:
            timer.cancel()
        self.assertEqual(result.comparison, "CANCELLED")
        self.assertGreater(result.steps, 0)

    def test_external_machine_is_na_and_case_error_does_not_stop_batch(self):
        results = run_batch(self.sample,
            [BatchCase("bad row", "", "missing input"), BatchCase("sample", "1011")],
            100000, "sample_adder")
        self.assertEqual(results[0].comparison, "ERROR")
        self.assertEqual(results[1].comparison, "N/A")
        self.assertEqual(summarize_batch(results)["N/A"], 1)

    def test_benchmark_groups_by_actual_input_length(self):
        results = run_batch(self.sample, [BatchCase("a", "1"), BatchCase("b", "1"),
                                          BatchCase("long", "1011")], 100000)
        rows = benchmark_by_input_length(results)
        self.assertEqual([row["input_length"] for row in rows], [1, 4])
        self.assertEqual(rows[0]["cases"], 2)

    def test_csv_and_json_exports_are_readable(self):
        results = run_batch(self.sample, [BatchCase("named", "1011")], 100000)
        report = build_batch_report("sample_adder", results)
        with tempfile.TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "batch.csv"
            json_path = Path(temp_dir) / "batch.json"
            export_batch_csv(report, csv_path)
            export_batch_json(report, json_path)
            with csv_path.open(encoding="utf-8-sig", newline="") as stream:
                row = next(csv.DictReader(stream))
            self.assertEqual(row["machine"], "sample_adder")
            self.assertEqual(row["comparison"], "N/A")
            self.assertGreaterEqual(int(row["length_case_count"]), 1)
            data = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(data["summary"]["N/A"], 1)
            self.assertEqual(data["results"][0]["input"], "1011")


if __name__ == "__main__":
    unittest.main()

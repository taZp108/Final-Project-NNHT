

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Iterable, TextIO

from .machine import Simulation, Status, TuringMachine
from .reference import reference_m1, reference_m2


@dataclass(frozen=True)
class BatchCase:
    name: str
    input: str
    error: str | None = None


@dataclass
class BatchResult:
    name: str
    input: str
    input_length: int
    tm_status: str
    reference_status: str
    comparison: str
    steps: int
    time_ms: float
    visited_states: int
    used_transitions: int
    tape_cells: int
    output: str | None
    error: str | None = None


def parse_input_lines(text: str) -> list[BatchCase]:
    
    return [BatchCase(f"Case {index}", line) for index, line in enumerate(text.split("\n"), 1)]


def read_cases_csv(file_obj: TextIO) -> list[BatchCase]:
    
    reader = csv.DictReader(file_obj)
    if not reader.fieldnames or "input" not in {field.strip().lower() for field in reader.fieldnames if field}:
        raise ValueError("CSV phải có cột 'input'.")
    input_column = next(field for field in reader.fieldnames if field and field.strip().lower() == "input")
    name_column = next((field for field in reader.fieldnames if field and field.strip().lower() == "name"), None)
    cases: list[BatchCase] = []
    for row_number, row in enumerate(reader, 2):
        if None in row:
            cases.append(BatchCase(f"Dòng {row_number}", "", f"Dòng {row_number} có số cột dư."))
            continue
        value = row.get(input_column)
        case_name = (row.get(name_column) or "").strip() if name_column else ""
        if value is None:
            cases.append(BatchCase(case_name or f"Dòng {row_number}", "", f"Dòng {row_number} thiếu input."))
        else:
            cases.append(BatchCase(case_name or f"Case {len(cases) + 1}", value))
    return cases


def run_case(
    machine: TuringMachine,
    case: BatchCase,
    step_limit: int,
    machine_key: str = "",
    cancel_event=None,
) -> BatchResult:
    
    if case.error:
        return BatchResult(case.name, case.input, len(case.input), "ERROR", "N/A", "ERROR", 0, 0.0, 0, 0, 0, None, case.error)
    try:
        simulation = Simulation(machine, case.input, step_limit)
        visited = {simulation.current_state}
        while simulation.status == Status.RUNNING:
            if cancel_event is not None and cancel_event.is_set():
                break
            simulation.step()
        result = simulation.get_result()
        transitions = set()
        for record in result.history:
            visited.update((record.state_before, record.state_after))
            transitions.add((record.state_before, record.read_symbol, record.write_symbol,
                             record.direction, record.state_after))
        
        
        elapsed_ms = result.elapsed_time_ms
        stopped = cancel_event is not None and cancel_event.is_set() and result.status == Status.RUNNING
        tm_status = "CANCELLED" if stopped else result.status
        output = result.final_tape_str if result.status == Status.ACCEPT else None
        reference_status = "N/A"
        comparison = "CANCELLED" if stopped else "N/A"
        if not stopped and machine_key in {"m1", "m2"}:
            try:
                expected = reference_m1(case.input) if machine_key == "m1" else reference_m2(case.input)
                if isinstance(expected, tuple):
                    reference_status, reference_output = expected
                else:
                    reference_status, reference_output = expected, None
                if result.status == Status.UNKNOWN:
                    comparison = "UNKNOWN"
                else:
                    status_matches = result.status == reference_status
                    output_matches = (reference_output is None or result.status != Status.ACCEPT
                                      or result.final_tape_str == reference_output)
                    comparison = "MATCH" if status_matches and output_matches else "MISMATCH"
            except Exception as error:  
                reference_status = "ERROR"
                comparison = "ERROR"
                return BatchResult(case.name, case.input, len(case.input), tm_status, reference_status,
                                   comparison, result.steps, elapsed_ms, len(visited), len(transitions),
                                   simulation.tape.nonblank_count, output, str(error))
        return BatchResult(case.name, case.input, len(case.input), tm_status, reference_status,
                           comparison, result.steps, elapsed_ms, len(visited), len(transitions),
                           simulation.tape.nonblank_count, output)
    except Exception as error:  
        return BatchResult(case.name, case.input, len(case.input), "ERROR", "N/A", "ERROR", 0, 0.0,
                           0, 0, 0, None, f"{type(error).__name__}: {error}")


def run_batch(machine: TuringMachine, cases: Iterable[BatchCase], step_limit: int,
              machine_key: str = "", cancel_event=None,
              on_result=None) -> list[BatchResult]:
    
    results: list[BatchResult] = []
    for case in cases:
        if cancel_event is not None and cancel_event.is_set():
            break
        result = run_case(machine, case, step_limit, machine_key, cancel_event)
        results.append(result)
        if on_result is not None:
            on_result(result, len(results))
        if result.comparison == "CANCELLED":
            break
    return results


def summarize_batch(results: Iterable[BatchResult]) -> dict[str, int]:
    counts = Counter(result.comparison for result in results)
    return {key: counts[key] for key in ("MATCH", "MISMATCH", "UNKNOWN", "N/A", "ERROR", "CANCELLED")}


def benchmark_by_input_length(results: Iterable[BatchResult]) -> list[dict[str, int | float]]:
    groups: dict[int, list[BatchResult]] = defaultdict(list)
    for result in results:
        if result.tm_status not in {"ERROR", "CANCELLED"}:
            groups[result.input_length].append(result)
    return [{"input_length": length, "cases": len(items),
             "avg_steps": round(mean(item.steps for item in items), 2),
             "avg_time_ms": round(mean(item.time_ms for item in items), 4),
             "avg_visited_states": round(mean(item.visited_states for item in items), 2),
             "avg_used_transitions": round(mean(item.used_transitions for item in items), 2),
             "avg_tape_cells": round(mean(item.tape_cells for item in items), 2)}
            for length, items in sorted(groups.items())]


def build_batch_report(machine_name: str, results: Iterable[BatchResult]) -> dict[str, object]:
    items = list(results)
    return {"machine": machine_name,
            "executed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "total": len(items), "summary": summarize_batch(items),
            "results": [asdict(item) for item in items],
            "benchmark_by_input_length": benchmark_by_input_length(items)}


def export_batch_csv(report: dict[str, object], path: str | Path) -> None:
    fields = ["machine", "executed_at", "total", "match_count", "mismatch_count", "unknown_count",
              "na_count", "error_count", "cancelled_count", "name", "input", "input_length", "tm_status",
              "reference_status", "comparison", "steps", "time_ms", "visited_states",
              "used_transitions", "tape_cells", "output", "error", "length_case_count",
              "avg_steps_by_length", "avg_time_ms_by_length", "avg_visited_states_by_length",
              "avg_used_transitions_by_length", "avg_tape_cells_by_length"]
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        summary = report["summary"]
        benchmark = {row["input_length"]: row for row in report["benchmark_by_input_length"]}
        for result in report["results"]:
            row = {"machine": report["machine"], "executed_at": report["executed_at"],
                   "total": report["total"], "match_count": summary["MATCH"],
                   "mismatch_count": summary["MISMATCH"], "unknown_count": summary["UNKNOWN"],
                   "na_count": summary["N/A"], "error_count": summary["ERROR"],
                   "cancelled_count": summary["CANCELLED"]}
            metrics = benchmark.get(result["input_length"], {})
            row.update({"length_case_count": metrics.get("cases"),
                        "avg_steps_by_length": metrics.get("avg_steps"),
                        "avg_time_ms_by_length": metrics.get("avg_time_ms"),
                        "avg_visited_states_by_length": metrics.get("avg_visited_states"),
                        "avg_used_transitions_by_length": metrics.get("avg_used_transitions"),
                        "avg_tape_cells_by_length": metrics.get("avg_tape_cells")})
            row.update(result)
            writer.writerow(row)


def export_batch_json(report: dict[str, object], path: str | Path) -> None:
    with Path(path).open("w", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def export_benchmark_csv(machine_name: str, results: Iterable[BatchResult], path: str | Path) -> None:
    fields = ["machine", "input_length", "cases", "avg_steps", "avg_time_ms",
              "avg_visited_states", "avg_used_transitions", "avg_tape_cells"]
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in benchmark_by_input_length(results):
            writer.writerow({"machine": machine_name, **row})

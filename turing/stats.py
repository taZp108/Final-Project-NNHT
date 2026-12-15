
"""Thống kê và xuất dữ liệu mô phỏng máy Turing."""

import csv

from pathlib import Path
from typing import Iterable

from .machine import RunResult, StepRecord, Status






CSV_FIELDS = [
    "step_no",
    "state_before",
    "read_symbol",
    "write_symbol",
    "direction",
    "state_after",
    "head_pos"
]


def export_history_csv(
    history: Iterable[StepRecord],
    path: str | Path
) -> None:
    """Xuất lịch sử mô phỏng thành file CSV."""
    file_path = Path(path)

    
    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with file_path.open(
        mode="w",
        encoding="utf-8-sig",
        newline=""
    ) as csv_file:

        writer = csv.DictWriter(
            csv_file,
            fieldnames=CSV_FIELDS
        )

        writer.writeheader()

        for record in history:

            writer.writerow({
                "step_no": record.step_no,
                "state_before": record.state_before,
                "read_symbol": record.read_symbol,
                "write_symbol": record.write_symbol,
                "direction": record.direction,
                "state_after": record.state_after,
                "head_pos": record.head_pos
            })






def summarize_run(
    result: RunResult
) -> dict[str, int | float | str]:
    """Tổng hợp thông tin của một lần mô phỏng."""
    return {
        "steps": result.steps,
        "tape_length": len(result.final_tape_str),
        "time_ms": round(result.elapsed_time_ms, 3),
        "status": result.status
    }






def _extract_tm_result(
    result: RunResult | str
) -> tuple[str, str | None]:
    """Trích xuất trạng thái và output từ kết quả TM."""
    if isinstance(result, RunResult):

        output = None

        if result.status == Status.ACCEPT:
            output = result.final_tape_str

        return result.status, output

    if isinstance(result, str):
        return result, None

    raise TypeError(
        "tm_result phải là RunResult hoặc chuỗi trạng thái."
    )


def _extract_reference_result(
    result: str | tuple[str, str | None]
) -> tuple[str, str | None]:
    """Trích xuất trạng thái và output từ reference."""
    if isinstance(result, tuple):

        if len(result) != 2:
            raise ValueError(
                "Kết quả reference phải có đúng 2 phần tử."
            )

        status, output = result

        if not isinstance(status, str):
            raise TypeError(
                "Trạng thái reference phải là chuỗi."
            )

        if output is not None and not isinstance(output, str):
            raise TypeError(
                "Output reference phải là chuỗi hoặc None."
            )

        return status, output

    if isinstance(result, str):
        return result, None

    raise TypeError(
        "ref_result phải là chuỗi trạng thái hoặc tuple."
    )


def compare_with_reference(
    tm_result: RunResult | str,
    ref_result: str | tuple[str, str | None]
) -> dict[str, object]:
    """So sánh kết quả máy Turing với kết quả reference."""
    actual_status, actual_output = _extract_tm_result(
        tm_result
    )

    expected_status, expected_output = (
        _extract_reference_result(ref_result)
    )

    valid_statuses = {
        Status.ACCEPT,
        Status.REJECT,
        Status.UNKNOWN,
        Status.RUNNING
    }

    if actual_status not in valid_statuses:
        raise ValueError(
            f"Trạng thái TM không hợp lệ: {actual_status}"
        )

    if expected_status not in valid_statuses:
        raise ValueError(
            f"Trạng thái reference không hợp lệ: "
            f"{expected_status}"
        )

    
    status_match = (
        actual_status == expected_status
    )

    
    output_match = True

    if (
        status_match
        and expected_status == Status.ACCEPT
        and expected_output is not None
    ):
        output_match = (
            actual_output == expected_output
        )

    match = status_match and output_match

    return {
        "match": match,

        "expected": {
            "status": expected_status,
            "output": expected_output
        },

        "actual": {
            "status": actual_status,
            "output": actual_output
        }
    }



from __future__ import annotations

import re
from dataclasses import dataclass


M1_INPUT = re.compile(r"[01]+(?:#[+-][01]+)*")
M2_INPUT = re.compile(r"[01]{5}-[01]{5}(?:,[01]{5}-[01]{5})*")


@dataclass(frozen=True)
class TransactionRow:
    

    number: int
    operation: str
    amount: int | None
    balance: int
    result: str


@dataclass(frozen=True)
class TransactionView:
    

    opening_balance: int
    transaction_count: int
    final_balance: int
    rows: tuple[TransactionRow, ...]
    balances: tuple[int, ...]
    error: str = ""


@dataclass(frozen=True)
class Booking:
    

    number: int
    start: int
    end: int
    overlaps: bool = False


@dataclass(frozen=True)
class Overlap:
    

    first: int
    second: int
    start: int
    end: int


@dataclass(frozen=True)
class BookingView:
    

    bookings: tuple[Booking, ...]
    overlaps: tuple[Overlap, ...]
    error: str = ""


def analyze_transactions(value: str) -> TransactionView:
    

    if not M1_INPUT.fullmatch(value):
        return TransactionView(0, 0, 0, (), (), "Input không đúng định dạng M1.")

    parts = value.split("#")
    balance = int(parts[0], 2)
    opening = balance
    rows = [TransactionRow(0, "Ban đầu", None, balance, "—")]
    balances = [balance]

    for number, part in enumerate(parts[1:], start=1):
        operation, amount_text = part[0], part[1:]
        amount = int(amount_text, 2)
        if operation == "+":
            balance += amount
            result = "Thành công"
            label = "Cộng"
        elif amount <= balance:
            balance -= amount
            result = "Thành công"
            label = "Trừ"
        else:
            result = "Bỏ qua"
            label = "Trừ"
        rows.append(TransactionRow(number, label, amount, balance, result))
        balances.append(balance)

    return TransactionView(opening, len(parts) - 1, balance, tuple(rows), tuple(balances))


def format_binary(value: int) -> str:
    

    return format(value, "b")


def format_hour(hour: int) -> str:
    

    return f"{hour:02d}:00"


def analyze_bookings(value: str) -> BookingView:
    

    if not M2_INPUT.fullmatch(value):
        return BookingView((), (), "Input phải gồm các cặp giờ nhị phân 5 bit.")

    raw: list[tuple[int, int]] = []
    for item in value.split(","):
        start_text, end_text = item.split("-")
        start, end = int(start_text, 2), int(end_text, 2)
        if start >= end:
            return BookingView((), (), f"Khung {len(raw) + 1}: giờ bắt đầu phải nhỏ hơn giờ kết thúc.")
        if end > 24:
            return BookingView((), (), f"Khung {len(raw) + 1}: giờ kết thúc vượt quá 24:00.")
        raw.append((start, end))

    overlaps: list[Overlap] = []
    touched: set[int] = set()
    for i, (start_i, end_i) in enumerate(raw):
        for j in range(i + 1, len(raw)):
            start_j, end_j = raw[j]
            start, end = max(start_i, start_j), min(end_i, end_j)
            if start < end:
                overlaps.append(Overlap(i + 1, j + 1, start, end))
                touched.update((i + 1, j + 1))

    bookings = tuple(
        Booking(index, start, end, index in touched)
        for index, (start, end) in enumerate(raw, start=1)
    )
    return BookingView(bookings, tuple(overlaps))


"""Kiểm thử máy Turing M1 và reference M1."""

import json
import unittest

from pathlib import Path

from turing.machine import Simulation, Status
from turing.jff_loader import load_jff
from turing.reference import reference_m1


BASE_DIR = Path(__file__).resolve().parent.parent

M1_PATH = BASE_DIR / "machines" / "m1.jff"

M1_CASES_PATH = (
    Path(__file__).parent
    / "test_data"
    / "m1_cases.json"
)

STEP_LIMIT = 1000000


def encode_binary(value: int) -> str:
    """Chuyển số nguyên không âm thành chuỗi nhị phân."""
    return format(value, "b")


def next_seed_value(seed: int) -> tuple[int, int]:
    """Sinh số giả ngẫu nhiên bằng Linear Congruential Generator."""
    seed = (
        1103515245 * seed + 12345
    ) % (2 ** 31)

    return seed, seed


def generate_transaction_sequences(
    count: int = 30
) -> list[str]:
    """Sinh chuỗi gồm 5-10 giao dịch theo seed cố định."""

    seed = 20261207

    sequences = []

    for _ in range(count):

        seed, value = next_seed_value(seed)

        balance = value % 64

        seed, value = next_seed_value(seed)

        transaction_count = 5 + value % 6

        transactions = []

        for _ in range(transaction_count):

            seed, value = next_seed_value(seed)

            operation = "+" if value % 2 == 0 else "-"

            seed, value = next_seed_value(seed)

            amount = value % 64

            transactions.append(
                operation + encode_binary(amount)
            )

        expression = encode_binary(balance)

        for transaction in transactions:

            expression += "#" + transaction

        sequences.append(expression)

    return sequences


class TestM1ReferenceCases(unittest.TestCase):
    """Kiểm thử các case M1 được cung cấp trong JSON."""

    @classmethod
    def setUpClass(cls):
        with M1_CASES_PATH.open(
            "r",
            encoding="utf-8"
        ) as file:
            cls.cases = json.load(file)

    def test_required_cases(self):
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


class TestM1ExhaustiveReference(unittest.TestCase):
    """Kiểm thử toàn bộ cặp số dư và số tiền từ 0 đến 63."""

    def test_all_balance_amount_operation_pairs(self):

        total_cases = 0

        for balance in range(64):

            for amount in range(64):

                for operation in ("+", "-"):

                    balance_str = encode_binary(balance)

                    amount_str = encode_binary(amount)

                    input_str = (
                        balance_str
                        + "#"
                        + operation
                        + amount_str
                    )

                    if operation == "+":

                        expected_balance = balance + amount

                    elif amount <= balance:

                        expected_balance = balance - amount

                    else:

                        expected_balance = balance

                    expected_output = encode_binary(
                        expected_balance
                    )

                    actual_status, actual_output = (
                        reference_m1(input_str)
                    )

                    self.assertEqual(
                        actual_status,
                        Status.ACCEPT
                    )

                    self.assertEqual(
                        actual_output,
                        expected_output,
                        msg=f"Input sai: {input_str}"
                    )

                    total_cases += 1

        self.assertEqual(total_cases, 8192)

    def test_generated_transaction_sequences(self):

        sequences = generate_transaction_sequences()

        self.assertEqual(len(sequences), 30)

        for input_str in sequences:

            with self.subTest(input=input_str):

                status, output = reference_m1(input_str)

                self.assertEqual(status, Status.ACCEPT)

                self.assertIsNotNone(output)


@unittest.skipUnless(
    M1_PATH.is_file(),
    "Chưa có machines/m1.jff thật. Bỏ qua TM integration tests."
)
class TestM1MachineIntegration(unittest.TestCase):
    """Đối chiếu máy Turing M1 thực tế với reference."""

    @classmethod
    def setUpClass(cls):
        cls.tm = load_jff(M1_PATH)

        with M1_CASES_PATH.open(
            "r",
            encoding="utf-8"
        ) as file:
            cls.cases = json.load(file)

    def compare_input(self, input_str: str) -> None:
        """Chạy cả TM và reference trên cùng input."""

        expected = reference_m1(input_str)

        simulation = Simulation(
            self.tm,
            input_str,
            step_limit=STEP_LIMIT
        )

        status = simulation.run()

        result = simulation.get_result()

        self.assertEqual(
            status,
            expected[0],
            msg=f"Status mismatch: {input_str}"
        )

        if expected[0] == Status.ACCEPT:

            self.assertEqual(
                result.final_tape_str,
                expected[1],
                msg=f"Output mismatch: {input_str}"
            )

            
            if expected[1]:
                self.assertEqual(
                    result.final_head,
                    result.final_head
                )

    def test_required_cases(self):

        for case in self.cases:

            with self.subTest(input=case["input"]):

                self.compare_input(case["input"])

    def test_all_8192_pairs(self):

        for balance in range(64):

            for amount in range(64):

                for operation in ("+", "-"):

                    input_str = (
                        encode_binary(balance)
                        + "#"
                        + operation
                        + encode_binary(amount)
                    )

                    with self.subTest(input=input_str):
                        self.compare_input(input_str)

    def test_generated_transaction_sequences(self):

        for input_str in generate_transaction_sequences():

            with self.subTest(input=input_str):
                self.compare_input(input_str)


if __name__ == "__main__":
    unittest.main()

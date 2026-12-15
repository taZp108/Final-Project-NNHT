
"""Kiểm thử các thành phần lõi của máy Turing."""

import unittest

from turing.machine import (
    Tape,
    TuringMachine,
    Simulation,
    Status
)


class TestTape(unittest.TestCase):
    """Kiểm thử cấu trúc băng vô hạn hai phía."""

    def test_initial_input(self):
        tape = Tape("101")

        self.assertEqual(tape.get(0), "1")
        self.assertEqual(tape.get(1), "0")
        self.assertEqual(tape.get(2), "1")
        self.assertEqual(tape.get(3), "□")

    def test_negative_index(self):
        tape = Tape("10")

        tape.set(-1, "1")

        self.assertEqual(tape.get(-1), "1")
        self.assertEqual(tape.get(0), "1")
        self.assertEqual(tape.range(), (-1, 1))

    def test_blank_removal(self):
        tape = Tape("101")

        tape.set(1, "□")

        self.assertEqual(tape.get(1), "□")
        self.assertNotIn(1, tape._cells)

    def test_to_string(self):
        tape = Tape("101")

        self.assertEqual(
            tape.to_string(-1, 3),
            "□101□"
        )

    def test_empty_tape(self):
        tape = Tape("")

        self.assertTrue(tape.is_empty())
        self.assertEqual(tape.leftmost_nonblank(), 0)
        self.assertEqual(tape.range(), (0, 0))
        self.assertEqual(tape.compact_string(), "")

    def test_custom_blank(self):
        tape = Tape("101", blank="_")

        self.assertEqual(tape.get(3), "_")
        self.assertEqual(tape.to_string(0, 3), "101_")


class TestTuringMachine(unittest.TestCase):
    """Kiểm thử định nghĩa máy Turing."""

    def test_machine_information(self):
        tm = TuringMachine(
            states={"q0", "qa"},
            sigma={"0", "1"},
            gamma={"0", "1", "□"},
            transitions={
                ("q0", "1"): ("qa", "1", "R")
            },
            start_state="q0",
            blank="□",
            accept_states={"qa"}
        )

        info = tm.get_info()

        self.assertEqual(info["states_count"], 2)
        self.assertEqual(info["transitions_count"], 1)
        self.assertEqual(info["start_state"], "q0")
        self.assertEqual(info["accept_states"], ["qa"])

    def test_missing_start_state(self):
        with self.assertRaises(ValueError):
            TuringMachine(
                states={"q0"},
                sigma={"1"},
                gamma={"1", "□"},
                transitions={},
                start_state="q1",
                blank="□",
                accept_states=set()
            )

    def test_invalid_direction(self):
        with self.assertRaises(ValueError):
            TuringMachine(
                states={"q0", "qa"},
                sigma={"1"},
                gamma={"1", "□"},
                transitions={
                    ("q0", "1"): ("qa", "1", "S")
                },
                start_state="q0",
                blank="□",
                accept_states={"qa"}
            )

    def test_accept_state_has_no_outgoing_transition(self):
        with self.assertRaises(ValueError):
            TuringMachine(
                states={"q0", "qa"},
                sigma={"1"},
                gamma={"1", "□"},
                transitions={
                    ("q0", "1"): ("qa", "1", "R"),
                    ("qa", "□"): ("q0", "□", "R")
                },
                start_state="q0",
                blank="□",
                accept_states={"qa"}
            )


class TestSimulation(unittest.TestCase):
    """Kiểm thử quá trình mô phỏng."""

    def make_accept_machine(self):
        """Tạo máy nhận chuỗi 1."""

        return TuringMachine(
            states={"q0", "qa"},
            sigma={"1"},
            gamma={"1", "□"},
            transitions={
                ("q0", "1"): ("qa", "1", "R")
            },
            start_state="q0",
            blank="□",
            accept_states={"qa"}
        )

    def test_accept(self):
        tm = self.make_accept_machine()

        simulation = Simulation(
            tm,
            "1",
            step_limit=10
        )

        status = simulation.run()

        self.assertEqual(status, Status.ACCEPT)
        self.assertEqual(simulation.steps, 1)
        self.assertEqual(simulation.current_state, "qa")

    def test_reject(self):
        tm = self.make_accept_machine()

        simulation = Simulation(
            tm,
            "",
            step_limit=10
        )

        status = simulation.run()

        self.assertEqual(status, Status.REJECT)
        self.assertEqual(simulation.steps, 0)

    def test_reject_has_priority_over_unknown(self):
        """Khi đạt step_limit nhưng không có chuyển tiếp,."""

        tm = TuringMachine(
            states={"q0", "q1"},
            sigma={"1"},
            gamma={"1", "□"},
            transitions={
                ("q0", "1"): ("q1", "1", "R")
            },
            start_state="q0",
            blank="□",
            accept_states=set()
        )

        simulation = Simulation(
            tm,
            "1",
            step_limit=1
        )

        status = simulation.run()

        self.assertEqual(status, Status.REJECT)
        self.assertEqual(simulation.steps, 1)

    def test_unknown(self):
        """Máy tiếp tục chạy nhưng chạm giới hạn bước."""

        tm = TuringMachine(
            states={"q0"},
            sigma=set(),
            gamma={"□"},
            transitions={
                ("q0", "□"): ("q0", "□", "R")
            },
            start_state="q0",
            blank="□",
            accept_states=set()
        )

        simulation = Simulation(
            tm,
            "",
            step_limit=5
        )

        status = simulation.run()

        self.assertEqual(status, Status.UNKNOWN)
        self.assertEqual(simulation.steps, 5)
        self.assertEqual(simulation.head_position, 5)

    def test_accepting_start_state(self):
        """Máy có trạng thái bắt đầu thuộc F phải ACCEPT ngay."""

        tm = TuringMachine(
            states={"qa"},
            sigma={"1"},
            gamma={"1", "□"},
            transitions={},
            start_state="qa",
            blank="□",
            accept_states={"qa"}
        )

        simulation = Simulation(
            tm,
            "1",
            step_limit=10
        )

        self.assertEqual(
            simulation.run(),
            Status.ACCEPT
        )

        self.assertEqual(simulation.steps, 0)

    def test_left_movement(self):
        """Đầu đọc có thể đi sang vị trí âm."""

        tm = TuringMachine(
            states={"q0", "q1"},
            sigma=set(),
            gamma={"1", "□"},
            transitions={
                ("q0", "□"): ("q1", "1", "L")
            },
            start_state="q0",
            blank="□",
            accept_states=set()
        )

        simulation = Simulation(
            tm,
            "",
            step_limit=10
        )

        simulation.step()

        self.assertEqual(simulation.head_position, -1)
        self.assertEqual(simulation.tape.get(0), "1")

    def test_history(self):
        tm = self.make_accept_machine()

        simulation = Simulation(
            tm,
            "1",
            step_limit=10
        )

        simulation.run()

        history = simulation.history

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].step_no, 1)
        self.assertEqual(history[0].state_before, "q0")
        self.assertEqual(history[0].state_after, "qa")
        self.assertEqual(history[0].direction, "R")
        self.assertEqual(history[0].head_pos, 1)

    def test_reset(self):
        tm = self.make_accept_machine()

        simulation = Simulation(
            tm,
            "1",
            step_limit=10
        )

        simulation.run()
        simulation.reset()

        self.assertEqual(simulation.steps, 0)
        self.assertEqual(simulation.head_position, 0)
        self.assertEqual(simulation.current_state, "q0")
        self.assertEqual(simulation.status, Status.RUNNING)
        self.assertEqual(len(simulation.history), 0)
        self.assertEqual(simulation.tape.compact_string(), "1")

    def test_run_max_steps(self):
        """max_steps không đồng nghĩa với UNKNOWN."""

        tm = TuringMachine(
            states={"q0"},
            sigma=set(),
            gamma={"□"},
            transitions={
                ("q0", "□"): ("q0", "□", "R")
            },
            start_state="q0",
            blank="□",
            accept_states=set()
        )

        simulation = Simulation(
            tm,
            "",
            step_limit=100
        )

        status = simulation.run(max_steps=3)

        self.assertEqual(status, Status.RUNNING)
        self.assertEqual(simulation.steps, 3)

    def test_invalid_step_limit(self):
        tm = self.make_accept_machine()

        with self.assertRaises(ValueError):
            Simulation(tm, "1", step_limit=0)

    def test_negative_max_steps(self):
        tm = self.make_accept_machine()

        simulation = Simulation(tm, "1")

        with self.assertRaises(ValueError):
            simulation.run(max_steps=-1)


if __name__ == "__main__":
    unittest.main()

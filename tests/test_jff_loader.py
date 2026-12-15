
"""Kiểm thử bộ nạp file JFLAP."""

import unittest

from pathlib import Path

from turing.jff_loader import (
    load_jff,
    JffLoadError
)


class TestJffLoader(unittest.TestCase):
    """Kiểm thử load_jff()."""

    def setUp(self):
        self.temp_path = (
            Path(__file__).parent / "_temp_test.jff"
        )

    def tearDown(self):
        if self.temp_path.exists():
            self.temp_path.unlink()

    def write_xml(self, content):
        self.temp_path.write_text(
            content,
            encoding="utf-8"
        )

        return self.temp_path

    def valid_xml(self):
        return """<?xml version="1.0" encoding="UTF-8"?>
<structure>
    <type>turing</type>
    <automaton>
        <state id="0" name="q0">
            <initial/>
        </state>
        <state id="1" name="qa">
            <final/>
        </state>
        <transition>
            <from>0</from>
            <to>1</to>
            <read>1</read>
            <write>1</write>
            <move>R</move>
        </transition>
    </automaton>
</structure>
"""

    def test_load_valid_jff(self):
        path = self.write_xml(self.valid_xml())

        tm = load_jff(path)

        self.assertEqual(tm.start_state, "q0")
        self.assertEqual(tm.accept_states, {"qa"})
        self.assertEqual(len(tm.states), 2)
        self.assertEqual(len(tm.transitions), 1)

    def test_load_custom_blank(self):
        xml = self.valid_xml().replace(
            "<type>turing</type>",
            "<type>turing</type>"
        )

        path = self.write_xml(xml)

        tm = load_jff(path, blank="_")

        self.assertEqual(tm.blank, "_")
        self.assertIn("_", tm.gamma)

    def test_empty_read_means_blank(self):
        xml = """<?xml version="1.0"?>
<structure>
    <type>turing</type>
    <automaton>
        <state id="0" name="q0">
            <initial/>
        </state>
        <state id="1" name="qa">
            <final/>
        </state>
        <transition>
            <from>0</from>
            <to>1</to>
            <read/>
            <write>1</write>
            <move>R</move>
        </transition>
    </automaton>
</structure>
"""

        tm = load_jff(self.write_xml(xml))

        self.assertIn(
            ("q0", "□"),
            tm.transitions
        )

    def test_missing_move_defaults_to_right(self):
        xml = self.valid_xml().replace(
            "<move>R</move>",
            ""
        )

        tm = load_jff(self.write_xml(xml))

        self.assertEqual(
            tm.transitions[("q0", "1")][2],
            "R"
        )

    def test_file_not_found(self):
        missing = (
            Path(__file__).parent
            / "_file_does_not_exist.jff"
        )

        with self.assertRaises(JffLoadError):
            load_jff(missing)

    def test_invalid_xml(self):
        path = self.write_xml(
            "<structure><type>turing</structure>"
        )

        with self.assertRaises(JffLoadError):
            load_jff(path)

    def test_wrong_machine_type(self):
        xml = self.valid_xml().replace(
            "<type>turing</type>",
            "<type>fa</type>"
        )

        with self.assertRaises(JffLoadError):
            load_jff(self.write_xml(xml))

    def test_missing_initial_state(self):
        xml = self.valid_xml().replace(
            "<initial/>",
            ""
        )

        with self.assertRaises(JffLoadError):
            load_jff(self.write_xml(xml))

    def test_unknown_source_state(self):
        xml = self.valid_xml().replace(
            "<from>0</from>",
            "<from>99</from>"
        )

        with self.assertRaises(JffLoadError):
            load_jff(self.write_xml(xml))

    def test_unknown_destination_state(self):
        xml = self.valid_xml().replace(
            "<to>1</to>",
            "<to>99</to>"
        )

        with self.assertRaises(JffLoadError):
            load_jff(self.write_xml(xml))

    def test_nondeterministic_transition(self):
        xml = self.valid_xml().replace(
            "</automaton>",
            """
        <transition>
            <from>0</from>
            <to>1</to>
            <read>1</read>
            <write>0</write>
            <move>R</move>
        </transition>
    </automaton>
"""
        )

        with self.assertRaisesRegex(
            JffLoadError,
            "không đơn định"
        ):
            load_jff(self.write_xml(xml))

    def test_building_block(self):
        xml = self.valid_xml().replace(
            "</automaton>",
            """
        <block/>
    </automaton>
"""
        )

        with self.assertRaisesRegex(
            JffLoadError,
            "building block"
        ):
            load_jff(self.write_xml(xml))

    def test_wildcard_symbol(self):
        xml = self.valid_xml().replace(
            "<read>1</read>",
            "<read>~</read>"
        )

        with self.assertRaises(JffLoadError):
            load_jff(self.write_xml(xml))

    def test_multi_character_wildcard(self):
        xml = self.valid_xml().replace(
            "<read>1</read>",
            "<read>!x</read>"
        )

        with self.assertRaises(JffLoadError):
            load_jff(self.write_xml(xml))

    def test_invalid_direction(self):
        xml = self.valid_xml().replace(
            "<move>R</move>",
            "<move>S</move>"
        )

        with self.assertRaises(JffLoadError):
            load_jff(self.write_xml(xml))

    def test_multiple_tapes(self):
        xml = self.valid_xml().replace(
            "<type>turing</type>",
            "<type>turing</type><tapes>2</tapes>"
        )

        with self.assertRaises(JffLoadError):
            load_jff(self.write_xml(xml))


if __name__ == "__main__":
    unittest.main()

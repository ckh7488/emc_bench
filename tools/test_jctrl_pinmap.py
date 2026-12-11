"""Exercise the ribbon adjacency gate independently of the expected pin table."""
from unittest import TestCase, main
from unittest.mock import patch

import gen_pinmap as pinmap


def connector_fixture(spec):
    boards = {}
    for column, (board, ref) in enumerate(pinmap.JCTRL_BOARD_REFS.items(), start=2):
        pins = [
            {"pin": row[0], "net": row[column], "net_norm": row[column],
             "local_xy": [2.54 if int(row[0]) % 2 == 0 else 0., ((int(row[0]) - 1) // 2) * 2.54],
             "is_pin1_square": row[0] == "1"}
            for row in spec
        ]
        boards[board] = {"connectors": [{
            "ref": ref, "pins": pins, "footprint": pinmap.JCTRL_FOOTPRINT, "mpn": pinmap.JCTRL_MPN,
            "value": pinmap.JCTRL_MPN, "key_notch_side": pinmap.JCTRL_KEY_NOTCH_EXPECTED,
            "board_pos_ko": "", "at": {},
        }]}
    return boards


class RibbonAdjacencyTests(TestCase):
    def test_ground_flanks_all_four_adc_conductors(self):
        result = pinmap._verify_jctrl_interboard(connector_fixture(pinmap.JCTRL_SPEC))
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["matched_pins"], 16)
        self.assertEqual(result["adc_relay_adjacent_pairs"], [])

    def test_adjacent_adc_and_relay_fail_with_exact_three_board_pin_agreement(self):
        for left, right, expected in [(10, 11, [9, 10]), (14, 15, [15, 16])]:
            with self.subTest(pins=[left, right]):
                spec = list(pinmap.JCTRL_SPEC)
                a, b = spec[left - 1], spec[right - 1]
                spec[left - 1], spec[right - 1] = (a[0], *b[1:]), (b[0], *a[1:])
                with patch.object(pinmap, "JCTRL_SPEC", tuple(spec)):
                    result = pinmap._verify_jctrl_interboard(connector_fixture(spec))
                self.assertEqual(result["matched_pins"], 16)
                self.assertEqual(result["status"], "FAIL")
                self.assertEqual(
                    [(pair["board"], pair["pins"]) for pair in result["adc_relay_adjacent_pairs"]],
                    [("ctrl_common", expected), ("lisn_main", expected)],
                )


if __name__ == "__main__":
    main()

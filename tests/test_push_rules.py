"""Pushes in Banzai and Zero Gravity: the engine must follow the published rules.

These tests need the Banzai Chess build of pyffish (branch zero-gravity of the engine). Without it
they are skipped, unless REQUIRE_PUSH_ENGINE is set, as it is when the site is updated.
"""

import json
import os
import random
import re
import unittest
from collections import Counter
from pathlib import Path

import test_logger
from fairy.fairy_board import sf
from push_rules import CASTLING, Position, scattered, shuffled_start, square

test_logger.init_test_logger()

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "push_positions.json"
START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

HAS_PUSH_ENGINE = len(sf.legal_moves("banzai", START, [])) == 34
needs_push_engine = unittest.skipUnless(
    HAS_PUSH_ENGINE or os.getenv("REQUIRE_PUSH_ENGINE"),
    "pyffish was built without the pushes of Banzai Chess",
)


def legal(variant: str, fen: str, chess960: bool = False) -> list[str]:
    return sf.legal_moves(variant, fen, [], chess960)


def after(variant: str, fen: str, move: str, chess960: bool = False) -> str:
    return sf.get_fen(variant, fen, [move], chess960)


def placement(fen: str) -> str:
    return fen.split()[0]


@needs_push_engine
class PushRulesTestCase(unittest.TestCase):
    def assert_push(self, variant, fen, move, expected):
        self.assertIn(move, legal(variant, fen))
        self.assertEqual(expected, placement(after(variant, fen, move)))

    def assert_no_push(self, variant, fen, move):
        self.assertFalse([m for m in legal(variant, fen) if m.startswith(move)], move)

    def test_number_of_first_moves(self):
        self.assertEqual(20, len(legal("chess", START)))
        self.assertEqual(34, len(legal("banzai", START)))
        self.assertEqual(34, len(legal("zerogravity", START)))

    def test_piece_goes_one_square_further(self):
        fen = "4k3/8/8/8/8/8/R2P4/4K3 w - - 0 1"
        for variant in ("banzai", "zerogravity"):
            self.assert_push(variant, fen, "a2d2", "4k3/8/8/8/8/8/3RP3/4K3")
        self.assert_no_push("chess", fen, "a2d2")

    def test_knight_pushes_diagonally(self):
        fen = "4k3/8/8/8/8/2P5/8/1N2K3 w - - 0 1"
        self.assert_push("banzai", fen, "b1c3", "4k3/8/8/8/3P4/2N5/8/4K3")

    def test_only_zero_gravity_pushes_a_chain(self):
        fen = "4k3/8/8/8/8/8/R2PP3/4K3 w - - 0 1"
        self.assert_no_push("banzai", fen, "a2d2")
        self.assert_push("zerogravity", fen, "a2d2", "4k3/8/8/8/8/8/3RPP2/4K3")

    def test_enemy_piece_blocks_the_push(self):
        fen = "4k3/8/8/8/8/8/R2Pp3/6K1 w - - 0 1"
        for variant in ("banzai", "zerogravity"):
            self.assert_no_push(variant, fen, "a2d2")

    def test_piece_in_a_corner_is_never_pushed(self):
        fen = "R3k3/8/8/8/8/8/8/B3K2R w - - 0 1"
        for variant in ("banzai", "zerogravity"):
            self.assert_no_push(variant, fen, "a8a1")
            self.assert_no_push(variant, fen, "h1a1")

    def test_straight_push_does_not_leave_the_board(self):
        fen = "4k3/8/8/8/R6P/8/8/4K3 w - - 0 1"
        for variant in ("banzai", "zerogravity"):
            self.assert_no_push(variant, fen, "a4h4")

    def test_diagonal_push_bounces_off_the_edge(self):
        fen = "4k3/8/8/7N/8/8/4B3/4K3 w - - 0 1"
        for variant in ("banzai", "zerogravity"):
            self.assert_push(variant, fen, "e2h5", "4k3/8/6N1/7B/8/8/8/4K3")

    def test_pushed_pawn_promotes_but_not_to_a_queen(self):
        fen = "8/3P4/8/8/7k/8/8/3RK3 w - - 0 1"
        for variant in ("banzai", "zerogravity"):
            moves = [m for m in legal(variant, fen) if m.startswith("d1d7")]
            self.assertEqual(["d1d7b", "d1d7n", "d1d7r"], sorted(moves))
            self.assertIn("d7d8q", legal(variant, fen))

    def test_push_must_not_leave_the_king_in_check(self):
        # The rook on e2 shields the king, so it cannot leave the file to push
        fen = "k3r3/8/8/8/8/8/2P1R3/4K3 w - - 0 1"
        self.assert_no_push("banzai", fen, "e2c2")

    def test_pushed_king_loses_castling(self):
        fen = "4k3/8/8/8/8/8/3P4/R2QK2R w KQ - 0 1"
        self.assert_push("banzai", fen, "d1e1", "4k3/8/8/8/8/8/3P4/R3QK1R")
        self.assertEqual("-", after("banzai", fen, "d1e1").split()[2])

    def test_king_pushes_its_rook_in_chess960(self):
        # "King takes own rook" already means castling, so the push ends with "s"
        fen = "4k3/8/8/8/8/8/8/4KR2 w F - 0 1"
        moves = legal("banzai", fen, True)
        self.assertIn("e1f1", moves)
        self.assertIn("e1f1s", moves)
        self.assertEqual("4k3/8/8/8/8/8/8/5RK1", placement(after("banzai", fen, "e1f1", True)))
        self.assertEqual("4k3/8/8/8/8/8/8/5KR1", placement(after("banzai", fen, "e1f1s", True)))

    def test_fifty_move_count(self):
        # Decided by the author: only a pawn that moves by itself restarts the count
        fen = "4k3/8/8/8/8/8/R2P4/4K3 w - - 7 9"
        self.assertEqual("8", after("banzai", fen, "a2d2").split()[4])
        self.assertEqual("0", after("banzai", fen, "d2d3").split()[4])
        pawn_pushes = "4k3/8/8/8/8/3N4/3P4/4K3 w - - 7 9"
        self.assertEqual("0", after("banzai", pawn_pushes, "d2d3").split()[4])


@needs_push_engine
class PushRefereeTestCase(unittest.TestCase):
    """Compare the engine with the independent referee on many positions, always the same ones."""

    def compare(self, variant: str, fen: str, chess960: bool, seen: Counter) -> None:
        position = Position(fen)
        expected = position.moves(chain=variant == "zerogravity")
        actual = {}
        for move in legal(variant, fen, chess960):
            key = self.referee_key(position, move, chess960, expected)
            self.assertNotIn(key, actual, f"{variant} {fen} {move}: same move twice")
            result = Position(after(variant, fen, move, chess960))
            actual[key] = (frozenset(result.board.items()), frozenset(result.castling))
            target = position.board.get(square(move[2:4]))
            own = target is not None and target.isupper() == position.white
            seen["pushes"] += own and key[2] != CASTLING
            seen["promotions"] += own and key[2] in ("r", "b", "n")
            seen["castlings"] += key[2] == CASTLING
        context = f"{variant} 960={chess960} {fen}"
        self.assertEqual(set(expected), set(actual), context)
        for key, outcome in expected.items():
            self.assertEqual((outcome.board, outcome.castling), actual[key], f"{context} {key}")

    @staticmethod
    def referee_key(position, move, chess960, expected) -> tuple[str, str, str]:
        origin, target, suffix = move[:2], move[2:4], move[4:]
        if position.board[square(origin)] in "Kk" and suffix != "s":
            if not chess960 and abs(square(target)[0] - square(origin)[0]) == 2:
                rook_file = "h" if target[0] == "g" else "a"
                return origin, rook_file + target[1], CASTLING
            if chess960 and (origin, target, CASTLING) in expected:
                return origin, target, CASTLING
        return origin, target, suffix.replace("s", "")

    def test_engine_agrees_with_the_referee(self):
        rng = random.Random(2026)
        seen: Counter = Counter()
        for variant in ("banzai", "zerogravity"):
            for game in range(8):
                chess960 = game % 2 == 1
                fen = shuffled_start(rng) if chess960 else START
                for _ in range(50):
                    self.compare(variant, fen, chess960, seen)
                    moves = legal(variant, fen, chess960)
                    if not moves:
                        break
                    board = Position(fen).board
                    pushes = [m for m in moves if square(m[2:4]) in board]
                    fen = after(variant, fen, rng.choice(pushes or moves), chess960)
            positions = 0
            while positions < 700:
                random_fen = scattered(rng)
                if random_fen is not None:
                    self.compare(variant, random_fen, False, seen)
                    positions += 1
        # The comparison is worth something only if these really occurred
        self.assertGreater(seen["pushes"], 2000)
        self.assertGreater(seen["promotions"], 80)
        self.assertGreater(seen["castlings"], 5)


class PushDefinitionTestCase(unittest.TestCase):
    def test_server_and_browser_define_the_variants_alike(self):
        def section(path: str, name: str) -> list[str]:
            text = (ROOT / path).read_text(encoding="utf-8")
            match = re.search(rf"^\[{name}:\w+\]\n(?:[^\n`\[#]+\n)+", text, re.MULTILINE)
            assert match is not None, f"{name} not found in {path}"
            return match.group().split("\n")

        for name in ("banzai", "zerogravity"):
            self.assertEqual(
                section("variants.ini", name), section("client/variantsIni.ts", name), name
            )

    @needs_push_engine
    def test_positions_for_the_browser_engine_are_up_to_date(self):
        # tests/pushRules.test.ts checks the engine of the browser against the same file.
        # To rebuild it: python tests/make_push_positions.py
        for variant, chess960, fen, expected in json.loads(FIXTURE.read_text(encoding="utf-8")):
            actual = {m: after(variant, fen, m, chess960) for m in legal(variant, fen, chess960)}
            self.assertEqual(expected, actual, f"{variant} {fen}")


if __name__ == "__main__":
    unittest.main(verbosity=2)

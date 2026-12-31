"""Write tests/push_positions.json: positions, legal moves and results for the browser engine.

Run it only after a deliberate change of the rules, once tests/test_push_rules.py agrees with them:
    PYTHONPATH=server:tests python tests/make_push_positions.py
"""

import json
import random

from push_rules import Position, scattered, shuffled_start, square
from test_push_rules import FIXTURE, START, after, legal


def main() -> None:
    rng = random.Random(7)
    cases = []
    for variant in ("banzai", "zerogravity"):
        for chess960 in (False, True):
            fen = shuffled_start(rng) if chess960 else START
            for ply in range(40):
                moves = legal(variant, fen, chess960)
                if not moves:
                    break
                if ply % 5 == 0:
                    cases.append((variant, chess960, fen))
                board = Position(fen).board
                pushes = [m for m in moves if square(m[2:4]) in board]
                fen = after(variant, fen, rng.choice(pushes or moves), chess960)
        fens = [fen for fen in (scattered(rng) for _ in range(60)) if fen]
        cases += [(variant, False, fen) for fen in fens[:12]]
    lines = [
        json.dumps([v, c, fen, {m: after(v, fen, m, c) for m in legal(v, fen, c)}])
        for v, c, fen in cases
    ]
    FIXTURE.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")
    print(len(cases), "positions")


if __name__ == "__main__":
    main()

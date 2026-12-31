"""The rules of Banzai and Zero Gravity, written from the published guides (static/docs).

This referee shares no code with the engine: when the two disagree, one of them is wrong.
If you change a rule on purpose, change it here, in the guides and in the engine.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

Square = tuple[int, int]
Board = dict[Square, str]

KNIGHT = [(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)]
DIAGONAL = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
STRAIGHT = [(1, 0), (-1, 0), (0, 1), (0, -1)]
SLIDES = {"b": DIAGONAL, "r": STRAIGHT, "q": DIAGONAL + STRAIGHT}
CORNERS = {(0, 0), (0, 7), (7, 0), (7, 7)}

CASTLING = "O"
PUSH_PROMOTIONS = "rbn"  # Never a queen
MOVE_PROMOTIONS = "qrbn"


def sign(x: int) -> int:
    return (x > 0) - (x < 0)


def on_board(file: int, rank: int) -> bool:
    return 0 <= file < 8 and 0 <= rank < 8


def square(name: str) -> Square:
    return "abcdefgh".index(name[0]), int(name[1]) - 1


def square_name(sq: Square) -> str:
    return "abcdefgh"[sq[0]] + str(sq[1] + 1)


@dataclass(frozen=True)
class Outcome:
    """The position after a move: the pieces, and the rooks that may still castle."""

    board: frozenset[tuple[Square, str]]
    castling: frozenset[Square]


class Position:
    def __init__(self, fen: str) -> None:
        placement, turn, castling, en_passant = fen.split()[:4]
        self.board: Board = {}
        for row, line in enumerate(placement.split("/")):
            file = 0
            for char in line:
                if char.isdigit():
                    file += int(char)
                else:
                    self.board[(file, 7 - row)] = char
                    file += 1
        self.white = turn == "w"
        self.en_passant = None if en_passant == "-" else square(en_passant)
        self.castling = {self._castling_rook(char) for char in castling.replace("-", "")}

    def _castling_rook(self, char: str) -> Square:
        rank = 0 if char.isupper() else 7
        rook = "R" if char.isupper() else "r"
        files = [file for file in range(8) if self.board.get((file, rank)) == rook]
        if char in "Kk":
            return max(files), rank
        if char in "Qq":
            return min(files), rank
        return "abcdefgh".index(char.lower()), rank

    def king(self, board: Board, white: bool) -> Square:
        return next(sq for sq, piece in board.items() if piece == ("K" if white else "k"))

    @staticmethod
    def attacked(board: Board, sq: Square, by_white: bool) -> bool:
        """A push never captures, so only ordinary moves attack."""

        def enemy(piece: str | None, kinds: str) -> bool:
            return piece is not None and piece.isupper() == by_white and piece.lower() in kinds

        file, rank = sq
        if any(enemy(board.get((file + x, rank + y)), "n") for x, y in KNIGHT):
            return True
        if any(enemy(board.get((file + x, rank + y)), "k") for x, y in DIAGONAL + STRAIGHT):
            return True
        pawn_rank = rank - 1 if by_white else rank + 1
        if any(enemy(board.get((file + x, pawn_rank)), "p") for x in (-1, 1)):
            return True
        for directions, kinds in ((DIAGONAL, "bq"), (STRAIGHT, "rq")):
            for x, y in directions:
                f, r = file + x, rank + y
                while on_board(f, r):
                    piece = board.get((f, r))
                    if piece:
                        if enemy(piece, kinds):
                            return True
                        break
                    f, r = f + x, r + y
        return False

    def in_check(self) -> bool:
        return self.attacked(self.board, self.king(self.board, self.white), not self.white)

    def pushed(self, origin: Square, target: Square, chain: bool) -> list | None:
        """Return [(from, to), ...] for the pushed pieces, or None if the push is not allowed."""
        own = self.board[origin].isupper()
        x, y = sign(target[0] - origin[0]), sign(target[1] - origin[1])
        diagonal = x != 0 and y != 0
        here, seen, path = target, {target}, []
        while True:
            if here in CORNERS:
                return None
            if diagonal:  # Only a diagonal push bounces off the edge
                if not 0 <= here[0] + x < 8:
                    x = -x
                if not 0 <= here[1] + y < 8:
                    y = -y
            after = (here[0] + x, here[1] + y)
            if not on_board(*after) or after in seen:
                return None
            path.append((here, after))
            blocker = self.board.get(after)
            if after == origin or blocker is None:
                return path
            if not chain or blocker.isupper() != own:
                return None
            seen.add(after)
            here = after

    def _is_own(self, sq: Square) -> bool:
        piece = self.board.get(sq)
        return piece is not None and piece.isupper() == self.white

    def _is_enemy(self, sq: Square) -> bool:
        return sq in self.board and not self._is_own(sq)

    def _pawn_targets(self, origin: Square) -> list[Square]:
        file, rank = origin
        step = 1 if self.white else -1
        ahead = (file, rank + step)
        targets = []
        if on_board(*ahead):
            targets.append(ahead)
            if ahead not in self.board and rank in ((0, 1) if self.white else (7, 6)):
                targets.append((file, rank + 2 * step))
        targets = [sq for sq in targets if not self._is_enemy(sq)]
        return targets + [
            (file + x, rank + step) for x in (-1, 1) if self._is_enemy((file + x, rank + step))
        ]

    def _targets(self, origin: Square, kind: str) -> list[Square]:
        file, rank = origin
        if kind == "p":
            return self._pawn_targets(origin)
        if kind in "nk":
            steps = KNIGHT if kind == "n" else DIAGONAL + STRAIGHT
            return [(file + x, rank + y) for x, y in steps if on_board(file + x, rank + y)]
        targets = []
        for x, y in SLIDES[kind]:
            f, r = file + x, rank + y
            while on_board(f, r):
                targets.append((f, r))
                if (f, r) in self.board:
                    break
                f, r = f + x, r + y
        return targets

    def moves(self, chain: bool) -> dict[tuple[str, str, str], Outcome]:
        """Legal moves as {(from, to, promotion): outcome}.

        Castling is (king square, rook square, CASTLING).
        """
        last_rank = 7 if self.white else 0
        result: dict[tuple[str, str, str], Outcome] = {}

        def promote(piece: str, to: Square, choice: str) -> str:
            if piece.lower() != "p" or to[1] != last_rank:
                return piece
            return choice.upper() if self.white else choice

        def add(origin, target, choice, board, touched) -> None:
            if self.attacked(board, self.king(board, self.white), not self.white):
                return
            castling = {sq for sq in self.castling if sq not in touched}
            castling = {sq for sq in castling if board.get(sq) == self.board[sq]}
            for white in (True, False):
                king_moved = self.king(board, white) != self.king(self.board, white)
                if king_moved or (choice == CASTLING and white == self.white):
                    castling = {sq for sq in castling if self.board[sq].isupper() != white}
            key = (square_name(origin), square_name(target), choice)
            result[key] = Outcome(frozenset(board.items()), frozenset(castling))

        for origin, piece in self.board.items():
            if not self._is_own(origin):
                continue
            kind = piece.lower()
            for target in self._targets(origin, kind):
                rest = {sq: p for sq, p in self.board.items() if sq != origin}
                if not self._is_own(target):
                    promotes = kind == "p" and target[1] == last_rank
                    for choice in MOVE_PROMOTIONS if promotes else [""]:
                        board = rest | {target: promote(piece, target, choice)}
                        add(origin, target, choice, board, {origin, target})
                    continue
                path = self.pushed(origin, target, chain)
                if path is None:
                    continue
                for here, _ in path:
                    rest.pop(here, None)
                promotes = any(
                    self.board[here].lower() == "p" and to[1] == last_rank for here, to in path
                )
                for choice in PUSH_PROMOTIONS if promotes else [""]:
                    moved = {to: promote(self.board[here], to, choice) for here, to in path}
                    touched = {origin} | {sq for step in path for sq in step}
                    add(origin, target, choice, rest | moved | {target: piece}, touched)
            if kind == "p" and self.en_passant:
                self._add_en_passant(origin, piece, add)
        self._add_castling(add)
        return result

    def _add_en_passant(self, origin: Square, piece: str, add) -> None:
        target = self.en_passant
        assert target is not None
        step = 1 if self.white else -1
        victim = (target[0], target[1] - step)
        beside = abs(target[0] - origin[0]) == 1 and target[1] - origin[1] == step
        enemy_pawn = self.board.get(victim) == ("p" if self.white else "P")
        if beside and enemy_pawn and target not in self.board:
            board = {sq: p for sq, p in self.board.items() if sq not in (origin, victim)}
            add(origin, target, "", board | {target: piece}, {origin, victim, target})

    def _add_castling(self, add) -> None:
        king = self.king(self.board, self.white)
        rank = 0 if self.white else 7
        if self.in_check():
            return

        def between(a: Square, b: Square) -> list[Square]:
            return [(file, rank) for file in range(min(a[0], b[0]), max(a[0], b[0]) + 1)]

        for rook in self.castling:
            if not self._is_own(rook):
                continue
            right = rook[0] > king[0]
            king_to, rook_to = ((6, rank), (5, rank)) if right else ((2, rank), (3, rank))
            rest = {sq: p for sq, p in self.board.items() if sq not in (king, rook)}
            path = between(king, king_to)
            if any(sq in rest for sq in path + between(rook, rook_to)):
                continue
            with_rook = rest | {rook: self.board[rook]}
            if any(
                self.attacked(rest if sq == rook else with_rook, sq, not self.white) for sq in path
            ):
                continue
            board = rest | {king_to: self.board[king], rook_to: self.board[rook]}
            add(king, rook, CASTLING, board, {king, rook, king_to, rook_to})


def shuffled_start(rng: random.Random) -> str:
    """Return a Chess960 starting position, with the rook files as castling rights."""
    while True:
        pieces = rng.sample("RNBQKBNR", 8)
        bishops = [i for i, piece in enumerate(pieces) if piece == "B"]
        rooks = [i for i, piece in enumerate(pieces) if piece == "R"]
        if sum(bishops) % 2 and rooks[0] < pieces.index("K") < rooks[1]:
            row = "".join(pieces)
            rights = "ABCDEFGH"[rooks[1]] + "ABCDEFGH"[rooks[0]]
            return f"{row.lower()}/pppppppp/8/8/8/8/PPPPPPPP/{row} w {rights}{rights.lower()} - 0 1"


def scattered(rng: random.Random) -> str | None:
    """Return a random position, often with crowded edges, or None if it cannot occur."""
    squares = [(file, rank) for file in range(8) for rank in range(8)]
    rng.shuffle(squares)
    if rng.random() < 0.5:
        squares.sort(key=lambda sq: (0 < sq[0] < 7 and 0 < sq[1] < 7) + rng.random() * 0.8)
    board: Board = {squares[0]: "K", squares[1]: "k"}
    for sq in squares[2 : rng.randint(4, 34)]:
        piece = rng.choice("PPPNBRQpppnbrq")
        if sq[1] != {"P": 7, "p": 0}.get(piece):
            board[sq] = piece
    rows = []
    for rank in range(7, -1, -1):
        row = "".join(board.get((file, rank), "1") for file in range(8))
        for run in range(8, 1, -1):
            row = row.replace("1" * run, str(run))
        rows.append(row)
    fen = "/".join(rows) + f" {rng.choice('wb')} - - 0 1"
    position = Position(fen)
    waiting_king = position.king(position.board, not position.white)
    if position.attacked(position.board, waiting_king, position.white):
        return None
    return fen

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import test_logger
from account_api import erase_account
from aiohttp.test_utils import AioHTTPTestCase
from compress import R2C
from const import ERASED_USER_LABEL, ERASED_USER_PREFIX, RESIGN, STARTED
from game import Game
from mongomock_motor import AsyncMongoMockClient
from pychess_global_app_state_utils import get_app_state
from tournament.gdpr import tournament_erased_user
from user import User
from utils import load_game, pgn
from variants import get_server_variant

from server import make_app

test_logger.init_test_logger()

BANZAI = get_server_variant("banzai", False)


def game_doc(game_id: str, white: str, black: str, **extra: object) -> dict:
    return {
        "_id": game_id,
        "us": [white, black],
        "v": BANZAI.code,
        "b": 5,
        "i": 3,
        "m": [BANZAI.move_encoding(move) for move in ("e2e4", "e7e5", "g1f3")],
        "d": datetime(2026, 12, 30, tzinfo=UTC),
        "f": "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2",
        "s": RESIGN,
        "r": R2C["1-0"],
        "y": 0,
        "z": 0,
        **extra,
    }


class GameErasureTestCase(AioHTTPTestCase):
    async def get_application(self):
        return make_app(db_client=AsyncMongoMockClient(tz_aware=True), simple_cookie_storage=True)

    async def tearDownAsync(self):
        await self.client.close()

    async def add_user(self, name: str) -> User:
        app_state = get_app_state(self.app)
        await app_state.db.user.insert_one({"_id": name, "enabled": True, "perfs": {}})
        return await app_state.users.get(name)

    async def test_erased_name_leaves_every_stored_game(self):
        app_state = get_app_state(self.app)
        alice = await self.add_user("alice")
        await app_state.db.game.insert_many(
            [
                game_doc("white", "alice", "bob"),
                game_doc("black", "bob", "alice"),
                game_doc("arena", "alice", "bob", tid="tour1"),
                game_doc("other", "alicent", "bob"),
            ]
        )

        await erase_account(app_state, alice)

        games = {doc["_id"]: doc async for doc in app_state.db.game.find()}
        self.assertEqual(4, len(games))
        self.assertTrue(games["white"]["us"][0].startswith(ERASED_USER_PREFIX))
        self.assertEqual("bob", games["white"]["us"][1])
        self.assertEqual("bob", games["black"]["us"][0])
        self.assertTrue(games["black"]["us"][1].startswith(ERASED_USER_PREFIX))
        # Two games of the same person must not be linkable to each other...
        self.assertNotEqual(games["white"]["us"][0], games["black"]["us"][1])
        # ...but a tournament keeps matching its own anonymised player.
        self.assertEqual(tournament_erased_user("tour1", "alice"), games["arena"]["us"][0])
        self.assertEqual(["alicent", "bob"], games["other"]["us"])
        self.assertEqual(3, len(games["white"]["m"]))
        self.assertEqual(R2C["1-0"], games["white"]["r"])

    async def test_cached_game_is_reloaded_without_the_name(self):
        app_state = get_app_state(self.app)
        alice = await self.add_user("alice")
        await self.add_user("bob")
        await app_state.db.game.insert_one(game_doc("cachedGm", "alice", "bob"))
        before = await load_game(app_state, "cachedGm")
        self.assertEqual("alice", before.wplayer.username)

        await erase_account(app_state, alice)

        after = await load_game(app_state, "cachedGm")
        self.assertTrue(after.wplayer.username.startswith(ERASED_USER_PREFIX))
        self.assertEqual("bob", after.bplayer.username)
        self.assertNotIn("alice", after.browser_title)
        self.assertIn(ERASED_USER_LABEL, after.browser_title)
        self.assertEqual(["e2e4", "e7e5", "g1f3"], after.board.move_stack)

        response = await self.client.get("/cachedGm")
        self.assertEqual(200, response.status)
        self.assertNotIn("alice", await response.text())

    async def test_pgn_shows_a_readable_name(self):
        app_state = get_app_state(self.app)
        alice = await self.add_user("alice")
        await app_state.db.game.insert_one(game_doc("pgn", "alice", "bob"))

        await erase_account(app_state, alice)

        text = pgn(await app_state.db.game.find_one({"_id": "pgn"}))
        self.assertIn(f'[White "{ERASED_USER_LABEL}"]', text)
        self.assertIn('[Black "bob"]', text)

    async def test_leaderboard_and_head_to_head_scores_are_removed(self):
        app_state = get_app_state(self.app)
        alice = await self.add_user("alice")
        scores = {"alice|": 1800, "alicent|": 1700, "bob|GM": 1600}
        app_state.highscore["banzai"].update(scores)
        await app_state.db.highscore.insert_one({"_id": "banzai", "scores": scores})
        await app_state.db.crosstable.insert_many(
            [
                {"_id": key, "s1": 10, "s2": 0, "r": []}
                for key in ("alice/bob", "aaron/alice", "alicent/bob", "Malice/bob")
            ]
        )

        await erase_account(app_state, alice)

        self.assertEqual({"alicent|", "bob|GM"}, set(app_state.highscore["banzai"]))
        saved = await app_state.db.highscore.find_one({"_id": "banzai"})
        self.assertEqual({"alicent|": 1700, "bob|GM": 1600}, saved["scores"])
        self.assertEqual(
            {"alicent/bob", "Malice/bob"}, set(await app_state.db.crosstable.distinct("_id"))
        )

    async def test_running_game_is_resigned_first(self):
        app_state = get_app_state(self.app)
        alice = await self.add_user("alice")
        bob = await self.add_user("bob")
        game = Game(app_state, "live", "banzai", "", alice, bob, base=5, inc=3)
        game.status = STARTED
        app_state.games["live"] = game
        await app_state.db.game.insert_one(
            game_doc("live", "alice", "bob", s=STARTED, r=R2C["*"], m=[])
        )
        for move in ("e2e4", "e7e5", "g1f3"):
            game.board.push(move)

        with patch("game_erasure.round_broadcast", new=AsyncMock()) as broadcast:
            await erase_account(app_state, alice)

        broadcast.assert_awaited_once()
        self.assertEqual("0-1", game.result)
        self.assertNotIn("live", app_state.games)
        doc = await app_state.db.game.find_one({"_id": "live"})
        self.assertEqual(RESIGN, doc["s"])
        self.assertTrue(doc["us"][0].startswith(ERASED_USER_PREFIX))
        self.assertEqual("bob", doc["us"][1])
        user_doc = await app_state.db.user.find_one({"_id": "alice"})
        self.assertEqual({}, user_doc["perfs"])

    async def test_erased_player_has_no_public_profile(self):
        response = await self.client.get(f"/@/{ERASED_USER_PREFIX}0123456789ab")
        self.assertEqual(404, response.status)

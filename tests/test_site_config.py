from __future__ import annotations

import unittest

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from middlewares import disabled_pages
from routes import get_routes, post_routes
from site_config import is_disabled_path
from yarl import URL

CLOSED = (
    "/api",
    "/api/account",
    "/api/account/playing",
    "/api/bot/account/upgrade",
    "/api/bot/game/abcd1234/move/e2e4",
    "/api/bot/game/stream/abcd1234",
    "/api/catalogued-variants",
    "/api/catalogued-variants/mine",
    "/api/catalogued-variants/x/board",
    "/api/challenge/abcd1234/accept",
    "/api/challenge/abcd1234/decline",
    "/api/challenge/someone",
    "/api/forum/categs",
    "/api/forum/general/topic",
    "/api/games/search",
    "/api/oauth/account",
    "/api/stream/event",
    "/api/token",
    "/api/token/test",
    "/oauth",
    "/oauth/consent",
    "/oauth/consent/",
    "/twitch",
    "/wss",
)

OPEN = (
    "/",
    "/api/bot-challenges/abcd1234",
    "/api/challenge/seek/x/accept",
    "/api/challenge/seek/x/cancel",
    "/api/challenge/seek/x/decline",
    "/api/games",
    "/api/games/banzai",
    "/api/inbox/threads",
    "/api/report/create",
    "/api/stats",
    "/login/google",
    "/login/lichess",
    "/oauth/google",
    "/oauth/lichess",
    "/report",
    "/wsl",
    "/wsr/abcd1234",
)


class SiteConfigTestCase(unittest.IsolatedAsyncioTestCase):
    def test_unused_features_are_closed(self):
        for path in CLOSED:
            with self.subTest(path=path):
                self.assertTrue(is_disabled_path(path))

    def test_features_in_use_stay_open(self):
        for path in OPEN:
            with self.subTest(path=path):
                self.assertFalse(is_disabled_path(path))

    def test_paths_under_test_belong_to_real_routes(self):
        """A misspelled path above would pass without proving anything."""
        router = web.UrlDispatcher()
        for path, _handler in (*get_routes, *post_routes):
            router.add_resource(path)
        for path in (*CLOSED, *OPEN):
            if path.endswith("/") and path != "/":
                continue
            with self.subTest(path=path):
                self.assertTrue(
                    any(resource._match(path) is not None for resource in router.resources())
                )

    async def test_unusual_spellings_do_not_open_a_closed_path(self):
        async def reached(_request: web.Request) -> web.Response:
            return web.Response(text="reached")

        app = web.Application(middlewares=[disabled_pages])
        app.router.add_get("/twitch", reached)
        app.router.add_get("/api/forum/categs", reached)
        app.router.add_get("/api/challenge/{username}", reached)
        app.router.add_get("/api/stats", reached)
        async with TestClient(TestServer(app)) as client:
            for path in (
                "/twitch",
                "/%74witch",
                "/twitch?x=1",
                "/api/%66orum/categs",
                "/api/challenge/%73omeone",
                "/api/challenge/seek%2Fx",
            ):
                with self.subTest(path=path):
                    response = await client.get(URL(path, encoded=True))
                    self.assertNotIn("reached", await response.text())
            response = await client.get("/api/stats")
            self.assertEqual(await response.text(), "reached")


if __name__ == "__main__":
    unittest.main()

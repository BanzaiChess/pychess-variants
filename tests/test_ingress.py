import json
import re
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import settings
from admin import ban
from aiohttp import web
from aiohttp.test_utils import AioHTTPTestCase, TestClient, TestServer
from const import T_STARTED
from ingress import INGRESS_HEADER, PrivilegedNames, current_ingress, ingress_middleware
from mongomock_motor import AsyncMongoMockClient
from pychess_global_app_state_utils import get_app_state
from routes import get_routes, post_routes
from typedefs import request_protection_state_key
from user import User

from server import make_app

ADMIN_PREFIXES = ("/admin", "/api/admin", "/reports", "/api/reports", "/mod/", "/api/mod/")
NOT_TAILSCALE = (
    None,
    "public",
    "internal",
    "fishnet",
    "",
    "Tailscale",
    "tailscale,public",
    "altro",
)


def headers(ingress):
    return {} if ingress is None else {INGRESS_HEADER: ingress}


def concrete(path):
    path = path.replace("{reportId:[0-9a-fA-F]{24}}", "0" * 24)
    path = path.replace("{action}", "highscore" if "operations" in path else "shadowban")
    path = path.replace("{username}", "alice")
    return re.sub(r"\{(?:[^{}]|\{[^}]*\})*\}", "abcd1234", path)


def admin_paths(routes):
    return [concrete(p) for p, _ in routes if p.startswith(ADMIN_PREFIXES)]


class PrivilegedNamesTestCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        names = PrivilegedNames(["", " Mod ", "Anna"], enforced=True)

        async def show(request):
            return web.json_response(
                {
                    "ingress": current_ingress(),
                    "names": list(names),
                    "len": len(names),
                    "contains": "Mod" in names,
                }
            )

        app = web.Application(middlewares=[ingress_middleware])
        app.router.add_get("/", show)
        self.client = TestClient(TestServer(app))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()

    async def ask(self, header_list):
        async with self.client.get("/", headers=header_list) as response:
            return await response.json()

    async def test_names_are_visible_only_from_tailscale(self):
        seen = await self.ask({INGRESS_HEADER: "tailscale"})
        self.assertEqual(seen["names"], ["Mod", "Anna"])
        self.assertTrue(seen["contains"])
        for ingress in NOT_TAILSCALE:
            with self.subTest(ingress=ingress):
                seen = await self.ask(headers(ingress))
                self.assertEqual((seen["names"], seen["len"], seen["contains"]), ([], 0, False))

    async def test_repeated_header_grants_nothing(self):
        for pair in (("tailscale", "public"), ("public", "tailscale"), ("tailscale", "tailscale")):
            with self.subTest(pair=pair):
                seen = await self.ask([(INGRESS_HEADER, value) for value in pair])
                self.assertIsNone(seen["ingress"])
                self.assertEqual(seen["names"], [])

    async def test_privilege_does_not_survive_on_a_reused_connection(self):
        for ingress, expected in (("tailscale", 2), ("public", 0), ("tailscale", 2), (None, 0)):
            self.assertEqual((await self.ask(headers(ingress)))["len"], expected)

    async def test_outside_a_request_nothing_is_granted(self):
        self.assertEqual(list(PrivilegedNames(["Mod"], enforced=True)), [])

    async def test_not_enforced_keeps_the_plain_list(self):
        self.assertEqual(list(PrivilegedNames(["Mod"], enforced=False)), ["Mod"])

    async def test_empty_configuration_has_no_empty_admin(self):
        names = PrivilegedNames("".split(","), enforced=False)
        self.assertEqual(list(names), [])
        self.assertNotIn("", names)


class AdminIngressTestCase(AioHTTPTestCase):
    async def get_application(self):
        return make_app(db_client=AsyncMongoMockClient(tz_aware=True), simple_cookie_storage=True)

    async def asyncSetUp(self):
        for name, value in (("_names", ("mod",)), ("_enforced", True)):
            patcher = patch.object(settings.ADMINS, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        await super().asyncSetUp()
        app_state = get_app_state(self.app)
        app_state.users["mod"] = User(app_state, username="mod")
        await app_state.db.user.insert_many([{"_id": "mod"}, {"_id": "alice"}])
        session = {"session": {"user_name": "mod"}, "created": int(time.time())}
        self.client.session.cookie_jar.update_cookies({"AIOHTTP_SESSION": json.dumps(session)})

    async def tearDownAsync(self):
        await self.client.close()

    def request_headers(self, ingress):
        return {**headers(ingress), "Origin": str(self.client.make_url("/")).rstrip("/")}

    async def status(self, method, path, ingress):
        self.app[request_protection_state_key].__init__()  # the test is not a crawler
        response = await self.client.request(
            method, path, headers=self.request_headers(ingress), allow_redirects=False
        )
        return response.status

    async def test_every_admin_route_is_refused_outside_tailscale(self):
        paths = [("GET", p) for p in admin_paths(get_routes)]
        paths += [("POST", p) for p in admin_paths(post_routes)]
        self.assertGreater(len(paths), 18)
        for method, path in paths:
            for ingress in (None, "public", "internal"):
                with self.subTest(path=path, ingress=ingress):
                    self.assertEqual(await self.status(method, path, ingress), 403)

    async def test_admin_routes_answer_from_tailscale(self):
        paths = [("GET", p) for p in admin_paths(get_routes)]
        paths += [("POST", p) for p in admin_paths(post_routes)]
        for method, path in paths:
            with self.subTest(path=path):
                self.assertNotIn(await self.status(method, path, "tailscale"), (401, 403, 429, 500))

    async def test_admin_button_follows_the_ingress(self):
        for ingress, visible in (("tailscale", True), ("public", False)):
            response = await self.client.get("/about", headers=headers(ingress))
            self.assertEqual('id="btn-mod"' in await response.text(), visible, ingress)

    async def test_tournament_socket_keeps_the_ingress_it_was_opened_from(self):
        for ingress, aborted in (("public", 0), ("tailscale", 1)):
            tournament = SimpleNamespace(id="t1234567", status=T_STARTED, abort=AsyncMock())
            with patch("tournament.wst.load_tournament", AsyncMock(return_value=tournament)):
                ws = await self.client.ws_connect("/wst", headers=self.request_headers(ingress))
                await ws.send_json({"type": "abort_tournament", "tournamentId": "t1234567"})
                if not aborted:
                    message = await ws.receive_json(timeout=5)
                    self.assertEqual(message["message"], "Permission denied")
                else:
                    await ws.send_str("/n")
                    while not tournament.abort.await_count:
                        await ws.receive(timeout=5)
                await ws.close()
            self.assertEqual(tournament.abort.await_count, aborted, ingress)

    async def test_admin_cannot_be_banned_from_any_ingress(self):
        app_state = get_app_state(self.app)
        self.assertFalse(await ban(app_state, "mod"))
        self.assertTrue((await app_state.db.user.find_one({"_id": "mod"})).get("enabled", True))

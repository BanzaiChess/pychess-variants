from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import settings
from aiohttp.test_utils import AioHTTPTestCase
from mongomock_motor import AsyncMongoMockClient
from pychess_global_app_state_utils import get_app_state
from user import User

import server as server_module
from server import make_app

SHOW = (
    "import settings; print(list(settings.ADMINS.all_names), settings.PROD, "
    "settings.ALLOWED_ORIGINS)"
)


def start(**env: str) -> subprocess.CompletedProcess[str]:
    """Read the settings in a new process, as the site does when it starts."""
    keep = {k: v for k, v in os.environ.items() if k in ("PATH", "PYTHONPATH", "HOME")}
    return subprocess.run(
        [sys.executable, "-c", SHOW],
        env={**keep, **env},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


class SettingsTestCase(unittest.TestCase):
    def test_public_site_with_admins_refuses_to_start_without_protection(self):
        for env in ({}, {"PROD": "True"}, {"PROD": "1"}, {"PROD": "false"}):
            for names in ({"ADMINS": "Mod"}, {"TOURNAMENT_DIRECTORS": "Mod"}):
                with self.subTest(env=env, names=names):
                    result = start(URI="https://example.org", **names, **env)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("PROD=true", result.stderr)

    def test_other_configurations_start(self):
        for env in (
            {"URI": "https://example.org", "ADMINS": "Mod", "PROD": "true"},
            {"URI": "https://example.org", "ADMINS": " , "},
            {"URI": "https://example.org"},
            {"ADMINS": "Mod"},
            {"URI": "http://localhost:8080", "ADMINS": "Mod"},
        ):
            with self.subTest(env=env):
                result = start(**env)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_no_other_site_is_allowed_unless_configured(self):
        self.assertTrue(start().stdout.strip().endswith(" []"))
        self.assertTrue(start(ALLOWED_ORIGINS="").stdout.strip().endswith(" []"))
        out = start(ALLOWED_ORIGINS=" https://a.example, ,https://b.example").stdout
        self.assertIn("['https://a.example', 'https://b.example']", out)


class _SiteTestCase(AioHTTPTestCase):
    origins: tuple[str, ...] = ()

    async def get_application(self):
        with patch.object(server_module, "ALLOWED_ORIGINS", self.origins):
            return make_app(
                db_client=AsyncMongoMockClient(tz_aware=True), simple_cookie_storage=True
            )

    async def tearDownAsync(self):
        await self.client.close()


class CrossOriginTestCase(_SiteTestCase):
    async def test_no_permission_and_the_site_still_answers(self):
        response = await self.client.get("/about", headers={"Origin": "https://example.org"})
        self.assertEqual(response.status, 200)
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)


class ConfiguredOriginTestCase(_SiteTestCase):
    origins = ("https://example.org",)

    async def test_a_configured_site_still_works(self):
        response = await self.client.get("/about", headers={"Origin": "https://example.org"})
        self.assertEqual(response.headers.get("Access-Control-Allow-Origin"), "https://example.org")


class CloseAccountTestCase(_SiteTestCase):
    async def close_account(self, username: str, ingress: str) -> tuple[int, bool]:
        app_state = get_app_state(self.app)
        user = app_state.users[username] = User(app_state, username=username)
        await app_state.db.user.delete_many({"_id": username})
        await app_state.db.user.insert_one({"_id": username, "enabled": True})
        session = {"session": {"user_name": username}, "created": int(time.time())}
        self.client.session.cookie_jar.update_cookies({"AIOHTTP_SESSION": json.dumps(session)})
        with (
            patch.object(settings.ADMINS, "_names", ("Mod",)),
            patch.object(settings.ADMINS, "_enforced", True),
        ):
            response = await self.client.post(
                "/account/close",
                data={"confirm_username": username, "understand": "on"},
                headers={
                    "Origin": str(self.client.make_url("/")).rstrip("/"),
                    "X-Banzai-Ingress": ingress,
                },
                allow_redirects=False,
            )
        doc = await app_state.db.user.find_one({"_id": username})
        self.assertEqual(user.enabled, doc["enabled"])
        return response.status, doc["enabled"]

    async def test_admin_cannot_be_closed_from_any_address(self):
        for ingress in ("public", "internal", "tailscale"):
            with self.subTest(ingress=ingress):
                self.assertEqual(await self.close_account("Mod", ingress), (403, True))

    async def test_players_can_still_close_their_account(self):
        self.assertEqual(await self.close_account("alice", "public"), (302, False))


if __name__ == "__main__":
    unittest.main()

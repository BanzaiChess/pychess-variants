import json
import time
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from aiohttp.test_utils import AioHTTPTestCase
from ingress import INGRESS_HEADER
from mongomock_motor import AsyncMongoMockClient
from pychess_global_app_state_utils import get_app_state
from settings import URI
from test_login import FakeClientSession
from user import User

from server import make_app

ADMIN_URI = "https://admin.example.ts.net"


class SiteUriTestCase(AioHTTPTestCase):
    async def get_application(self):
        return make_app(db_client=AsyncMongoMockClient(tz_aware=True), simple_cookie_storage=True)

    async def asyncSetUp(self):
        patcher = patch("site_uri.ADMIN_URI", ADMIN_URI)
        patcher.start()
        self.addCleanup(patcher.stop)
        FakeClientSession.requests.clear()
        await super().asyncSetUp()

    async def tearDownAsync(self):
        await self.client.close()

    async def get(self, path, ingress=None, **headers):
        if ingress is not None:
            headers[INGRESS_HEADER] = ingress
        return await self.client.get(path, headers=headers, allow_redirects=False)

    async def oauth_query(self, ingress=None, **headers):
        response = await self.get("/oauth/google", ingress, **headers)
        self.assertEqual(response.status, 302)
        return parse_qs(urlparse(response.headers["Location"]).query)

    async def test_login_returns_to_the_address_it_started_from(self):
        for ingress, base in (("tailscale", ADMIN_URI), ("public", URI), (None, URI)):
            with self.subTest(ingress=ingress):
                query = await self.oauth_query(ingress)
                self.assertEqual(query["redirect_uri"], [base + "/oauth/google"])

    async def test_code_exchange_repeats_the_same_return_address(self):
        for ingress, base in (("tailscale", ADMIN_URI), ("public", URI)):
            with self.subTest(ingress=ingress):
                state = (await self.oauth_query(ingress))["state"][0]
                with patch("login.aiohttp.ClientSession", FakeClientSession):
                    response = await self.get(f"/oauth/google?code=abc&state={state}", ingress)
                self.assertEqual(response.headers["Location"], "/login/google")
                self.assertEqual(
                    FakeClientSession.requests[-1]["redirect_uri"], base + "/oauth/google"
                )

    async def test_forged_host_never_reaches_the_return_address(self):
        for ingress, base in (("tailscale", ADMIN_URI), ("public", URI)):
            query = await self.oauth_query(ingress, Host="evil.example")
            self.assertEqual(query["redirect_uri"], [base + "/oauth/google"])

    async def test_without_admin_address_tailscale_uses_the_public_one(self):
        with patch("site_uri.ADMIN_URI", ""):
            query = await self.oauth_query("tailscale")
        self.assertEqual(query["redirect_uri"], [URI + "/oauth/google"])

    async def test_internal_address_sends_login_to_the_public_site(self):
        for path in ("/login/google", "/login/lichess", "/oauth/google", "/login"):
            with self.subTest(path=path):
                response = await self.get(path, "internal")
                self.assertEqual(response.headers["Location"], URI + "/#login")

    async def test_links_stay_on_the_current_address(self):
        for ingress, base in (("tailscale", ADMIN_URI), ("public", URI)):
            with self.subTest(ingress=ingress):
                body = await (await self.get("/players", ingress)).text()
                self.assertIn(f'data-home="{base}"', body)
                body = await (await self.get("/tournaments", ingress)).text()
                self.assertIn(f'data-home="{base}"', body)

    async def change_language(self, ingress, origin):
        return await self.client.post(
            "/translation/select",
            data={"lang": "it"},
            headers={INGRESS_HEADER: ingress, "Origin": origin, "Referer": origin + "/about"},
            allow_redirects=False,
        )

    def sign_in(self):
        app_state = get_app_state(self.app)
        app_state.users["mod"] = User(app_state, username="mod")
        session = {"session": {"user_name": "mod"}, "created": int(time.time())}
        self.client.session.cookie_jar.update_cookies({"AIOHTTP_SESSION": json.dumps(session)})

    async def test_changing_language_stays_on_the_current_address(self):
        self.sign_in()
        response = await self.change_language("tailscale", ADMIN_URI)
        self.assertEqual((response.status, response.headers["Location"]), (302, "/about"))

    async def test_private_address_refuses_requests_from_the_public_site(self):
        self.sign_in()
        response = await self.change_language("tailscale", "https://banzaichess.page")
        self.assertEqual(response.status, 403)
        with patch("site_uri.URI", "https://banzaichess.page"):
            response = await self.change_language("tailscale", "https://banzaichess.page")
            self.assertEqual(response.status, 403)
            response = await self.change_language("public", "https://banzaichess.page")
            self.assertEqual(response.status, 302)

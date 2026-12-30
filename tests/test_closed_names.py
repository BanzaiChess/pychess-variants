from __future__ import annotations

from pychess_global_app_state_utils import get_app_state
from test_login import LoginRouteTestCase as _Base


class ClosedNamesTestCase(_Base):
    """Nobody could block a player whose name makes /api/{name}/block a closed address."""

    async def register(self, name: str):
        self.set_session_data({"oauth_id": "id-" + name, "oauth_provider": "google"})
        headers = {"Origin": str(self.client.make_url("/")).rstrip("/")}
        check = await self.client.post(
            "/api/check-username", json={"username": name}, headers=headers
        )
        confirm = await self.client.post(
            "/api/confirm-username", json={"username": name}, headers=headers
        )
        return (await check.json())["available"], confirm.status

    async def test_names_of_closed_addresses_cannot_be_registered(self):
        for name in ("forum", "bot", "Token", "challenge", "Mod", "reports", "ADMIN"):
            with self.subTest(name=name):
                self.assertEqual(await self.register(name), (False, 400))
                user = await get_app_state(self.app).db.user.find_one({"_id": name})
                self.assertIsNone(user)

    async def test_similar_names_can_be_registered(self):
        for name in ("botanic", "modesto", "my-forum"):
            with self.subTest(name=name):
                self.assertEqual(await self.register(name), (True, 200))


# only the tests above, not the inherited ones
for _name in [n for n in dir(_Base) if n.startswith("test_")]:
    setattr(ClosedNamesTestCase, _name, None)
del _Base

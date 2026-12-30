"""System messages and automatic tournaments come from Banzai Chess, not from PyChess."""

import unittest
from pathlib import Path

import test_logger
from aiohttp.test_utils import AioHTTPTestCase
from const import SYSTEM_USER, reserved
from inbox_api import inbox_error_code, send_system_inbox_messages
from mongomock_motor import AsyncMongoMockClient
from pychess_global_app_state_utils import get_app_state

from server import make_app

test_logger.init_test_logger()

SERVER = Path(__file__).resolve().parent.parent / "server"


class SystemUserTestCase(AioHTTPTestCase):
    async def get_application(self):
        return make_app(db_client=AsyncMongoMockClient(tz_aware=True), simple_cookie_storage=True)

    async def tearDownAsync(self):
        await self.client.close()

    async def test_system_message_is_signed_by_banzai_chess(self):
        app_state = get_app_state(self.app)
        await app_state.db.user.insert_one({"_id": "alice", "enabled": True, "perfs": {}})

        await send_system_inbox_messages(app_state, ["alice"], "hello")

        message = await app_state.db.inbox_msg.find_one({"text": "hello"})
        self.assertEqual("BanzaiChess", message["from"])
        self.assertIn("BanzaiChess", app_state.users)

    async def test_errors_of_the_system_account_are_still_recognised(self):
        self.assertEqual(
            "system_user_no_messages",
            inbox_error_code(f"{SYSTEM_USER} doesn't accept new messages."),
        )


class SystemUserNameTestCase(unittest.TestCase):
    def test_nobody_can_register_as_the_site(self):
        for name in ("BanzaiChess", "banzaichess", "Banzai-Chess", "banzai_chess", "PyChess"):
            with self.subTest(name=name):
                self.assertTrue(reserved(name))
        self.assertFalse(reserved("banzai-fan"))

    def test_the_name_is_written_in_one_place(self):
        for path in ("puzzle.py", "pychess_global_app_state.py", *SERVER.glob("tournament/*.py")):
            with self.subTest(path=str(path)):
                self.assertFalse('"PyChess"' in (SERVER / path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

import json
import re
import time
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import retention
from aiohttp.test_utils import AioHTTPTestCase
from mongomock_motor import AsyncMongoMockClient
from pychess_global_app_state_utils import get_app_state

from server import make_app

NOW = datetime(2030, 6, 15, 12, tzinfo=UTC)


def ago(days: int) -> datetime:
    return NOW - timedelta(days=days)


class RetentionTestCase(AioHTTPTestCase):
    async def get_application(self):
        return make_app(db_client=AsyncMongoMockClient(tz_aware=True), simple_cookie_storage=True)

    async def tearDownAsync(self):
        await self.client.close()

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.app_state = get_app_state(self.app)
        self.db = self.app_state.db
        self.enterContext(patch("retention.ADMINS", ["Boss"]))

    async def add_user(self, name, seen, games=0, **extra):
        await self.db.user.insert_one(
            {
                "_id": name,
                "enabled": True,
                "oauth_id": f"id-{name}",
                "oauth_provider": "google",
                "count": {"game": games},
                "perfs": {},
                "pperfs": {},
                "createdAt": ago(3000),
                **({"lastSeenAt": seen} if seen else {}),
                **extra,
            }
        )

    async def erased(self):
        return {doc["_id"] async for doc in self.db.user.find({"gdprErasedAt": {"$exists": True}})}

    async def test_accounts_expire_by_last_access_and_play(self):
        await self.add_user("idle", ago(370))
        await self.add_user("idlerecent", ago(360))
        await self.add_user("player", ago(1100), games=3)
        await self.add_user("playerrecent", ago(1090), games=3)
        await retention.apply_retention(self.app_state, NOW)
        self.assertEqual({"idle", "player"}, await self.erased())
        doc = await self.db.user.find_one({"_id": "idle"})
        self.assertFalse(doc["enabled"])
        self.assertEqual("", doc["oauth_id"])
        self.assertNotIn("lastSeenAt", doc)

    async def test_a_stored_game_counts_even_if_the_counter_is_zero(self):
        await self.add_user("quiet", ago(400))
        await self.db.game.insert_one({"_id": "abcd1234", "us": ["quiet", "other"]})
        await retention.apply_retention(self.app_state, NOW)
        self.assertEqual(set(), await self.erased())

    async def test_protected_accounts_are_never_erased(self):
        await self.add_user("boss", ago(2000))
        await self.add_user("robot", ago(2000), title="BOT")
        await self.add_user("internal", ago(2000), oauth_id="", oauth_provider="")
        await self.add_user("banned", ago(2000), enabled=False)
        await self.add_user("shadow", ago(2000), shadowban=True)
        await retention.apply_retention(self.app_state, NOW)
        self.assertEqual(set(), await self.erased())

    async def test_an_account_closed_by_its_owner_still_expires(self):
        await self.add_user("leaver", ago(400), enabled=False, closeType="self")
        await retention.apply_retention(self.app_state, NOW)
        self.assertEqual({"leaver"}, await self.erased())

    async def test_accounts_without_a_date_start_counting_now(self):
        await self.add_user("old", None)
        await retention.apply_retention(self.app_state, NOW)
        self.assertEqual(set(), await self.erased())
        self.assertEqual(NOW, (await self.db.user.find_one({"_id": "old"}))["lastSeenAt"])

    async def test_too_many_expired_accounts_erase_none(self):
        for i in range(retention.MAX_ACCOUNTS_PER_RUN + 1):
            await self.add_user(f"idle{i}", ago(400))
        with self.assertLogs("retention", "ERROR"):
            await retention.apply_retention(self.app_state, NOW)
        self.assertEqual(set(), await self.erased())

    async def test_an_access_during_the_run_saves_the_account(self):
        await self.add_user("idle", ago(400))
        real = retention.expired_accounts

        async def expired_then_seen(app_state, now):
            names = await real(app_state, now)
            await self.db.user.update_one({"_id": "idle"}, {"$set": {"lastSeenAt": NOW}})
            return names

        with patch("retention.expired_accounts", expired_then_seen):
            await retention.apply_retention(self.app_state, NOW)
        self.assertEqual(set(), await self.erased())

    async def test_messages_expire_with_the_whole_conversation(self):
        for tid, last in (("a:b", 370), ("a:c", 10)):
            await self.db.inbox_thread.insert_one(
                {"_id": tid, "users": tid.split(":"), "updatedAt": ago(last)}
            )
            await self.db.inbox_msg.insert_many(
                [
                    {"_id": f"{tid}-old", "tid": tid, "createdAt": ago(700)},
                    {"_id": f"{tid}-new", "tid": tid, "createdAt": ago(last)},
                ]
            )
        await retention.apply_retention(self.app_state, NOW)
        self.assertEqual(["a:c"], await self.db.inbox_thread.distinct("_id"))
        self.assertEqual({"a:c-old", "a:c-new"}, set(await self.db.inbox_msg.distinct("_id")))

    async def test_only_closed_reports_and_old_moderation_records_expire(self):
        await self.db.user_report.insert_many(
            [
                {"_id": "open", "status": "open", "createdAt": ago(2000)},
                {"_id": "closed", "status": "processed", "processedAt": ago(370)},
                {"_id": "recent", "status": "processed", "processedAt": ago(300)},
            ]
        )
        await self.db.mod_log.insert_many(
            [{"_id": "old", "createdAt": ago(740)}, {"_id": "new", "createdAt": ago(720)}]
        )
        await retention.apply_retention(self.app_state, NOW)
        self.assertEqual({"open", "recent"}, set(await self.db.user_report.distinct("_id")))
        self.assertEqual(["new"], await self.db.mod_log.distinct("_id"))

    async def test_one_failing_step_does_not_stop_the_others(self):
        await self.db.mod_log.insert_one({"_id": "old", "createdAt": ago(740)})
        with (
            patch("retention.erase_expired_accounts", side_effect=RuntimeError("boom")),
            self.assertLogs("retention", "ERROR"),
        ):
            await retention.apply_retention(self.app_state, NOW)
        self.assertEqual(0, await self.db.mod_log.count_documents({}))

    async def test_visiting_while_logged_in_records_the_access_once_a_day(self):
        await self.add_user("alice", ago(100))
        self.client.session.cookie_jar.update_cookies(
            {
                "AIOHTTP_SESSION": json.dumps(
                    {"session": {"user_name": "alice"}, "created": int(time.time())}
                )
            }
        )
        with patch("retention.utc_now", return_value=NOW):
            await self.client.get("/about")
        self.assertEqual(NOW, (await self.db.user.find_one({"_id": "alice"}))["lastSeenAt"])
        with patch("retention.utc_now", return_value=NOW + timedelta(hours=1)):
            await self.client.get("/about")
        self.assertEqual(NOW, (await self.db.user.find_one({"_id": "alice"}))["lastSeenAt"])
        later = NOW + timedelta(hours=25)
        with patch("retention.utc_now", return_value=later):
            await self.client.get("/about")
        self.assertEqual(later, (await self.db.user.find_one({"_id": "alice"}))["lastSeenAt"])

    async def test_a_failed_record_never_breaks_the_page(self):
        await self.add_user("alice", ago(100))
        self.client.session.cookie_jar.update_cookies(
            {
                "AIOHTTP_SESSION": json.dumps(
                    {"session": {"user_name": "alice"}, "created": int(time.time())}
                )
            }
        )
        with (
            patch("retention.record_access", side_effect=RuntimeError("database down")),
            self.assertLogs("retention", "ERROR"),
        ):
            self.assertEqual(200, (await self.client.get("/about")).status)

    async def test_an_erased_account_does_not_get_a_new_date(self):
        await self.add_user("gone", None, gdprErasedAt=ago(5))
        user = await self.app_state.users.get("gone")
        await retention.record_access(self.app_state, user)
        self.assertNotIn("lastSeenAt", await self.db.user.find_one({"_id": "gone"}))


class RetentionPolicyTextTestCase(unittest.TestCase):
    def test_every_privacy_policy_states_the_periods_in_use(self):
        months = sorted(
            round(period / retention.YEAR * 12)
            for period in (
                retention.NEVER_PLAYED_ACCOUNT_KEPT,
                retention.PLAYER_ACCOUNT_KEPT,
                retention.MESSAGES_KEPT,
                retention.CLOSED_REPORTS_KEPT,
                retention.MODERATION_LOG_KEPT,
            )
        )
        docs = Path(__file__).resolve().parent.parent / "static" / "docs"
        policies = sorted(docs.glob("**/privacy.md"))
        self.assertEqual(6, len(policies))
        for policy in policies:
            with self.subTest(policy=policy.parent.name):
                stated = re.findall(r"(\d+) (?:m[eo]|Monate)", policy.read_text(encoding="utf-8"))
                self.assertEqual(months, sorted(int(number) for number in stated))

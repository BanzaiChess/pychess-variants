"""Delete personal data when the periods stated in the privacy policy have passed.

Keep the periods in step with static/docs/**/privacy.md.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import aiohttp_session
from aiohttp import web
from pychess_global_app_state_utils import get_app_state
from settings import ADMINS

if TYPE_CHECKING:
    from pychess_global_app_state import PychessGlobalAppState
    from user import User

log = logging.getLogger(__name__)
Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]

YEAR = timedelta(days=365)
MESSAGES_KEPT = YEAR
CLOSED_REPORTS_KEPT = YEAR
MODERATION_LOG_KEPT = 2 * YEAR
NEVER_PLAYED_ACCOUNT_KEPT = YEAR
PLAYER_ACCOUNT_KEPT = 3 * YEAR

# Erasure cannot be undone: more expired accounts than this points to a fault, not to idle users.
MAX_ACCOUNTS_PER_RUN = 20
ACCESS_RECORD_INTERVAL = timedelta(days=1)
FIRST_RUN_DELAY = 10 * 60
RUN_INTERVAL = 24 * 60 * 60


def utc_now() -> datetime:
    return datetime.now(UTC)


async def record_access(app_state: PychessGlobalAppState, user: User) -> None:
    """Remember when a registered user last visited, writing at most once a day."""
    if user.anon or app_state.db is None:
        return
    now = utc_now()
    if user.access_recorded_at is not None and (
        now - user.access_recorded_at < ACCESS_RECORD_INTERVAL
    ):
        return
    await app_state.db.user.update_one(
        {"_id": user.username, "gdprErasedAt": {"$exists": False}}, {"$set": {"lastSeenAt": now}}
    )
    user.access_recorded_at = now


@web.middleware
async def record_access_middleware(request: web.Request, handler: Handler) -> web.StreamResponse:
    """Runs after session_security_middleware, which drops sessions that are no longer valid."""
    session = await aiohttp_session.get_session(request)
    username = session.get("user_name")
    if isinstance(username, str) and username:
        try:
            app_state = get_app_state(request.app)
            await record_access(app_state, await app_state.users.get(username))
        except Exception:
            log.exception("Last access not recorded")
    return await handler(request)


def _is_protected(doc: dict[str, Any]) -> bool:
    admins = {admin.casefold() for admin in ADMINS}
    # Accounts closed by a moderator stay, otherwise their owner could simply come back.
    closed_by_moderator = not doc.get("enabled", True) and not str(
        doc.get("closeType") or ""
    ).startswith("self")
    return bool(
        doc["_id"].casefold() in admins
        or doc.get("title") == "BOT"
        or not doc.get("oauth_id")
        or doc.get("shadowban")
        or closed_by_moderator
    )


async def _has_played(app_state: PychessGlobalAppState, doc: dict[str, Any]) -> bool:
    if (doc.get("count") or {}).get("game", 0) > 0:
        return True
    return await app_state.db.game.find_one({"us": doc["_id"]}, projection={"_id": 1}) is not None


async def expired_accounts(app_state: PychessGlobalAppState, now: datetime) -> list[str]:
    names = []
    async for doc in app_state.db.user.find(
        {
            "lastSeenAt": {"$lt": now - NEVER_PLAYED_ACCOUNT_KEPT},
            "gdprErasedAt": {"$exists": False},
        }
    ):
        if _is_protected(doc):
            continue
        if doc["lastSeenAt"] >= now - PLAYER_ACCOUNT_KEPT and await _has_played(app_state, doc):
            continue
        names.append(doc["_id"])
    return names


async def erase_expired_accounts(app_state: PychessGlobalAppState, now: datetime) -> None:
    from account_api import erase_account

    # Accounts older than this feature have no date: their period starts now.
    await app_state.db.user.update_many(
        {"lastSeenAt": {"$exists": False}, "gdprErasedAt": {"$exists": False}},
        {"$set": {"lastSeenAt": now}},
    )

    names = await expired_accounts(app_state, now)
    if len(names) > MAX_ACCOUNTS_PER_RUN:
        log.error("Retention: %d expired accounts, too many: none erased", len(names))
        return

    for name in names:
        # The owner may have come back since the list was made.
        still_idle = await app_state.db.user.find_one(
            {"_id": name, "lastSeenAt": {"$lt": now - NEVER_PLAYED_ACCOUNT_KEPT}},
            projection={"_id": 1},
        )
        if still_idle is not None:
            await erase_account(app_state, await app_state.users.get(name))
            log.info("Retention: idle account erased")


async def delete_expired_messages(app_state: PychessGlobalAppState, now: datetime) -> None:
    limit = now - MESSAGES_KEPT
    async for thread in app_state.db.inbox_thread.find(
        {"updatedAt": {"$lt": limit}}, projection={"_id": 1}
    ):
        # Conditional, so a message sent in the meantime keeps its conversation.
        result = await app_state.db.inbox_thread.delete_one(
            {"_id": thread["_id"], "updatedAt": {"$lt": limit}}
        )
        if result.deleted_count:
            await app_state.db.inbox_msg.delete_many(
                {"tid": thread["_id"], "createdAt": {"$lt": limit}}
            )


async def delete_expired_moderation_data(app_state: PychessGlobalAppState, now: datetime) -> None:
    await app_state.db.user_report.delete_many(
        {"status": "processed", "processedAt": {"$lt": now - CLOSED_REPORTS_KEPT}}
    )
    await app_state.db.mod_log.delete_many({"createdAt": {"$lt": now - MODERATION_LOG_KEPT}})


async def apply_retention(app_state: PychessGlobalAppState, now: datetime) -> None:
    for step in (delete_expired_messages, delete_expired_moderation_data, erase_expired_accounts):
        try:
            await step(app_state, now)
        except Exception:
            log.exception("Retention step failed")


async def retention_loop(app_state: PychessGlobalAppState) -> None:
    await asyncio.sleep(FIRST_RUN_DELAY)
    while not app_state.shutdown:
        await apply_retention(app_state, utc_now())
        await asyncio.sleep(RUN_INTERVAL)

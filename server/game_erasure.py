"""Remove a deleted account's name from games, leaderboards and head-to-head scores."""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
from typing import TYPE_CHECKING

from broadcast import round_broadcast
from const import ERASED_USER_PREFIX, STARTED
from lobby_panels_cache import refresh_lobby_leaderboard_cache
from settings import SECRET_KEY
from tournament.gdpr import tournament_erased_user

if TYPE_CHECKING:
    from pychess_global_app_state import PychessGlobalAppState
    from user import User

log = logging.getLogger(__name__)


def game_erased_user(game_id: str, username: str) -> str:
    """Return a stand-in unique to this game, so that a person's games cannot be linked."""
    message = f"game-gdpr:{game_id}:{username}".encode()
    digest = hmac.new(SECRET_KEY, message, hashlib.sha256).hexdigest()[:12]
    return f"{ERASED_USER_PREFIX}{digest}"


async def resign_running_games(app_state: PychessGlobalAppState, user: User) -> None:
    """End the user's running games, so that no opponent waits for a deleted account."""
    for game in tuple(app_state.games.values()):
        if game.status > STARTED or user not in game.all_players:
            continue
        try:
            response = await game.game_ended(user, "resign")
            await round_broadcast(game, response, full=True)
        except Exception:
            log.exception("Could not end game %s of a deleted account", game.id)


async def erase_user_from_games(app_state: PychessGlobalAppState, username: str) -> None:
    db = app_state.db
    if db is None:
        return

    cursor = db.game.find(
        {"$or": [{"us": username}, {"by": username}]}, projection={"us": 1, "tid": 1, "by": 1}
    )
    async for doc in cursor:
        tournament_id = doc.get("tid")
        ghost = (
            tournament_erased_user(tournament_id, username)
            if tournament_id
            else game_erased_user(doc["_id"], username)
        )
        changes: dict[str, object] = {
            "us": [ghost if name == username else name for name in doc["us"]]
        }
        if doc.get("by") == username:
            changes["by"] = ghost
        await db.game.update_one({"_id": doc["_id"]}, {"$set": changes})

    # Cached games still hold the User object: drop them, they reload without the name.
    for game in tuple(app_state.games.values()):
        if any(player.username == username for player in game.all_players):
            await app_state._evict_game_from_cache(game)

    name = re.escape(username)
    await db.crosstable.delete_many({"_id": {"$regex": f"^{name}/|/{name}$"}})
    await _erase_user_from_leaderboards(app_state, username)


async def _erase_user_from_leaderboards(app_state: PychessGlobalAppState, username: str) -> None:
    # Keys are "username|title"
    key_prefix = f"{username}|"
    for scores in app_state.highscore.values():
        for key in [key for key in scores if key.startswith(key_prefix)]:
            del scores[key]

    async for doc in app_state.db.highscore.find():
        saved = doc.get("scores", {})
        kept = {key: score for key, score in saved.items() if not key.startswith(key_prefix)}
        if len(kept) != len(saved):
            await app_state.db.highscore.update_one({"_id": doc["_id"]}, {"$set": {"scores": kept}})

    await refresh_lobby_leaderboard_cache(app_state)

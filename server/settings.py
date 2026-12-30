from __future__ import annotations

import base64
import os
import string
from urllib.parse import urlsplit

import msgspec
from ingress import PrivilegedNames

LOCALHOST = "http://127.0.0.1:8080"
URI = os.getenv("URI", LOCALHOST)
# Private address of the site, the only one where administrators have their powers
ADMIN_URI = os.getenv("ADMIN_URI", "").rstrip("/")

PROD = os.getenv("PROD") == "true"
DEV = not PROD

# Heroku isolates web dynos behind its router. Elsewhere, ignore proxy headers
# unless the operator explicitly configures that same routing boundary.
CLIENT_IP_MODE = os.getenv("CLIENT_IP_MODE", "heroku" if os.getenv("DYNO") else "direct")
if CLIENT_IP_MODE not in {"direct", "heroku"}:
    raise ValueError("CLIENT_IP_MODE must be 'direct' or 'heroku'")

# Per-process admission budgets for anonymous public browsing, independent of
# addresses, user agents, and query strings. Live game/stream routes are exempt.
ANON_HTML_REQUESTS_PER_MINUTE = max(1, int(os.getenv("ANON_HTML_REQUESTS_PER_MINUTE", "120")))
ANON_HTML_MAX_INFLIGHT = max(1, int(os.getenv("ANON_HTML_MAX_INFLIGHT", "12")))

# Simuls are available on both production and DEV deployments.
SIMULING = True

# lichess.org API token created by the pychess-monitor BOT user
PYCHESS_MONITOR_TOKEN = os.getenv("PYCHESS_MONITOR_TOKEN")

# lichess.org API token created by a team leader of
# https://lichess.org/team/pychess-tournaments
LICHESS_API_TOKEN = os.getenv("LICHESS_API_TOKEN")

# secret_key for session encryption
# key must be 32 url-safe base64-encoded bytes
FERNET_KEY = os.getenv("FERNET_KEY", string.ascii_letters[:42] + "_=")
SECRET_KEY = base64.urlsafe_b64decode(FERNET_KEY)
# Absolute registered-login lifetime: one year. Retain the transport cookie
# slightly longer so a player can reconnect during gameplay-only expiry grace.
MAX_AGE = 3600 * 24 * 365
SESSION_GAMEPLAY_GRACE = 3600 * 24
SESSION_COOKIE_MAX_AGE = MAX_AGE + SESSION_GAMEPLAY_GRACE

MONGO_HOST = os.getenv("MONGO_HOST", "mongodb://127.0.0.1:27017")
MONGO_DB_NAME = "pychess-variants"

BOT_TOKENS = msgspec.json.decode(os.getenv("BOT_TOKENS", "{}"))
FISHNET_KEYS = msgspec.json.decode(os.getenv("FISHNET_KEYS", "{}"))

# In production these powers exist only on requests that came from Tailscale (see ingress.py)
ADMINS = PrivilegedNames(os.getenv("ADMINS", "").split(","), enforced=PROD)
TOURNAMENT_DIRECTORS = PrivilegedNames(
    os.getenv("TOURNAMENT_DIRECTORS", "").split(","), enforced=PROD
)
if (
    (ADMINS.all_names or TOURNAMENT_DIRECTORS.all_names)
    and not PROD
    and urlsplit(URI).hostname not in ("127.0.0.1", "localhost", "::1")
):
    raise RuntimeError(
        "ADMINS and TOURNAMENT_DIRECTORS need PROD=true on a public site: "
        "without it their powers would be valid from the Internet too"
    )

STATIC_ROOT = os.getenv("STATIC_ROOT", "/static")
NNUE_DOWNLOAD_ROOT = os.getenv("NNUE_DOWNLOAD_ROOT", "").rstrip("/")

TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID", "")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET", "")

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "")

PUSH_VAPID_PUBLIC_KEY = os.getenv("PUSH_VAPID_PUBLIC_KEY", "")
PUSH_VAPID_PRIVATE_KEY = os.getenv("PUSH_VAPID_PRIVATE_KEY", "")
PUSH_VAPID_SUBJECT = os.getenv("PUSH_VAPID_SUBJECT", "mailto:admin@pychess.org")

# Other sites whose pages may read ours in the visitor's browser: none by default
ALLOWED_ORIGINS = [
    origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "").split(",") if origin.strip()
]

SOURCE_VERSION = os.getenv("SOURCE_VERSION", "")
if SOURCE_VERSION != "":
    SOURCE_VERSION = "?v=%s" % SOURCE_VERSION


def static_url(static_file_path):
    return "%s/%s" % (STATIC_ROOT, static_file_path)


# Build-generated assets such as ffish.wasm are served by the app, not STATIC_ROOT/CDN.
def local_static_url(static_file_path):
    return "/static/%s%s" % (static_file_path, SOURCE_VERSION)

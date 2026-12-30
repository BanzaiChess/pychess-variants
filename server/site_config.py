"""What this site offers. Everything else stays in the code, only switched off."""

# Variant names without the "960" suffix: the 960 version follows its base variant.
SITE_VARIANTS = ("banzai", "zerogravity", "chess")

# A path is closed if it equals one of these or starts with it followed by "/".
DISABLED_PATHS = (
    "/simul",
    "/simuls",
    "/puzzle",
    "/memory",
    "/study",
    "/wsstudy",
    "/practice",
    "/video",
    "/videos",
    "/team",
    "/variants/community",
    "/variants/terminology",
    "/forum",
    "/blogs",
    "/paste",
    "/import",
    "/import_bpgn",
    "/games/search",
    "/my-variants",
    "/patron",
    "/features",
    "/authors",
    "/tournaments/winners",
    "/tournaments/shields",
    "/account/bot",
    "/account/engines",
    "/api/external-engine",
    "/api/forum",
    "/api/catalogued-variants",
    "/api/games/search",
    "/wss",
    # Access for programs: bots and outside applications
    "/api/account",
    "/api/bot",
    "/api/oauth",
    "/api/stream",
    "/api/token",
    "/oauth/consent",
    "/twitch",
)

# Closed only as they are, because addresses in use start with them
DISABLED_EXACT_PATHS = ("/api", "/oauth")

# nginx closes /api/{name} for these outside the private address
PRIVATE_API_NAMES = ("admin", "mod", "reports")

# No automatic tournaments: the calendar only shows the ones created by hand
SCHEDULED_TOURNAMENTS = False

LOGIN_PROVIDERS = ("lichess", "google")

# Variants you can play that have no leaderboard on the Players page
NO_LEADERBOARD_VARIANTS = ("chess",)

# Pages with the variant name in the address
_VARIANT_PAGES = ("analysis", "editor", "variants")
# Addresses under /variants that are not variants
_VARIANT_PAGE_EXTRAS = ("terminology",)


def is_site_variant(name: str) -> bool:
    return name.removesuffix("960") in SITE_VARIANTS


def is_closed_name(username: str) -> bool:
    """Names nobody could block or follow, because /api/{name}/block is closed."""
    name = username.lower()
    return name in PRIVATE_API_NAMES or is_disabled_path(f"/api/{name}/block")


def is_disabled_path(path: str) -> bool:
    if any(path == p or path.startswith(p + "/") for p in DISABLED_PATHS):
        return True
    if path in DISABLED_EXACT_PATHS:
        return True
    parts = path.strip("/").split("/")
    if len(parts) < 2:
        return False
    if parts[0] in ("login", "oauth"):
        return parts[1] not in LOGIN_PROVIDERS
    if parts[:2] == ["api", "challenge"]:
        # Players only use /api/challenge/seek/{seekId}/{action}, the rest is for bots
        return not (len(parts) == 5 and parts[2] == "seek")
    if parts[0] in _VARIANT_PAGES:
        return not (is_site_variant(parts[1]) or parts[1] in _VARIANT_PAGE_EXTRAS)
    return False

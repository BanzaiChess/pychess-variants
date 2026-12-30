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
)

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


def is_disabled_path(path: str) -> bool:
    if any(path == p or path.startswith(p + "/") for p in DISABLED_PATHS):
        return True
    parts = path.strip("/").split("/")
    if len(parts) < 2:
        return False
    if parts[0] in ("login", "oauth"):
        # /oauth and /oauth/consent belong to the site's own OAuth server
        return parts[1] != "consent" and parts[1] not in LOGIN_PROVIDERS
    if parts[0] in _VARIANT_PAGES:
        return not (is_site_variant(parts[1]) or parts[1] in _VARIANT_PAGE_EXTRAS)
    return False

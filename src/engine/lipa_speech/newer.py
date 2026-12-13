"""Is a newer lipa desk out? Asks GitHub where its latest release is (the releases page answers with a link to its tag, v0.3.7),
nothing else: nothing about you is sent. The app then says so, with a link to download it; you install it yourself."""
import re

import aiohttp

RELEASES = "https://github.com/lipalive/lipa-desk/releases/latest"  # Answers with a redirect to .../releases/tag/v0.3.7
TAG = re.compile(r"/releases/tag/v?(\d+(?:\.\d+){1,3})$")


def parts(version: str) -> "tuple[int, ...]":
    return tuple(int(n) for n in re.findall(r"\d+", version)[:4])


def is_newer(latest: str, mine: str) -> bool:
    """0.3.10 is newer than 0.3.9 (numbers, not letters); a version that isn't one (dev) is never older."""
    return bool(parts(latest)) and bool(parts(mine)) and parts(latest) > parts(mine)


def version_in(location: str) -> str:
    """The version in the releases page's answer: .../releases/tag/v0.3.7 -> 0.3.7 ("" when it isn't one)."""
    m = TAG.search(location or "")
    return m.group(1) if m else ""


async def latest(session: aiohttp.ClientSession) -> str:
    """The latest release's version, or "" when GitHub can't be reached or says something else (never raises)."""
    try:
        async with session.head(RELEASES, allow_redirects=False, timeout=aiohttp.ClientTimeout(total=10)) as r:
            return version_in(r.headers.get("Location", ""))
    except (aiohttp.ClientError, TimeoutError, OSError, ValueError):
        return ""

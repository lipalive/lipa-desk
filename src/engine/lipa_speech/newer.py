"""Is a newer lipa desk out? Asks GitHub where its latest release is (the releases page answers with a link to its tag, v0.3.7),
nothing else: nothing about you is sent. The app then says so, with a link to download it, and in the desktop app an
"Update now" button: Updater downloads this computer's file from that release, checks it against the SHA-256 GitHub
publishes for it, and hands it to the desktop app to install (LIPA_UPDATE {"file", "version"}); it starts again updated."""
import asyncio
import hashlib
import json
import os
import re
import sys
from pathlib import Path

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


# Updating, in the desktop app

RELEASE = "https://api.github.com/repos/lipalive/lipa-desk/releases/tags/v{version}"  # Its files, sizes and SHA-256s
DOWNLOADS = "https://github.com/lipalive/lipa-desk/releases/download/"  # Where they come from (and only there)
FILES = {"darwin": "lipa-desk-mac.dmg", "win32": "lipa-desk-windows.exe", "linux": "lipa-desk-linux.AppImage"}


def update_file(platform: str = sys.platform, env=os.environ) -> str:
    """The release file this computer updates from; "" when it is updated by hand (Linux's .deb: no AppImage)."""
    if platform == "linux" and not env.get("APPIMAGE"):
        return ""
    return FILES.get(platform, "")


class UpdateError(Exception):
    pass


async def fetch(session: aiohttp.ClientSession, version: str, name: str, folder: Path, progress=lambda done, total: None) -> Path:
    """Downloads release v{version}'s file name into folder, checked: its size and SHA-256 as GitHub lists them."""
    async with session.get(RELEASE.format(version=version), headers={"Accept": "application/vnd.github+json"},
                           timeout=aiohttp.ClientTimeout(total=20)) as r:
        r.raise_for_status()
        release = await r.json()
    asset = next((a for a in release.get("assets", []) if a.get("name") == name), None)
    if asset is None:
        raise UpdateError(f"{name} isn't in that release")
    url, size, digest = asset.get("browser_download_url", ""), asset.get("size"), asset.get("digest") or ""
    if not url.startswith(DOWNLOADS) or not isinstance(size, int) or not digest.startswith("sha256:"):
        raise UpdateError("that release doesn't say what its file should be")
    folder.mkdir(parents=True, exist_ok=True)
    part, sha, done = folder / f"{name}.part", hashlib.sha256(), 0
    try:
        with part.open("wb") as out:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=None, sock_connect=20, sock_read=60)) as r:
                r.raise_for_status()
                async for chunk in r.content.iter_chunked(1 << 20):
                    out.write(chunk)
                    sha.update(chunk)
                    done += len(chunk)
                    progress(done, size)
        if done != size or sha.hexdigest() != digest.removeprefix("sha256:"):
            raise UpdateError("the download didn't match GitHub's fingerprint")
        final = folder / f"{version}-{name}"
        part.replace(final)
        return final
    finally:
        part.unlink(missing_ok=True)


class Updater:
    """Update now: downloads and checks the newer version, then the desktop app installs it. state, for the page:
    {"step": "" | downloading | installing, "version", "done", "total", "error"}."""

    def __init__(self, file: str = "", folder: "Path | None" = None, tell_app=lambda line: print(line, flush=True)):
        self.file, self.folder, self.tell_app = file, folder, tell_app
        self.state = {"step": "", "version": "", "done": 0, "total": 0, "error": ""}
        if folder and folder.is_dir():  # What an earlier update left
            for old in folder.iterdir():
                try:
                    old.unlink()
                except OSError:
                    pass

    @property
    def can(self) -> bool:
        return bool(self.file and self.folder)

    def start(self, session: aiohttp.ClientSession, version: str) -> bool:
        if not self.can or not version:
            return False
        if self.state["step"]:  # Already on it
            return True
        self.state.update(step="downloading", version=version, done=0, total=0, error="")
        asyncio.get_running_loop().create_task(self.run(session, version))
        return True

    async def run(self, session: aiohttp.ClientSession, version: str) -> None:
        try:
            path = await fetch(session, version, self.file, self.folder, self.progress)
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError, UpdateError) as e:
            print(f"lipa-speech: couldn't download the update: {e}", flush=True)
            self.state.update(step="", error="Couldn't download the update.")
            return
        self.state["step"] = "installing"
        self.tell_app("LIPA_UPDATE " + json.dumps({"file": str(path), "version": version}))

    def progress(self, done: int, total: int) -> None:
        self.state.update(done=done, total=total)

    def failed(self) -> None:
        """The desktop app couldn't install it (from the thread reading its pipe): it carries on as it was."""
        self.state.update(step="", error="Couldn't install the update.")

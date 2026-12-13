import asyncio
import unittest
from pathlib import Path

import aiohttp

from lipa_speech import newer


class NewerTests(unittest.TestCase):
    def test_the_version_in_the_releases_page_answer(self):
        self.assertEqual(newer.version_in("https://github.com/lipalive/lipa-desk/releases/tag/v0.3.7"), "0.3.7")
        self.assertEqual(newer.version_in("https://github.com/lipalive/lipa-desk/releases"), "")  # No release yet
        self.assertEqual(newer.version_in(""), "")

    def test_newer_by_numbers_not_letters(self):
        self.assertTrue(newer.is_newer("0.3.10", "0.3.9"))
        self.assertTrue(newer.is_newer("1.0.0", "0.9.9"))
        self.assertFalse(newer.is_newer("0.3.6", "0.3.6"))
        self.assertFalse(newer.is_newer("0.3.5", "0.3.6"))
        self.assertFalse(newer.is_newer("", "0.3.6"))  # GitHub couldn't be reached
        self.assertFalse(newer.is_newer("0.3.7", "dev"))

    def test_no_internet_is_no_answer_not_an_error(self):
        import aiohttp

        async def ask():
            async with aiohttp.ClientSession() as session:
                old, newer.RELEASES = newer.RELEASES, "http://127.0.0.1:9/releases/latest"  # Nothing listens there
                try:
                    return await newer.latest(session)
                finally:
                    newer.RELEASES = old
        self.assertEqual(asyncio.run(ask()), "")


class UpdateTests(unittest.TestCase):
    """Update now: the file for this computer, from the release, checked against GitHub's SHA-256 before it's used."""

    def test_which_file_each_computer_updates_from(self):
        self.assertEqual(newer.update_file("darwin", {}), "lipa-desk-mac.dmg")
        self.assertEqual(newer.update_file("win32", {}), "lipa-desk-windows.exe")
        self.assertEqual(newer.update_file("linux", {"APPIMAGE": "/home/me/lipa.AppImage"}), "lipa-desk-linux.AppImage")
        self.assertEqual(newer.update_file("linux", {}), "")  # The .deb: updated by hand

    def serve(self, body: bytes, listed: "bytes | None" = None, digest: "str | None" = None):
        """A release like GitHub's, on this computer: its file listed with its size and SHA-256, and the file itself."""
        import hashlib
        from aiohttp import web
        listed = body if listed is None else listed
        digest = digest if digest is not None else "sha256:" + hashlib.sha256(listed).hexdigest()

        async def release(request):
            base = f"http://{request.host}/download/"
            return web.json_response({"assets": [{"name": "lipa-desk-mac.dmg", "size": len(listed), "digest": digest,
                                                  "browser_download_url": base + "lipa-desk-mac.dmg"}]})

        async def file(request):
            return web.Response(body=body)
        app = web.Application()
        app.add_routes([web.get("/releases/tags/{tag}", release), web.get("/download/{name}", file)])
        return app

    def run_update(self, app):
        import tempfile
        from aiohttp.test_utils import TestServer
        told = []

        async def go():
            server = TestServer(app)
            await server.start_server()
            old = newer.RELEASE, newer.DOWNLOADS
            newer.RELEASE, newer.DOWNLOADS = f"http://{server.host}:{server.port}/releases/tags/v{{version}}", f"http://{server.host}:{server.port}/download/"
            try:
                with tempfile.TemporaryDirectory() as d:
                    u = newer.Updater("lipa-desk-mac.dmg", Path(d), tell_app=told.append)
                    async with aiohttp.ClientSession() as session:
                        self.assertTrue(u.start(session, "0.4.0"))
                        for _ in range(100):
                            await asyncio.sleep(0.02)
                            if u.state["step"] != "downloading":
                                break
                    left = sorted(p.name for p in Path(d).iterdir())
                    return u.state, told, left
            finally:
                newer.RELEASE, newer.DOWNLOADS = old
                await server.close()
        return asyncio.run(go())

    def test_a_matching_download_goes_to_the_app_to_install(self):
        state, told, left = self.run_update(self.serve(b"the new app" * 1000))
        self.assertEqual((state["step"], state["error"], state["done"], state["total"]), ("installing", "", 11000, 11000))
        self.assertEqual(left, ["0.4.0-lipa-desk-mac.dmg"])
        self.assertTrue(told[0].startswith("LIPA_UPDATE ") and '"version": "0.4.0"' in told[0])

    def test_a_download_that_doesnt_match_is_thrown_away(self):
        state, told, left = self.run_update(self.serve(b"something else", listed=b"the new app"))
        self.assertEqual((state["step"], state["error"]), ("", "Couldn't download the update."))
        self.assertEqual((told, left), ([], []))

    def test_no_fingerprint_no_update(self):
        state, told, _ = self.run_update(self.serve(b"the new app", digest=""))
        self.assertEqual((state["step"], told), ("", []))

    def test_not_in_the_app_nothing_to_update(self):
        u = newer.Updater()  # A dev engine, a .deb, the page open in a browser
        self.assertFalse(u.can)
        self.assertFalse(u.start(None, "0.4.0"))

    def test_the_app_couldnt_install_it(self):
        u = newer.Updater("lipa-desk-mac.dmg", Path("/nonexistent-lipa-test"))
        u.state["step"] = "installing"
        u.failed()
        self.assertEqual((u.state["step"], u.state["error"]), ("", "Couldn't install the update."))


if __name__ == "__main__":
    unittest.main()

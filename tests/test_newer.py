import asyncio
import unittest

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


if __name__ == "__main__":
    unittest.main()

import asyncio
import unittest

from agents.system.browser import Browser
from agents.user.linkedin_jobs import LinkedInJobs
from agents.user.x_post import XPost
from agents.user.youtube import YouTube
from lipa_core import Memory


def agent(**settings):
    opened = []
    a = Browser(open_url=opened.append, settings=Memory({"browser": settings}))
    return a, opened


def ask(a, text):
    return asyncio.run(a.handle(text))


class BrowserTests(unittest.TestCase):
    def test_the_examples_in_its_skill_md(self):
        for e in Browser.skills.examples:
            self.assertEqual(Browser.skills.rules(e.said), e.action, e.said)

    def test_opens_a_site_in_a_new_tab(self):
        a, opened = agent()
        self.assertEqual(ask(a, "Open Gmail"), "Opening Gmail.")
        self.assertEqual(ask(a, "Go to GitHub"), "Opening GitHub.")
        self.assertEqual(opened, ["https://mail.google.com/", "https://github.com/"])

    def test_searches_a_site(self):
        a, opened = agent()
        self.assertEqual(ask(a, "Search Amazon for running shoes"), "Searching Amazon for running shoes.")
        self.assertEqual(opened, ["https://www.amazon.com/s?k=running%20shoes"])

    def test_every_site_it_opens_is_one_of_its_own(self):
        from agents.system.browser.rules import SITES
        a, _ = agent()
        for page, search in SITES.values():
            for url in filter(None, (page, search and search + "x")):
                self.assertTrue(a.web.allows(url), url)

    def test_your_own_sites(self):
        a, opened = agent(sites="School = myschool.edu, bank = https://www.mybank.com/login, not a site, x = nothing")
        self.assertEqual(ask(a, "Open school"), "Opening School.")
        self.assertEqual(ask(a, "Lipa, go to my bank"), "Opening Bank.")
        self.assertEqual(opened, ["https://myschool.edu", "https://www.mybank.com/login"])
        self.assertIsNone(ask(a, "Open nothing"))

    def test_yours_as_speech_hears_them(self):
        a, opened = agent(sites="tradingcues=tradingcues.com")
        for heard in ["open trading queues.com.", "OpenTradingQs.com", "opentradinguse.com", "Open trading queues.",
                      "opentradingfuse.com", "Open trading cues", "Go to tradingcues.com"]:
            self.assertEqual(ask(a, heard), "Opening Tradingcues.", heard)
        self.assertIsNone(ask(a, "Open trading view"))  # Another site
        self.assertIsNone(ask(a, "Open the door"))

    def test_open_the_browser_is_a_new_tab(self):
        a, opened = agent()
        for said in ["OK, open browser.", "Open a new tab", "New tab", "Open Chrome"]:
            self.assertEqual(ask(a, said), "Opening a new tab.", said)

    def test_any_other_site_is_not_for_it(self):
        a, opened = agent()
        self.assertIsNone(ask(a, "Open example.com"))
        self.assertIsNone(ask(a, "Open the door"))
        self.assertEqual(opened, [])

    def test_the_other_agents_keep_their_own(self):
        for text, other in [("Open YouTube", YouTube), ("Open LinkedIn jobs", LinkedInJobs), ("Write a tweet about lunch", XPost)]:
            self.assertIsNone(Browser.skills.rules(text), text)
            self.assertIsNotNone(other.skills.rules(text), text)


if __name__ == "__main__":
    unittest.main()

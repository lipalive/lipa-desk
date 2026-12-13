"""Open websites: opens a site, or its search, in a new tab of your browser (the one your computer opens links in)."""
import re
import webbrowser
from pathlib import Path
from urllib.parse import quote, urlsplit

from lipa_core import Agent
from lipa_core.web import Web

from .rules import SITES, plain, understand

MOST = 30  # Sites of your own


class Browser(Agent):
    SKILL = Path(__file__).with_name("SKILL.md")
    RULES = understand
    SETTINGS = {"sites": ""}  # Your own, "name = address", by commas ("school = myschool.edu, bank = mybank.com"): its settings page

    def __init__(self, open_url: "callable" = webbrowser.open_new_tab, **kwargs):
        super().__init__(**kwargs)
        self.open_url = open_url  # The browser, a new tab; the tests give their own

    def listen(self, text: str):
        """Your own sites, from its settings, as well as its own (its rules know only those)."""
        mine = self.mine()
        if mine:
            action = understand(text, mine)
            if action:
                return text, action
        return text, None

    # The tools, as SKILL.md lists them

    async def open(self, target: str) -> str:
        sites = {**SITES, **self.mine()}
        page = sites[target][0]
        self.open_url(self.allowed().check(page))
        return "Opening a new tab." if target == "new tab" else f"Opening {self.name_of(target)}."

    async def search(self, target: str, style: str) -> str:
        sites = {**SITES, **self.mine()}
        self.open_url(self.allowed().check(sites[style][1] + quote(target)))
        return f"Searching {self.name_of(style)} for {target}."

    def failed(self, action) -> str:
        return "Sorry, I couldn't open that."

    # Its own

    def mine(self) -> dict:
        """Your own sites: "school = myschool.edu" -> {"school": ("https://myschool.edu/", "")}. Lines that aren't one are left out."""
        sites = {}
        for line in re.split(r"[,;\n]", self.setting("sites") or "")[:MOST]:
            name, _, address = line.partition("=")
            name, address = re.sub(r"\s+", " ", name).strip().lower(), address.strip()
            if not name or not address:
                continue
            url = address if re.match(r"^https?://", address, re.I) else f"https://{address}"
            if urlsplit(url).hostname and "." in urlsplit(url).hostname:
                sites[name] = (url, "")
        return sites

    def allowed(self) -> Web:
        """Its sites (SKILL.md network) and the ones you added: nothing else is opened."""
        hosts = tuple(urlsplit(url).hostname for url, _ in self.mine().values())
        return Web(self.web.session, self.web.hosts | frozenset(hosts))

    @staticmethod
    def name_of(site: str) -> str:
        names = {"github": "GitHub", "chatgpt": "ChatGPT", "x": "X", "linkedin": "LinkedIn", "whatsapp": "WhatsApp",
                 "youtube": "YouTube"}
        return names.get(site, " ".join(w.capitalize() for w in site.split()))


SKILLS = Browser.skills

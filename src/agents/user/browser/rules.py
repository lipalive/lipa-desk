"""Open websites, Simple rules: "open Gmail", "go to GitHub", "search Amazon for running shoes", "google the weather in Pune".
Only the sites it knows (SITES, and yours from its settings: tools.py); anything else isn't for it."""
import re
from difflib import SequenceMatcher
from urllib.parse import urlsplit

from lipa_core import Action
from lipa_core.words import POLITE, WAKE

# Its sites: the names you'd say -> (the page, its search: what you said goes after it, or "" when it has none)
SITES = {
    "google": ("https://www.google.com/", "https://www.google.com/search?q="),
    "gmail": ("https://mail.google.com/", "https://mail.google.com/mail/u/0/#search/"),
    "google calendar": ("https://calendar.google.com/", ""),
    "google drive": ("https://drive.google.com/", "https://drive.google.com/drive/search?q="),
    "google docs": ("https://docs.google.com/", ""),
    "google maps": ("https://www.google.com/maps", "https://www.google.com/maps/search/?api=1&query="),
    "github": ("https://github.com/", "https://github.com/search?q="),
    "wikipedia": ("https://en.wikipedia.org/", "https://en.wikipedia.org/w/index.php?search="),
    "amazon": ("https://www.amazon.com/", "https://www.amazon.com/s?k="),
    "reddit": ("https://www.reddit.com/", "https://www.reddit.com/search/?q="),
    "stack overflow": ("https://stackoverflow.com/", "https://stackoverflow.com/search?q="),
    "netflix": ("https://www.netflix.com/", ""),
    "facebook": ("https://www.facebook.com/", ""),
    "instagram": ("https://www.instagram.com/", ""),
    "whatsapp": ("https://web.whatsapp.com/", ""),
    "linkedin": ("https://www.linkedin.com/", ""),
    "x": ("https://x.com/", ""),
    "chatgpt": ("https://chatgpt.com/", ""),
    "claude": ("https://claude.ai/", ""),
    "outlook": ("https://outlook.live.com/", ""),
    "new tab": ("https://www.google.com/", ""),  # "Open the browser": a new tab, Google in it
}
SAID = {"calendar": "google calendar", "drive": "google drive", "docs": "google docs", "maps": "google maps",
        "google mail": "gmail", "mail": "gmail", "my email": "gmail", "email": "gmail", "wiki": "wikipedia",
        "stackoverflow": "stack overflow", "twitter": "x", "chat gpt": "chatgpt", "hotmail": "outlook",
        "whats app": "whatsapp", "git hub": "github", "linked in": "linkedin",
        "browser": "new tab", "the browser": "new tab", "my browser": "new tab", "chrome": "new tab", "a new tab": "new tab",
        "a tab": "new tab", "tab": "new tab", "a browser": "new tab"}
CLOSE = 0.75  # How alike a name you added and what was heard must be ("trading queues" for "tradingcues")

OPEN = re.compile(r"^(?:open(?:\s+up)?|go\s+to|launch|take\s+me\s+to|bring\s+up|visit)\s+(?:the\s+|my\s+)?(?P<site>.+?)"
                  r"(?:\s+(?:website|web\s*site|site|page|home\s*page))?(?:\s+in\s+(?:a\s+)?new\s+tab)?"
                  r"(?:\s+(?:in|on)\s+(?:the\s+|my\s+)?(?:browser|chrome))?$", re.I)
SEARCH = [re.compile(r"^search\s+(?:on\s+)?(?P<site>.+?)\s+for\s+(?P<q>.+)$", re.I),          # "Search Amazon for shoes"
          re.compile(r"^search\s+(?:for\s+)?(?P<q>.+?)\s+on\s+(?P<site>.+)$", re.I),            # "Search shoes on Amazon"
          re.compile(r"^(?:look\s+up|find)\s+(?P<q>.+?)\s+on\s+(?P<site>.+)$", re.I),           # "Look up Pune on Wikipedia"
          re.compile(r"^(?P<site>google)\s+(?P<q>.+)$", re.I)]                                  # "Google the weather in Pune"
NEW_TAB = re.compile(r"^(?:a\s+)?new\s+tab$", re.I)
GLUED = re.compile(r"^(open)(?=[a-z0-9])", re.I)  # "OpenTradingQs.com": heard as one word


def plain(text: str) -> str:
    woke = WAKE.match(text)
    t = POLITE.sub("", (text[woke.end():] if woke else text).strip().replace("’", "'"), count=1)
    return re.sub(r"\s+", " ", t).strip(" .!?,")


def compact(said: str) -> str:
    """Letters and digits only, without www. or .com: "Trading Queues.com" -> "tradingqueues"."""
    s = re.sub(r"(?:\s*(?:\.|dot)\s*(?:com|org|net|in|io|co|edu))+$|^www\.", "", said.lower().strip(" ."))
    return re.sub(r"[^a-z0-9]", "", s)


def site_of(said: str, mine: "dict | None" = None) -> str:
    """The site's name as kept ("google drive") from what was said ("Drive", "amazon.com"), or "". Yours (mine) also by
    sound, as speech is heard: "trading queues.com" is your "tradingcues"."""
    s = re.sub(r"\s+dot\s+com$|\.com$|^www\.", "", said.lower().strip(" .")).strip()
    s = SAID.get(s, s)
    if s in SITES or s in (mine or {}):
        return s
    heard = compact(said)
    best, name = 0.0, ""
    for n, (url, _) in (mine or {}).items():
        host = (urlsplit(url).hostname or "").removeprefix("www.").rsplit(".", 1)[0]
        for kept in {compact(n), compact(host)}:
            if kept == heard and kept:
                return n
            if len(kept) >= 5 and kept[:3] == heard[:3]:
                alike = SequenceMatcher(None, kept, heard).ratio()
                if alike > best:
                    best, name = alike, n
    return name if best >= CLOSE else ""


def understand(text: str, mine: "dict | None" = None) -> "Action | None":
    """mine: the sites you added ({name: (address, "")}), known by their tools.py; its rules alone know only SITES."""
    t = plain(text)
    sites = {**SITES, **(mine or {})}
    if NEW_TAB.match(t):
        return Action("open", "new tab")
    for pattern in SEARCH:
        m = pattern.match(t)
        if m:
            site = site_of(m.group("site"), mine)
            if site and sites[site][1]:
                return Action("search", m.group("q").strip(), site)
    for said in (t, GLUED.sub(r"\1 ", t)):
        m = OPEN.match(said)
        if m:
            site = site_of(m.group("site"), mine)
            if site:
                return Action("open", site)
    return None

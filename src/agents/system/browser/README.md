# Open websites

Opens a website, or its search, in a new tab of your browser. A system agent: part of lipa desk and always on.

| Say | It opens |
|---|---|
| "Open Gmail", "Open my email" | Gmail |
| "Go to GitHub", "Take me to Reddit" | GitHub, Reddit |
| "Search Amazon for running shoes" | Amazon's results for running shoes |
| "Google the weather in Pune" | Google's results |
| "Look up Pune on Wikipedia" | Wikipedia's search |
| "Open school" (a site you added) | your school's site |

Its sites: Google (Search, Gmail, Calendar, Drive, Docs, Maps), GitHub, Wikipedia, Amazon, Reddit, Stack Overflow,
Netflix, Facebook, Instagram, WhatsApp, LinkedIn, X, ChatGPT, Claude and Outlook. Add your own in **Settings › Agents ›
Open websites**, one per line: `school = myschool.edu`. YouTube has its own agent.

It opens the page in the browser your computer uses for links, in a new tab, and that's all: it doesn't read the page,
click or type there, and it never signs in. A search sends what you asked for to that site, as typing it there would.
It opens only its own sites (`network` in `SKILL.md`) and the ones you added.

Files: `SKILL.md` its tools and examples · `rules.py` the voice rules and its sites · `tools.py` opens them · `ui/` its
settings page and icon.

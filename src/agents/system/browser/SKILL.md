---
name: browser
version: 1.0.0
title: Open websites
icon: 🌐
kind: system
description: Opens websites, or searches them, in a new tab of your browser: Gmail, GitHub, Google, Amazon and the ones you add.
network: www.google.com, mail.google.com, calendar.google.com, drive.google.com, docs.google.com, github.com, en.wikipedia.org, www.amazon.com, www.reddit.com, stackoverflow.com, www.netflix.com, www.facebook.com, www.instagram.com, web.whatsapp.com, www.linkedin.com, x.com, chatgpt.com, claude.ai, outlook.live.com
---

# Open websites

A system agent: part of lipa desk, always on. Say "open Gmail" or "go to GitHub", and the site opens in a new tab of your browser (the one your computer
opens links in: Chrome, if that's yours). "Search Amazon for running shoes", "Google the weather in Pune" or "Look up Pune
on Wikipedia" opens that site's search. Only its sites (`network`) and the ones you add in its settings ("school =
myschool.edu", known also as speech hears it: "trading queues" for "tradingcues"); it opens them and nothing more: it doesn't read, click or type anything there. No model: its Simple rules
know its sites.

## Tools

- `open(target)`: open a site, by its name
- `search(target, style)`: open the search of site style for target

## Examples

Checked by the tests against its Simple rules.

- "Open Gmail" → open(gmail)
- "Lipa, go to GitHub" → open(github)
- "Open my email" → open(gmail)
- "Open Google Drive" → open(google drive)
- "Open the Wikipedia website" → open(wikipedia)
- "Take me to Reddit" → open(reddit)
- "Open ChatGPT in a new tab" → open(chatgpt)
- "Open amazon.com" → open(amazon)
- "Open Twitter" → open(x)
- "OK, open browser" → open(new tab)
- "Open a new tab" → open(new tab)
- "Search Amazon for running shoes" → search(running shoes, amazon)
- "Search for flights to Delhi on Google" → search(flights to Delhi, google)
- "Google the weather in Pune" → search(the weather in Pune, google)
- "Look up Pune on Wikipedia" → search(Pune, wikipedia)
- "Find coffee shops near me on Google Maps" → search(coffee shops near me, google maps)
- "Search Netflix for Dark" → none
- "Open YouTube" → none
- "Open the door" → none
- "Open LinkedIn jobs" → none
- "Play Payal" → none

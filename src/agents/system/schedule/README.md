# Schedule agent

Reminds you at a time you name, or does what you ask then, from your computer's clock and without the internet. A system
agent: part of lipa desk and always on.

| Say | It says, and then |
|---|---|
| "Remind me to call mom at 6 pm" | "Okay. At 6 PM, I'll remind you: call mom." At 6 PM: "Reminder: call mom." |
| "In 20 minutes, play Payal by Yo Yo Honey Singh" | "Okay. At 3:25 PM, I'll play Payal by Yo Yo Honey Singh." Then YouTube plays it. |
| "Set a timer for 5 minutes" | "Okay. At 3:10 PM, I'll tell you it's time." |
| "What are my reminders?" | "You have one: at 6 PM, call mom." |
| "Cancel the reminder to call mom" | "Cancelled: call mom, at 6 PM." |

With "remind me" it only reminds you. Without, it does it then, as if you had just said it; when no agent can, it reminds
you instead; or, set in Settings › Agents, it only reminds you, never doing it. Up to 20 at once, up to a week ahead, and only while lipa desk runs: what was due while it was off is done if
at most 10 minutes late, and otherwise only said as missed. What is scheduled is on its card on the Talk screen, each with ✕ to cancel it.

Files: `SKILL.md` (its tools and examples), `rules.py`, `tools.py`, `ui/` (its card, settings page and icon).

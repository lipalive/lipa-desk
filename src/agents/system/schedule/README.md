# Schedule agent

Reminds you at a time you name, or does what you ask then, from your computer's clock and without the internet. A system
agent: part of lipa desk and always on.

| Say | It says, and then |
|---|---|
| "Remind me to call mom at 6 pm" | "Okay. At 6 PM, I'll remind you: call mom." At 6 PM: "Reminder: call mom." |
| "In 20 minutes, play Payal by Yo Yo Honey Singh" | "Okay. At 3:25 PM, I'll play Payal by Yo Yo Honey Singh." Then YouTube plays it. |
| "Set a timer for 5 minutes" | "Okay. At 3:10 PM, I'll tell you it's time." |
| "Remind me every day at 9 to drink water" | "Okay. Every day at 9 AM, I'll remind you: drink water. First tomorrow at 9 AM." |
| "Every weekday at 8 am, tell me the weather" | Each weekday at 8 AM the weather agent tells you the weather. |
| "Skip the next water reminder" | "Skipped. Next on Monday at 9 AM: drink water." |
| "What are my reminders?" | "You have one: at 6 PM, call mom." |
| "Cancel the reminder to call mom" | "Cancelled: call mom, at 6 PM." |

With "remind me" it only reminds you. Without, it does it then, as if you had just said it; when no agent can, it reminds
you instead; or, set in Settings › Agents, it only reminds you, never doing it. Up to 20 at once, up to a week ahead, and only while lipa desk runs: what was due while it was off is done if
at most 10 minutes late, and otherwise only said as missed. What is scheduled is on its card on the Talk screen, each with ✕ to cancel it.

It repeats when you say "every": every day, every weekday or weekend, every Monday (and Thursday...), every morning, every
2 hours (at least 15 minutes apart), on the 1st of every month. A repeating one shows ↻ and its next time, with ⏭ to skip
that time; "cancel" or "stop" ends it.

By hand, in Settings › Agents › Schedule Reminders or Tasks › Preview: **+ Add a reminder or task** (what, reminder or
task, when, and once, every day, every weekday or every week), or tap one to change it: fix its words, its time, its kind
or its repeat.

Files: `SKILL.md` (its tools and examples), `rules.py`, `tools.py`, `ui/` (its card, settings page and icon).

---
name: schedule
version: 2.1.1
title: Schedule Reminders or Tasks
icon: ⏰
kind: system
description: Schedule reminders or tasks in future.
---

# Schedule

The schedule agent. A system agent: part of lipa desk, always on. It needs no internet (no `network`) and no model: its
Simple rules know the times.

Say what, and when: "in 20 minutes", "at 6 pm", "tomorrow at 9", "on Monday morning". With "remind me" it reminds you
then ("Reminder: call mom."). Without, it does it then, as if you had just said it: the other agents hear it, and when none
of them can do it, it reminds you instead. In Settings › Agents it can be set to only remind you, never doing it. Up to 20 at once, up to a week ahead. Only while lipa desk runs: what was due
while it was off is done if at most 10 minutes late, and otherwise only said as missed.

Said with "every" it repeats: "every day at 9", "every weekday at 8 am", "every Monday and Thursday at 6 pm", "every
morning", "every 2 hours" (at least 15 minutes apart), "on the 1st of every month". "At 9" alone is the usual 9: 7 to 11
in the morning, 12 to 6 in the afternoon. After each time it moves to its next; missed ones are said once, not each.
"Skip the next ..." skips one time; "cancel" or "stop" ends it.

## Tools

- `remind(target: text, style)`: remind you of target at style (when, as said)
- `later(target: text, style)`: do target at style, as if you said it then
- `upcoming()`: say what is scheduled
- `cancel(target)`: cancel all, the next, or the one about target (a repeating one: all of it)
- `skip(target)`: skip the next time of the next one, or of the one about target
- `save(target: text)`: add or change one by hand, from its Preview (target: the form, as JSON)

## Examples

Checked by the tests against its Simple rules.

- "Remind me to call mom at 6 pm" → remind(call mom, at 6 pm)
- "Lipa, remind me in 20 minutes to drink water" → remind(drink water, in 20 minutes)
- "Remind me tomorrow to pay the rent" → remind(pay the rent, tomorrow)
- "Remind me to call mom tomorrow morning" → remind(call mom, tomorrow morning)
- "At 6 P.M. remind me to call mom" → remind(call mom, at 6 pm)
- "Remind me in 10 minutes" → remind(it's time, in 10 minutes)
- "Set a timer for 5 minutes" → remind(it's time, in 5 minutes)
- "Set reminder in 10 minutes to drink water" → remind(drink water, in 10 minutes)
- "Set up a reminder for 6 pm to call mom" → remind(call mom, 6 pm)
- "In 20 minutes play Payal by Yo Yo Honey Singh" → later(play Payal by Yo Yo Honey Singh, in 20 minutes)
- "Play Payal by Yo Yo Honey Singh at 6 pm" → later(Play Payal by Yo Yo Honey Singh, at 6 pm)
- "Tomorrow at 9 am pause focus for an hour" → later(pause focus for an hour, tomorrow at 9 am)
- "Okay. Can you write a tweet in one minute?" → later(write a tweet, in one minute)
- "Remind me every day at 9 to drink water" → remind(drink water, every day at 9)
- "Every Monday at 10, remind me about the team call" → remind(the team call, every monday at 10)
- "Every weekday at 8 am, tell me the weather" → later(tell me the weather, every weekday at 8 am)
- "Remind me every 2 hours to stretch" → remind(stretch, every 2 hours)
- "Remind me every morning to take vitamins" → remind(take vitamins, every morning)
- "Remind me on Mondays and Thursdays at 6 pm to go to the gym" → remind(go to the gym, on mondays and thursdays at 6 pm)
- "Remind me to pay rent on the 1st of every month" → remind(pay rent, on the 1st of every month)
- "Play the news every day at 7 am" → later(Play the news, every day at 7 am)
- "Skip the next stretch reminder" → skip(stretch)
- "Skip the reminder to drink water" → skip(drink water)
- "Skip the next reminder" → skip(next)
- "Stop the water reminder" → cancel(water)
- "What are my reminders?" → upcoming()
- "What's scheduled?" → upcoming()
- "Cancel my reminders" → cancel(all)
- "Cancel the next reminder" → cancel(next)
- "Cancel the reminder to call mom" → cancel(call mom)
- "What's the weather at 6 pm?" → none
- "Play the song tomorrow" → none
- "Play In Da Club" → none
- "What time is it?" → none

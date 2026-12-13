---
name: schedule
version: 1.0.0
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

## Tools

- `remind(target: text, style)`: remind you of target at style (when, as said)
- `later(target: text, style)`: do target at style, as if you said it then
- `upcoming()`: say what is scheduled
- `cancel(target)`: cancel all, the next, or the one about target

## Examples

Checked by the tests against its Simple rules.

- "Remind me to call mom at 6 pm" → remind(call mom, at 6 pm)
- "Lipa, remind me in 20 minutes to drink water" → remind(drink water, in 20 minutes)
- "Remind me tomorrow to pay the rent" → remind(pay the rent, tomorrow)
- "Remind me to call mom tomorrow morning" → remind(call mom, tomorrow morning)
- "At 6 P.M. remind me to call mom" → remind(call mom, at 6 pm)
- "Remind me in 10 minutes" → remind(it's time, in 10 minutes)
- "Set a timer for 5 minutes" → remind(it's time, in 5 minutes)
- "In 20 minutes play Payal by Yo Yo Honey Singh" → later(play Payal by Yo Yo Honey Singh, in 20 minutes)
- "Play Payal by Yo Yo Honey Singh at 6 pm" → later(Play Payal by Yo Yo Honey Singh, at 6 pm)
- "Tomorrow at 9 am pause focus for an hour" → later(pause focus for an hour, tomorrow at 9 am)
- "Okay. Can you write a tweet in one minute?" → later(write a tweet, in one minute)
- "What are my reminders?" → upcoming()
- "What's scheduled?" → upcoming()
- "Cancel my reminders" → cancel(all)
- "Cancel the next reminder" → cancel(next)
- "Cancel the reminder to call mom" → cancel(call mom)
- "Remind me to call mom" → none
- "What's the weather at 6 pm?" → none
- "Play the song tomorrow" → none
- "Play In Da Club" → none
- "What time is it?" → none

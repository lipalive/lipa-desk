import asyncio
import json
import unittest
from datetime import datetime, timedelta

from agents.system.schedule import SKILLS, Schedule
from agents.system.schedule.rules import due, following, repeat_of
from lipa_core import Action, Memory

NOW = datetime(2026, 12, 12, 15, 5)  # A Saturday


class Clock:
    def __init__(self, now=NOW):
        self.now = now

    def __call__(self):
        return self.now


def schedule(clock=None):
    said, ran = [], []
    agent = Schedule(now=clock or Clock(), settings=Memory(), say=said.append, run=lambda text, otherwise="": ran.append((text, otherwise)))
    return agent, said, ran


def ask(agent, text):
    return asyncio.run(agent.handle(text))


class RulesTests(unittest.TestCase):
    def test_a_system_agent_that_needs_no_internet_or_model(self):
        self.assertEqual((SKILLS.kind, SKILLS.network, SKILLS.model), ("system", (), ()))
        for e in SKILLS.examples:  # Its Simple rules match every example in its SKILL.md
            self.assertEqual(SKILLS.rules(e.said), e.action, e.said)

    def test_when_it_is_due(self):
        for when, at in [("in 20 minutes", datetime(2026, 12, 12, 15, 25)), ("in an hour", datetime(2026, 12, 12, 16, 5)),
                         ("in half an hour", datetime(2026, 12, 12, 15, 35)), ("in 2 hours and a half", datetime(2026, 12, 12, 17, 35)),
                         ("in five minutes", datetime(2026, 12, 12, 15, 10)),
                         ("at 6 pm", datetime(2026, 12, 12, 18, 0)), ("at 6", datetime(2026, 12, 12, 18, 0)),  # The next 6 o'clock
                         ("at 3", datetime(2026, 12, 13, 3, 0)), ("at 9:30 am", datetime(2026, 12, 13, 9, 30)),
                         ("at 18:45", datetime(2026, 12, 12, 18, 45)), ("at noon", datetime(2026, 12, 13, 12, 0)),
                         ("tomorrow", datetime(2026, 12, 13, 9, 0)), ("tomorrow at 7", datetime(2026, 12, 13, 7, 0)),
                         ("tomorrow evening", datetime(2026, 12, 13, 18, 0)), ("tonight at 8", datetime(2026, 12, 12, 20, 0)),
                         ("on monday", datetime(2026, 12, 14, 9, 0)), ("saturday at 9 am", datetime(2026, 12, 19, 9, 0))]:
            self.assertEqual(due(when, NOW), at, when)
        self.assertIsNone(due("today at 9 am", NOW))  # Gone already


class RepeatTests(unittest.TestCase):
    def test_what_repeats_and_when_next(self):  # NOW is Saturday 3:05 PM
        for when, rule, nxt in [
                ("every day at 9", {"days": list(range(7)), "time": "09:00"}, datetime(2026, 12, 13, 9, 0)),  # The usual 9: AM
                ("every day at 6", {"days": list(range(7)), "time": "18:00"}, datetime(2026, 12, 12, 18, 0)),  # PM
                ("every morning", {"days": list(range(7)), "time": "09:00"}, datetime(2026, 12, 13, 9, 0)),
                ("every evening at 7", {"days": list(range(7)), "time": "19:00"}, datetime(2026, 12, 12, 19, 0)),
                ("every weekday at 8 am", {"days": [0, 1, 2, 3, 4], "time": "08:00"}, datetime(2026, 12, 14, 8, 0)),
                ("every weekend", {"days": [5, 6], "time": "09:00"}, datetime(2026, 12, 13, 9, 0)),
                ("on mondays and thursdays at 6 pm", {"days": [0, 3], "time": "18:00"}, datetime(2026, 12, 14, 18, 0)),
                ("every saturday at 4 pm", {"days": [5], "time": "16:00"}, datetime(2026, 12, 12, 16, 0)),  # Today, still to come
                ("every 2 hours", {"minutes": 120}, datetime(2026, 12, 12, 17, 5)),
                ("every 30 minutes", {"minutes": 30}, datetime(2026, 12, 12, 15, 35)),
                ("on the 1st of every month", {"month_day": 1, "time": "09:00"}, datetime(2027, 1, 1, 9, 0))]:
            self.assertEqual(repeat_of(when, NOW), rule, when)
            self.assertEqual(following(rule, NOW), nxt, when)
        self.assertIsNone(repeat_of("at 6 pm", NOW))
        self.assertIsNone(repeat_of("tomorrow", NOW))

    def test_the_31st_in_a_short_month_is_its_last_day(self):
        self.assertEqual(following({"month_day": 31, "time": "09:00"}, datetime(2027, 2, 1)), datetime(2027, 2, 28, 9, 0))

    def test_it_says_it_each_time_and_stays(self):
        clock = Clock()
        agent, said, _ = schedule(clock)
        self.assertEqual(ask(agent, "Remind me every day at 9 to drink water"),
                         "Okay. Every day at 9 AM, I'll remind you: drink water. First tomorrow at 9 AM.")
        for day in (13, 14):
            clock.now = datetime(2026, 12, day, 9, 0, 5)
            agent.watch()
            agent.watch()
        self.assertEqual(said, ["Reminder: drink water.", "Reminder: drink water."])
        self.assertEqual(agent.status()["tasks"][0]["every"], "every day at 9 AM")
        self.assertEqual(agent.tasks()[0]["at"], "2026-12-15T09:00:00")

    def test_missed_while_off_is_said_once_then_it_goes_on(self):
        clock = Clock()
        agent, said, _ = schedule(clock)
        ask(agent, "Remind me every hour to stretch")
        clock.now = NOW + timedelta(hours=5, minutes=30)  # Closed for 5 hours
        agent.watch()
        self.assertEqual(said, ["Missed while lipa desk was off, at 4:05 PM: stretch."])
        self.assertEqual(agent.tasks()[0]["at"], "2026-12-12T21:05:00")

    def test_a_task_repeats_through_the_other_agents(self):
        clock = Clock()
        agent, _, ran = schedule(clock)
        ask(agent, "Every weekday at 8 am, tell me the weather")
        clock.now = datetime(2026, 12, 14, 8, 0, 5)
        agent.watch()
        self.assertEqual(ran, [("tell me the weather", "Reminder: tell me the weather.")])

    def test_skip_moves_it_one_time_and_cancel_ends_it(self):
        agent, _, _ = schedule()
        ask(agent, "Remind me every day at 9 to drink water")
        self.assertEqual(ask(agent, "Skip the next water reminder"), "Skipped. Next on Monday at 9 AM: drink water.")
        self.assertEqual(ask(agent, "What are my reminders?"), "You have one: every day at 9 AM, drink water.")
        self.assertEqual(ask(agent, "Stop the water reminder"), "Cancelled: drink water, every day at 9 AM.")
        self.assertEqual(agent.tasks(), [])

    def test_skip_cancels_one_that_doesnt_repeat(self):
        agent, _, _ = schedule()
        ask(agent, "Remind me to call mom at 6 pm")
        self.assertEqual(ask(agent, "Skip the next reminder"), "That one doesn't repeat, so I cancelled it: call mom, at 6 PM.")

    def test_not_more_often_than_every_15_minutes(self):
        agent, _, _ = schedule()
        self.assertEqual(ask(agent, "Remind me every 5 minutes to blink"), "The shortest repeat is every 15 minutes.")
        self.assertEqual(agent.tasks(), [])

    def test_a_repeat_edited_by_hand_into_nonsense_is_left_out(self):
        agent, _, _ = schedule()
        agent.keep([{"id": 1, "at": "2026-12-13T09:00:00", "kind": "remind", "what": "x", "every": {"minutes": 1}},
                    {"id": 2, "at": "2026-12-13T09:00:00", "kind": "remind", "what": "y", "every": {"days": [9], "time": "09:00"}},
                    {"id": 3, "at": "2026-12-13T09:00:00", "kind": "remind", "what": "z", "every": {"days": [0], "time": "09:00"}}])
        self.assertEqual([t["id"] for t in agent.tasks()], [3])


class ByHandTests(unittest.TestCase):  # Its Preview's form: + Add, and a tap on one to change it. NOW is Saturday 3:05 PM
    def save(self, agent, **entry):
        return asyncio.run(agent.do(Action("save", json.dumps(entry))))

    def test_add_one_by_hand(self):
        agent, _, _ = schedule()
        self.assertEqual(self.save(agent, what="Call mom", kind="remind", at="2026-12-12T18:00", every=""),
                         "Saved. At 6 PM: Call mom.")
        self.assertEqual(agent.status()["tasks"][0] | {}, {"id": 1, "when": "at 6 PM", "what": "Call mom", "kind": "remind",
                                                           "every": "", "at": "2026-12-12T18:00:00", "repeat": ""})

    def test_add_a_repeat_by_hand(self):
        agent, _, _ = schedule()
        self.assertEqual(self.save(agent, what="Gym", kind="remind", at="2026-12-14T18:30", every="week"),
                         "Saved. Every Monday at 6:30 PM: Gym.")
        self.assertEqual(agent.tasks()[0]["every"], {"days": [0], "time": "18:30"})
        self.save(agent, what="Rent", kind="remind", at="2026-12-01T09:00", every="month")  # Its first time passed: the next
        self.assertEqual(agent.tasks()[1]["at"], "2027-01-01T09:00:00")

    def test_fix_the_words_of_one_said_by_voice(self):
        agent, _, _ = schedule()
        asyncio.run(agent.handle("Remind me on Mondays and Thursdays at 6 pm to go to the jim"))
        t = agent.status()["tasks"][0]
        self.assertEqual(t["repeat"], "keep")  # Only voice can say it: the form keeps it
        self.assertEqual(self.save(agent, id=t["id"], what="go to the gym", kind="remind", at=t["at"][:16], every="keep"),
                         "Saved. Every Monday and Thursday at 6 PM: go to the gym.")
        self.assertEqual([x["what"] for x in agent.tasks()], ["go to the gym"])

    def test_change_its_time_and_kind(self):
        agent, _, _ = schedule()
        asyncio.run(agent.handle("Remind me to call mom at 6 pm"))
        self.save(agent, id=1, what="call mom", kind="later", at="2026-12-12T19:15", every="")
        self.assertEqual([(t["id"], t["at"], t["kind"]) for t in agent.tasks()], [(1, "2026-12-12T19:15:00", "later")])

    def test_what_it_refuses(self):
        agent, _, _ = schedule()
        self.assertEqual(self.save(agent, what="x", kind="remind", at="2026-12-12T09:00", every=""),
                         "That time has passed. Choose a time to come.")
        self.assertEqual(self.save(agent, what="x", kind="remind", at="2027-02-01T09:00", every=""),
                         "I can only schedule up to a week ahead.")
        self.assertEqual(self.save(agent, what=" ", kind="remind", at="2026-12-12T18:00", every=""), "That entry isn't complete.")
        self.assertEqual(self.save(agent, what="x", kind="shout", at="2026-12-12T18:00", every=""), "That entry isn't complete.")
        self.assertEqual(self.save(agent, id=9, what="x", kind="remind", at="2026-12-12T18:00", every=""),
                         "That one isn't scheduled any more.")
        self.assertEqual(asyncio.run(agent.do(Action("save", "not json"))), "That entry isn't complete.")
        self.assertEqual(agent.tasks(), [])


class ScheduleTests(unittest.TestCase):
    def test_a_reminder_is_said_at_its_time_once(self):
        clock = Clock()
        agent, said, ran = schedule(clock)
        self.assertEqual(ask(agent, "Remind me to call mom at 6 pm"), "Okay. At 6 PM, I'll remind you: call mom.")
        agent.watch()
        self.assertEqual(said, [])
        clock.now = datetime(2026, 12, 12, 18, 0, 5)
        agent.watch()
        agent.watch()
        self.assertEqual((said, ran), (["Reminder: call mom."], []))
        self.assertEqual(agent.status(), {"visible": False, "tasks": []})

    def test_anything_else_is_done_then_as_if_you_said_it(self):
        clock = Clock()
        agent, said, ran = schedule(clock)
        self.assertEqual(ask(agent, "In 20 minutes, play Payal by Yo Yo Honey Singh"),
                         "Okay. At 3:25 PM, I'll play Payal by Yo Yo Honey Singh.")
        clock.now += timedelta(minutes=20)
        agent.watch()
        # Done by whichever agent claims it; none can: said as a reminder instead
        self.assertEqual((said, ran), ([], [("play Payal by Yo Yo Honey Singh", "Reminder: play Payal by Yo Yo Honey Singh.")]))

    def test_set_to_only_remind_it_does_nothing_and_says_it(self):
        clock = Clock()
        agent, said, ran = schedule(clock)
        agent.set_setting("later", "remind")
        self.assertEqual(ask(agent, "In 20 minutes, play Payal"), "Okay. At 3:25 PM, I'll remind you: play Payal.")
        clock.now += timedelta(minutes=20)
        agent.watch()
        self.assertEqual((said, ran), (["Reminder: play Payal."], []))

    def test_a_timer(self):
        clock = Clock()
        agent, said, _ = schedule(clock)
        self.assertEqual(ask(agent, "Set a timer for 5 minutes"), "Okay. At 3:10 PM, I'll tell you it's time.")
        clock.now += timedelta(minutes=5)
        agent.watch()
        self.assertEqual(said, ["It's time."])

    def test_too_late_is_only_said_as_missed(self):
        clock = Clock()
        agent, said, ran = schedule(clock)
        ask(agent, "In 10 minutes play some jazz")
        ask(agent, "Remind me in 20 minutes to stretch")
        clock.now += timedelta(minutes=29)  # The first 19 minutes late: lipa desk was closed; the second 9
        agent.watch()
        self.assertEqual(said, ["Missed while lipa desk was off, at 3:15 PM: play some jazz.", "Reminder: stretch."])
        self.assertEqual(ran, [])

    def test_what_is_scheduled_and_cancelling(self):
        agent, _, _ = schedule()
        self.assertEqual(ask(agent, "What are my reminders?"), "Nothing is scheduled.")
        ask(agent, "Remind me tomorrow to pay the rent")
        ask(agent, "Remind me to call mom at 6 pm")
        ask(agent, "Remind me on Monday at 10 am to send the report")
        self.assertEqual(ask(agent, "What's scheduled?"),
                         "You have 3: at 6 PM, call mom; tomorrow at 9 AM, pay the rent; on Monday at 10 AM, send the report.")
        self.assertEqual(ask(agent, "Cancel the reminder to pay the rent"), "Cancelled: pay the rent, tomorrow at 9 AM.")
        self.assertEqual(ask(agent, "Cancel the next reminder"), "Cancelled: call mom, at 6 PM.")
        first = agent.status()["tasks"][0]
        self.assertEqual(first["what"], "send the report")
        self.assertEqual(asyncio.run(agent.cancel(f"#{first['id']}")), "Cancelled: send the report, on Monday at 10 AM.")  # Its ✕
        self.assertEqual(ask(agent, "Cancel my reminders"), "Nothing is scheduled.")

    def test_limits(self):
        agent, _, _ = schedule()
        self.assertEqual(ask(agent, "Remind me today at 9 am to wake up"), "That time has passed. Say it again with a time to come.")
        self.assertEqual(ask(agent, "Remind me in 10 days to renew"), "I can only schedule up to a week ahead.")
        for i in range(20):
            ask(agent, f"Remind me in {i + 1} minutes to do thing {i}")
        self.assertEqual(ask(agent, "Remind me in 30 minutes to stop"), "You already have 20 scheduled. Cancel one first.")
        self.assertEqual(len(json.loads(agent.setting("tasks"))), 20)  # All of it fits in one setting

    def test_kept_across_restarts_and_unreadable_is_nothing(self):
        store = Memory()
        first = Schedule(now=Clock(), settings=store)
        ask(first, "Remind me to call mom at 6 pm")
        again = Schedule(now=Clock(), settings=store)
        self.assertEqual(ask(again, "What are my reminders?"), "You have one: at 6 PM, call mom.")
        store.set("schedule", "tasks", "not json")
        self.assertEqual(ask(again, "What are my reminders?"), "Nothing is scheduled.")


class AwakeTests(unittest.TestCase):
    def test_not_asleep_within_an_hour_of_the_next_then_free_to_sleep(self):
        clock, held = Clock(), []
        agent = Schedule(now=clock, settings=Memory(), stay_awake=held.append)
        ask(agent, "Remind me at 6 pm to call mom")  # 3:05 PM: hours away
        agent.watch()
        self.assertEqual(held, [])
        ask(agent, "In 30 minutes play Payal")  # Within the hour: awake until a minute after it
        agent.watch()
        agent.watch()
        self.assertEqual(held, [datetime(2026, 12, 12, 15, 36).timestamp()])
        clock.now = datetime(2026, 12, 12, 15, 35, 5)  # Done; the next is over two hours away: it may sleep
        agent.watch()
        self.assertEqual(held[1:], [0])
        clock.now = datetime(2026, 12, 12, 17, 0)  # An hour before 6 PM
        agent.watch()
        self.assertEqual(held[2:], [datetime(2026, 12, 12, 18, 1).timestamp()])
        asyncio.run(agent.cancel("all"))  # Cancelled: it may sleep
        agent.watch()
        self.assertEqual(held[3:], [0])

    def test_each_system_its_own_way_and_let_go(self):
        import time
        from lipa_speech.awake import Awake
        started = []

        class Proc:
            def __init__(self, cmd):
                started.append(cmd)
                self.ended = False

            def poll(self):
                return 0 if self.ended else None

            def terminate(self):
                self.ended = True

        mac = Awake(start=Proc, platform="darwin")
        mac.until(time.time() + 600)
        self.assertEqual(started[0][:4], ["caffeinate", "-i", "-t", started[0][3]])
        self.assertIn("-w", started[0])  # Lets go if lipa desk goes
        self.assertTrue(595 <= int(started[0][3]) <= 600)
        held = mac.proc
        mac.until(0)
        self.assertTrue(held.ended)
        self.assertIsNone(mac.proc)
        mac.until(time.time() - 5)  # Gone already: nothing
        self.assertEqual(len(started), 1)


class AsksWhenTests(unittest.TestCase):
    """ "Set a reminder" with no time: it asks for one, instead of nothing happening."""

    def test_no_time_asks_for_one(self):
        from agents.system.schedule.rules import understand
        self.assertEqual(understand("Set a reminder."), Action("remind", "", ""))
        self.assertEqual(understand("Lipa, set a reminder please"), Action("remind", "", ""))
        self.assertEqual(understand("Remind me to call mom"), Action("remind", "call mom", ""))
        self.assertIsNone(understand("Reminders are useful"))

    def test_the_answer_says_how(self):
        import asyncio
        from agents.system.schedule.tools import Schedule
        said = asyncio.run(Schedule.remind(object.__new__(Schedule), "call mom", ""))
        self.assertEqual(said, "When? Say it with the time, like: remind me to call mom at 6 pm, or in 20 minutes.")


if __name__ == "__main__":
    unittest.main()

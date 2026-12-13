"""The schedule agent's tools: keeps what you asked for later, and at its time reminds you, or does it as if you said it."""
import json
import re
import threading
from datetime import datetime, timedelta
from pathlib import Path

from lipa_core import Agent

from .rules import SOON, due, every_words, following, repeat_of, understand

MOST = 20                     # Things scheduled at once
AHEAD = timedelta(days=7)     # How far ahead
LATE = timedelta(minutes=10)  # Still done this late (lipa desk was closed, the computer asleep); later, only said as missed
LONGEST = 120                 # Letters kept of what to do
AWAKE = timedelta(hours=1)    # The computer is kept from sleeping by itself this long before the next one is due
SHORTEST = 15                 # Minutes: the shortest repeat ("every 15 minutes")


class Schedule(Agent):
    SKILL = Path(__file__).with_name("SKILL.md")
    RULES = understand
    SETTINGS = {"later": ("do", "remind"),  # Without "remind me": done then, or (remind) only said as a reminder
                "tasks": ""}  # What is scheduled, as JSON: [{"id", "at", "kind": remind|later, "what", "every"?}], kept by lipa desk
    WATCH = 10                # Seconds between looks at the clock

    def __init__(self, now: "callable" = datetime.now, say=None, run=None, stay_awake=None, **kwargs):
        super().__init__(**kwargs)
        self.now = now  # The computer's clock; the tests give their own
        self.say = say or (lambda text: None)                   # lipa desk's host.say: speaks it, unasked
        self.run = run or (lambda text, otherwise="": None)     # host.run: does it as if you said it
        self.stay_awake = stay_awake or (lambda until: None)    # host.stay_awake: not asleep when one is due
        self.awake_until: "datetime | None" = None
        self.lock = threading.Lock()  # watch() runs in a thread of its own

    @classmethod
    def start(cls, host) -> "Schedule":
        return cls(http=host.http, settings=host.store, say=host.say, run=host.run, stay_awake=host.stay_awake)

    # The tools, as SKILL.md lists them

    async def remind(self, target: str, style: str) -> str:
        if not style.strip():  # "Set a reminder": what, and when?
            about = f" to {target}" if target.strip() else " to call mom"
            return f"When? Say it with the time, like: remind me{about} at 6 pm, or in 20 minutes."
        return self.add("remind", target, style)

    async def later(self, target: str, style: str) -> str:
        return self.add("later", target, style)

    async def upcoming(self) -> str:
        tasks = self.tasks()
        if not tasks:
            return "Nothing is scheduled."
        said = "; ".join(f"{self.when(t)}, {self.what(t)}" for t in tasks)
        return f"You have {len(tasks)}: {said}." if len(tasks) > 1 else f"You have one: {said}."

    async def cancel(self, target: str) -> str:
        with self.lock:
            tasks = self.tasks()
            if target == "all":
                gone = tasks
            elif target == "next":
                gone = tasks[:1]
            elif target.startswith("#"):  # Its ✕ in Settings
                gone = [t for t in tasks if f"#{t['id']}" == target]
            else:  # "the reminder to call mom"
                gone = self.about(tasks, target)[:1]
            if not gone:
                return "Nothing like that is scheduled." if tasks else "Nothing is scheduled."
            self.keep([t for t in tasks if t not in gone])
        return f"Cancelled all {len(gone)}." if len(gone) > 1 else f"Cancelled: {self.what(gone[0])}, {self.when(gone[0])}."

    async def save(self, target: str) -> str:
        """From its Preview's form, by hand: target is JSON {"id"? (to change one), "what", "kind": remind|later,
        "at": "2026-12-13T09:00", "every": ""|day|weekday|week|month|keep}. "week" repeats on at's weekday, "month" on its
        date; "keep" keeps the repeat it has (one said by voice, "every Monday and Thursday")."""
        try:
            form = json.loads(target)
            what, kind, every = str(form["what"]).strip()[:LONGEST], form["kind"], form.get("every", "")
            at = datetime.fromisoformat(str(form["at"])).replace(second=0, microsecond=0)
        except (ValueError, KeyError, TypeError):
            return "That entry isn't complete."
        if not what or kind not in ("remind", "later") or every not in ("", "day", "weekday", "week", "month", "keep"):
            return "That entry isn't complete."
        now = self.now()
        with self.lock:
            tasks = self.tasks()
            old = next((t for t in tasks if t["id"] == form.get("id")), None)
            if form.get("id") is not None and old is None:
                return "That one isn't scheduled any more."
            clock = f"{at:%H:%M}"
            rule = {"": None, "day": {"days": list(range(7)), "time": clock}, "weekday": {"days": [0, 1, 2, 3, 4], "time": clock},
                    "week": {"days": [at.weekday()], "time": clock}, "month": {"month_day": at.day, "time": clock},
                    "keep": old.get("every") if old else None}[every]
            if every == "keep" and rule and "time" in rule:
                rule = {**rule, "time": clock}  # Its repeat, at the time now chosen
            if rule is None and every:
                return "That entry isn't complete."
            if not rule and at <= now:
                return "That time has passed. Choose a time to come."
            if not rule and at - now > AHEAD:
                return "I can only schedule up to a week ahead."
            if rule and at <= now:
                at = following(rule, now)
            if old is None and len(tasks) >= MOST:
                return f"You already have {MOST} scheduled. Cancel one first."
            task = {"id": old["id"] if old else max([t["id"] for t in tasks] + [0]) + 1, "at": at.isoformat(timespec="seconds"),
                    "kind": kind, "what": what}
            if rule:
                task["every"] = rule
            self.keep([t for t in tasks if t is not old] + [task])
        return f"Saved. {self.when(task)[:1].upper()}{self.when(task)[1:]}: {self.what(task)}."

    async def skip(self, target: str) -> str:
        """The next time of a repeating one is skipped; it goes on after. One that doesn't repeat is cancelled."""
        with self.lock:
            tasks = self.tasks()
            found = tasks[:1] if target == "next" else [t for t in tasks if f"#{t['id']}" == target] or self.about(tasks, target)[:1]
            if not found:
                return "Nothing like that is scheduled." if tasks else "Nothing is scheduled."
            t = found[0]
            if not t.get("every"):
                self.keep([x for x in tasks if x is not t])
                return f"That one doesn't repeat, so I cancelled it: {self.what(t)}, {self.spoken(t['at'])}."
            t["at"] = following(t["every"], datetime.fromisoformat(t["at"])).isoformat(timespec="seconds")
            self.keep(tasks)
        return f"Skipped. Next {self.spoken(t['at'])}: {self.what(t)}."

    # Keeping watch

    def watch(self) -> None:
        """Every WATCH seconds: what is due is said or done, once; what is too late (lipa desk was closed) is said as missed."""
        now = self.now()
        with self.lock:
            tasks = self.tasks()
            due_now = [(t, t["at"]) for t in tasks if datetime.fromisoformat(t["at"]) <= now]
            for t, _ in due_now:  # A repeating one moves to its next time to come (once, however many were missed)
                if t.get("every"):
                    nxt = following(t["every"], datetime.fromisoformat(t["at"]))
                    while nxt <= now:
                        nxt = following(t["every"], nxt)
                    t["at"] = nxt.isoformat(timespec="seconds")
            kept = sorted([t for t in tasks if t.get("every") or all(t is not d for d, _ in due_now)], key=lambda t: t["at"])
            if due_now:
                self.keep(kept)
        self.keep_awake(kept, now)
        for t, was in due_now:
            at = datetime.fromisoformat(was)
            reminder = "It's time." if t["what"] == SOON else f"Reminder: {t['what']}."
            if now - at > LATE:
                self.say(f"Missed while lipa desk was off, {self.spoken(was)}: {t['what']}.")
            elif t["kind"] == "remind" or self.setting("later") == "remind":  # Settings: only remind me
                self.say(reminder)
            else:
                self.run(t["what"], otherwise=reminder)  # No agent can do it: said as a reminder

    def keep_awake(self, tasks: list, now: datetime) -> None:
        """Within AWAKE of the next one, the computer doesn't fall asleep by itself until a minute after it; then it may."""
        at = datetime.fromisoformat(tasks[0]["at"]) if tasks else None
        until = at + timedelta(minutes=1) if at and at - now <= AWAKE else None
        if until != self.awake_until:  # Only when it changes: a new one sooner, one done or cancelled
            self.awake_until = until
            self.stay_awake(until.timestamp() if until else 0)

    def status(self) -> dict:
        """For its widget and settings page: what is scheduled, the next first."""
        tasks = self.tasks()
        return {"visible": bool(tasks), "tasks": [{"id": t["id"], "when": self.spoken(t["at"]), "what": t["what"], "kind": t["kind"],
                                                   "every": every_words(t["every"]) if t.get("every") else "",
                                                   "at": t["at"], "repeat": self.repeat_name(t)} for t in tasks]}

    # Its own

    def add(self, kind: str, what: str, when: str) -> str:
        now = self.now()
        every = repeat_of(when, now)
        if every and every.get("minutes", SHORTEST) < SHORTEST:
            return f"The shortest repeat is every {SHORTEST} minutes."
        at = following(every, now) if every else due(when, now)
        if at is None:
            return "That time has passed. Say it again with a time to come."
        if at - now > AHEAD and not every:
            return "I can only schedule up to a week ahead."
        with self.lock:
            tasks = self.tasks()
            if len(tasks) >= MOST:
                return f"You already have {MOST} scheduled. Cancel one first."
            task = {"id": max([t["id"] for t in tasks] + [0]) + 1, "at": at.isoformat(timespec="seconds"), "kind": kind,
                    "what": what.strip()[:LONGEST]}
            if every:
                task["every"] = every
            self.keep(tasks + [task])
        said = f"Okay. {self.when(task)[:1].upper()}{self.when(task)[1:]}, {self.promise(task)}."
        return f"{said} First {self.spoken(task['at'])}." if every and "minutes" not in every else said

    def tasks(self) -> list:
        """What is scheduled, the next first; nothing when what is kept can't be read."""
        try:
            tasks = json.loads(self.setting("tasks") or "[]")
            tasks = [t for t in tasks if isinstance(t, dict) and isinstance(t.get("id"), int) and isinstance(t.get("what"), str)
                     and t.get("kind") in ("remind", "later") and datetime.fromisoformat(str(t.get("at")))
                     and (t.get("every") is None or self.fine(t["every"]))]
        except (ValueError, TypeError):
            return []
        return sorted(tasks, key=lambda t: t["at"])

    @staticmethod
    def fine(every) -> bool:
        """A repeat as kept, checked (the file can be edited by hand)."""
        if not isinstance(every, dict):
            return False
        if "minutes" in every:
            return isinstance(every["minutes"], int) and every["minutes"] >= SHORTEST
        time = every.get("time")
        if not isinstance(time, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", time):
            return False
        if "month_day" in every:
            return isinstance(every["month_day"], int) and 1 <= every["month_day"] <= 31
        days = every.get("days")
        return isinstance(days, list) and bool(days) and all(isinstance(d, int) and 0 <= d <= 6 for d in days)

    @staticmethod
    def about(tasks: list, words: str) -> list:
        """The ones about words: "call mom", or "water" for "drink water"."""
        return [t for t in tasks if words.lower() in t["what"].lower()]

    @staticmethod
    def repeat_name(t: dict) -> str:
        """Its repeat as Preview's form names it: "", day, weekday, week, or keep (one only voice can say)."""
        r = t.get("every")
        if not r:
            return ""
        if r.get("days") == list(range(7)):
            return "day"
        if r.get("days") == [0, 1, 2, 3, 4]:
            return "weekday"
        if r.get("days") == [datetime.fromisoformat(t["at"]).weekday()]:
            return "week"
        return "keep"  # Every month, every 2 hours, Monday and Thursday: as said

    def when(self, t: dict) -> str:
        """ "at 6 PM", or for a repeating one "every day at 9 AM"."""
        return every_words(t["every"]) if t.get("every") else self.spoken(t["at"])

    def keep(self, tasks: list) -> None:
        self.set_setting("tasks", json.dumps(tasks, separators=(",", ":")))

    def what(self, t: dict) -> str:
        if t["what"] == SOON:
            return "a reminder"
        return t["what"] if t["kind"] == "remind" else t["what"][:1].lower() + t["what"][1:]

    def promise(self, t: dict) -> str:
        if t["what"] == SOON:
            return "I'll tell you it's time"
        if t["kind"] == "remind" or self.setting("later") == "remind":
            return f"I'll remind you: {t['what']}"
        mine = {"me": "you", "my": "your", "i": "you", "i'm": "you're", "myself": "yourself"}  # "tell me the news": I'll tell you
        said = re.sub(r"\b(me|my|i|i'm|myself)\b", lambda m: mine[m.group(1).lower()], t["what"], flags=re.I)
        return f"I'll {said[:1].lower()}{said[1:]}"

    def spoken(self, at: str) -> str:
        """ "at 6 PM", "tomorrow at 9:30 AM", "on Monday at 9 AM"."""
        when, today = datetime.fromisoformat(at), self.now().date()
        hour, half = when.hour % 12 or 12, "AM" if when.hour < 12 else "PM"
        clock = f"{hour} {half}" if when.minute == 0 else f"{hour}:{when.minute:02d} {half}"
        days = (when.date() - today).days
        return f"at {clock}" if days <= 0 else f"tomorrow at {clock}" if days == 1 else f"on {when:%A} at {clock}"


SKILLS = Schedule.skills

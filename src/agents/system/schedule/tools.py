"""The schedule agent's tools: keeps what you asked for later, and at its time reminds you, or does it as if you said it."""
import json
import re
import threading
from datetime import datetime, timedelta
from pathlib import Path

from lipa_core import Agent

from .rules import SOON, due, understand

MOST = 20                     # Things scheduled at once
AHEAD = timedelta(days=7)     # How far ahead
LATE = timedelta(minutes=10)  # Still done this late (lipa desk was closed, the computer asleep); later, only said as missed
LONGEST = 120                 # Letters kept of what to do
AWAKE = timedelta(hours=1)    # The computer is kept from sleeping by itself this long before the next one is due


class Schedule(Agent):
    SKILL = Path(__file__).with_name("SKILL.md")
    RULES = understand
    SETTINGS = {"later": ("do", "remind"),  # Without "remind me": done then, or (remind) only said as a reminder
                "tasks": ""}  # What is scheduled, as JSON: [{"id", "at", "kind": remind|later, "what"}], kept by lipa desk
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
        return self.add("remind", target, style)

    async def later(self, target: str, style: str) -> str:
        return self.add("later", target, style)

    async def upcoming(self) -> str:
        tasks = self.tasks()
        if not tasks:
            return "Nothing is scheduled."
        said = "; ".join(f"{self.spoken(t['at'])}, {self.what(t)}" for t in tasks)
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
                gone = [t for t in tasks if target.lower() in t["what"].lower()][:1]
            if not gone:
                return "Nothing like that is scheduled." if tasks else "Nothing is scheduled."
            self.keep([t for t in tasks if t not in gone])
        return f"Cancelled all {len(gone)}." if len(gone) > 1 else f"Cancelled: {self.what(gone[0])}, {self.spoken(gone[0]['at'])}."

    # Keeping watch

    def watch(self) -> None:
        """Every WATCH seconds: what is due is said or done, once; what is too late (lipa desk was closed) is said as missed."""
        now = self.now()
        with self.lock:
            tasks = self.tasks()
            due_now = [t for t in tasks if datetime.fromisoformat(t["at"]) <= now]
            if due_now:
                self.keep([t for t in tasks if t not in due_now])
        self.keep_awake([t for t in tasks if t not in due_now], now)
        for t in due_now:
            at = datetime.fromisoformat(t["at"])
            reminder = "It's time." if t["what"] == SOON else f"Reminder: {t['what']}."
            if now - at > LATE:
                self.say(f"Missed while lipa desk was off, {self.spoken(t['at'])}: {t['what']}.")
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
        return {"visible": bool(tasks), "tasks": [{"id": t["id"], "when": self.spoken(t["at"]), "what": t["what"], "kind": t["kind"]}
                                                  for t in tasks]}

    # Its own

    def add(self, kind: str, what: str, when: str) -> str:
        now = self.now()
        at = due(when, now)
        if at is None:
            return "That time has passed. Say it again with a time to come."
        if at - now > AHEAD:
            return "I can only schedule up to a week ahead."
        with self.lock:
            tasks = self.tasks()
            if len(tasks) >= MOST:
                return f"You already have {MOST} scheduled. Cancel one first."
            task = {"id": max([t["id"] for t in tasks] + [0]) + 1, "at": at.isoformat(timespec="seconds"), "kind": kind,
                    "what": what.strip()[:LONGEST]}
            self.keep(tasks + [task])
        return f"Okay. {self.spoken(task['at'])[:1].upper()}{self.spoken(task['at'])[1:]}, {self.promise(task)}."

    def tasks(self) -> list:
        """What is scheduled, the next first; nothing when what is kept can't be read."""
        try:
            tasks = json.loads(self.setting("tasks") or "[]")
            tasks = [t for t in tasks if isinstance(t, dict) and isinstance(t.get("id"), int) and isinstance(t.get("what"), str)
                     and t.get("kind") in ("remind", "later") and datetime.fromisoformat(str(t.get("at")))]
        except (ValueError, TypeError):
            return []
        return sorted(tasks, key=lambda t: t["at"])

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

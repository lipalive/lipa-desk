"""The schedule's Simple rules: what to do, and when, as it was said ("in 20 minutes", "at 6 pm", "tomorrow at 9"), and when
that is (due). "Remind me ..." is a reminder; anything else said with a time is done then, as if you said it. Said with
"every" ("every day at 9", "every Monday", "every 2 hours", "on the 1st of every month") it repeats (repeat_of, following)."""
import calendar
import re
from datetime import datetime, timedelta

from lipa_core import Action
from lipa_core.words import POLITE, WAKE, is_question

NUMBERS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
           "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "forty five": 45,
           "fifty": 50, "sixty": 60, "ninety": 90}
NUMBER = r"(?:\d{1,3}|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + ")"
UNITS = {"second": 1, "sec": 1, "minute": 60, "min": 60, "hour": 3600, "hr": 3600, "day": 86400}
UNIT = r"(?:seconds?|secs?|minutes?|mins?|hours?|hrs?|days?)"
IN = rf"in\s+(?:{NUMBER}\s+{UNIT}(?:\s+and\s+a\s+half)?|half\s+an\s+hour|an?\s+hour\s+and\s+a\s+half)"
AMPM = r"(?:a\.?\s?m\.?|p\.?\s?m\.?)"
CLOCK = rf"(?:at\s+)?(?:\d{{1,2}}(?:[:.]\d{{2}})?\s*{AMPM}|noon|midnight)|at\s+\d{{1,2}}(?:[:.]\d{{2}})?(?:\s+o'?clock)?"
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
PART = r"(?:morning|afternoon|evening|night)"
DAY = rf"(?:today|tonight|tomorrow(?:\s+{PART})?|this\s+{PART}|(?:on\s+)?(?:{'|'.join(WEEKDAYS)})(?:\s+{PART})?)"
DAYS = rf"(?:{'|'.join(WEEKDAYS)})"
ORDINAL = r"(\d{1,2})(?:st|nd|rd|th)?"
EVERY_UNIT = rf"every\s+(?:({NUMBER})\s+)?(minutes?|mins?|hours?|hrs?)"  # "every 2 hours", "every hour"
EVERY_DAY = (rf"(?:every\s+(?:day|morning|afternoon|evening|night|weekdays?|weekends?|{DAYS}(?:\s*(?:,|and)\s*{DAYS})*)"
             rf"(?:\s+{PART})?|daily|on\s+(?:weekdays|weekends|{DAYS}s(?:\s*(?:,|and)\s*{DAYS}s)*))")
EVERY_MONTH = rf"(?:every\s+month\s+on\s+the\s+{ORDINAL}|on\s+the\s+{ORDINAL}\s+of\s+every\s+month)"
REPEAT = rf"(?:{EVERY_UNIT}|(?:(?:{CLOCK})\s+)?(?:{EVERY_DAY}|{EVERY_MONTH})(?:\s+(?:{CLOCK}))?)"
WHEN = rf"(?:{REPEAT}|{IN}|(?:{DAY}\s+)?(?:{CLOCK})(?:\s+{DAY})?|{DAY})"
FIRST = re.compile(rf"^(?P<when>{WHEN})\s*,?\s+(?P<what>.+)$", re.I)   # "At 6 pm, play Payal"
LAST = re.compile(rf"^(?P<what>.+?)\s*,?\s+(?P<when>{WHEN})$", re.I)   # "Play Payal at 6 pm"
REMIND = re.compile(r"^(?:remind\s+me|(?:(?:set|add|create|make|put|schedule)(?:\s+up)?\s+(?:(?:me\s+)?an?\s+|my\s+)?|new\s+|an?\s+)?reminder|"
                    r"(?:don't|do\s+not)\s+let\s+me\s+forget)\b\s*(?:(?:to|about|that|for)\s+)?", re.I)
TIMER = re.compile(rf"^(?:set\s+)?(?:a\s+)?timer\s+(?:for\s+)?({NUMBER}\s+{UNIT})$", re.I)
TO = re.compile(r"^(?:to|about|that)\s+", re.I)
SKIP = re.compile(r"^skip\s+(?:the\s+)?(?:next\s+)?(?:(.+?)\s+)?(?:reminders?|tasks?)(?:\s+(?:to|about|for)\s+(.+))?$", re.I)
CANCEL = re.compile(r"^(?:cancel|delete|remove|clear|forget|stop)\s+(?:(all)\s+)?(?:(?:of\s+)?(?:my|the)\s+)?(?:(next)\s+)?"
                    r"(?:(?!scheduled\b)(.+?)\s+)?(?:reminders?|scheduled\s+tasks?|tasks?|schedule)(?:\s+(?:to|about|for)\s+(.+))?$", re.I)
UPCOMING = re.compile(r"^(?:what(?:'s|\s+is|\s+are)\s+(?:my\s+)?(?:reminders|scheduled|on\s+my\s+schedule)|"
                      r"(?:list|show|read|tell\s+me)\s+(?:all\s+)?(?:my\s+)?(?:reminders|scheduled\s+tasks)|"
                      r"do\s+i\s+have\s+any\s+reminders|any\s+reminders)$", re.I)
SOON = "it's time"  # The reminder of "Remind me in 10 minutes", or a timer, with nothing named


def plain(text: str) -> str:
    """As said, without "Lipa,", "please" or the end's punctuation; its own capitals kept (a song's name)."""
    woke = WAKE.match(text)
    t = POLITE.sub("", (text[woke.end():] if woke else text).strip().replace("’", "'"), count=1)
    return re.sub(r"\s+", " ", t).strip(" .!?,")


def when_of(said: str) -> str:
    """The time as said, one way: "6 P.M." and "6pm" are "6 pm"."""
    t = re.sub(r"\s+", " ", said.lower()).strip()
    return re.sub(r"(\d)\s*([ap])\.?\s?m\b\.?", r"\1 \2m", t)


def split(t: str) -> "tuple[str, str] | None":
    """(what, when) from "At 6 pm, play Payal" or "Play Payal at 6 pm"."""
    for pattern in (FIRST, LAST):
        m = pattern.match(t)
        if m and m.group("what").strip():
            return TO.sub("", m.group("what").strip(" ,")), when_of(m.group("when"))
    return None


def understand(text: str) -> "Action | None":
    t = plain(text)
    if UPCOMING.match(t):
        return Action("upcoming")
    m = SKIP.match(t)
    if m:
        return Action("skip", m.group(2) or m.group(1) or "next")
    m = CANCEL.match(t)
    if m:
        named = m.group(4) or m.group(3)  # "the reminder to drink water", "the water reminder"
        every = m.group(1) or (not m.group(2) and not named and t.lower().endswith("s"))  # "Cancel my reminders"
        return Action("cancel", "all" if every else named or "next")
    timer = TIMER.match(t)
    if timer:
        return Action("remind", SOON, when_of("in " + timer.group(1)))
    reminder = REMIND.match(t)
    if reminder:
        return remind(t[reminder.end():].strip())
    if is_question(t):  # "What's the weather at 6 pm?" is the weather's
        return None
    found = split(t)
    if found and REMIND.match(found[0]):  # "At 6 pm, remind me to call mom"
        return remind(found[0][REMIND.match(found[0]).end():] + " " + found[1])
    if found and (not re.fullmatch(DAY, found[1], re.I) or re.fullmatch(REPEAT, found[1], re.I)):  # At a time, not just "tomorrow"
        return Action("later", *found)
    return None


def remind(rest: str) -> Action:
    """ "to call mom at 6 pm", "at 6 pm to call mom", "in 10 minutes" (nothing named); without a time ("Set a reminder",
    "Remind me to call mom") style is "": the schedule asks for one."""
    rest = re.sub(r"[\s,]*\bplease$", "", rest.strip(), flags=re.I)  # "Set a reminder please"
    if re.fullmatch(WHEN, rest.strip(), re.I):
        return Action("remind", SOON, when_of(rest))
    found = split(rest.strip())
    return Action("remind", *found) if found else Action("remind", rest.strip(" ,"), "")


# When it is due, from now

def number(word: str) -> int:
    return int(word) if word.isdigit() else NUMBERS[word]


def due(when: str, now: datetime) -> "datetime | None":
    """ "in 20 minutes", "at 6 pm", "tomorrow at 9", "monday morning" -> when, from now; None when it isn't a time to come."""
    w = when_of(when)
    if w.startswith("in "):
        if "half an hour" in w:
            return now + timedelta(minutes=30)
        if re.fullmatch(r"in an? hour and a half", w):
            return now + timedelta(minutes=90)
        m = re.match(rf"in ({NUMBER}) ({UNIT})( and a half)?$", w)
        if not m:
            return None
        unit = UNITS[re.sub(r"s$", "", m.group(2))]
        return now + timedelta(seconds=(number(m.group(1)) + (0.5 if m.group(3) else 0)) * unit)
    day, part = on_day(w, now)
    clock = re.search(r"(\d{1,2})(?:[:.](\d{2}))?(?: (am|pm))?|noon|midnight", w)
    if clock is None and day is None:
        return None
    if clock is None:  # Only a day: the usual hour for it
        hours = [{"morning": 9, "afternoon": 14, "evening": 18, "night": 20, "tonight": 20}.get(part, 9)]
        minute = 0
    elif clock.group(0) in ("noon", "midnight"):
        hours, minute = [12 if clock.group(0) == "noon" else 0], 0
    else:
        hour, minute, half = int(clock.group(1)), int(clock.group(2) or 0), clock.group(3)
        if hour > 23 or minute > 59 or (half and not 1 <= hour <= 12):
            return None
        if half:
            hours = [hour % 12 + (12 if half == "pm" else 0)]
        elif hour > 12:
            hours = [hour]
        elif part in ("afternoon", "evening", "night", "tonight"):
            hours = [hour % 12 + 12]
        elif part == "morning":
            hours = [hour % 12]
        else:  # "at 6": whichever 6 o'clock comes next
            hours = [hour % 12, hour % 12 + 12]
    days = [day] if day else [now.date(), now.date() + timedelta(days=1)]
    times = sorted(datetime.combine(d, datetime.min.time()).replace(hour=h, minute=minute) for d in days for h in hours)
    return next((at for at in times if at > now), None)


def on_day(w: str, now: datetime) -> "tuple":
    """(the day named, or None; the part of it: morning, evening, tonight...)."""
    part = re.search(PART, w)
    part = part.group(0) if part else ""
    if "tonight" in w:
        return now.date(), "tonight"
    if "tomorrow" in w:
        return now.date() + timedelta(days=1), part
    if "today" in w or "this " in w:
        return now.date(), part
    for i, name in enumerate(WEEKDAYS):
        if name in w:
            ahead = (i - now.weekday()) % 7 or 7  # "Monday", said on a Monday: next week's
            return now.date() + timedelta(days=ahead), part
    return None, part


# Repeating: "every day at 9" -> {"days": [0..6], "time": "09:00"}; "every 2 hours" -> {"minutes": 120};
# "on the 1st of every month" -> {"month_day": 1, "time": "09:00"}. Kept with the task; its next time comes from following().

PART_HOURS = {"morning": 9, "afternoon": 14, "evening": 18, "night": 20}


def repeat_of(when: str, now: datetime) -> "dict | None":
    """The repeat said in when, or None when it doesn't repeat. "at 6", said alone, is whichever 6 o'clock comes next."""
    w = when_of(when)
    if not re.fullmatch(REPEAT, w, re.I):
        return None
    unit = re.fullmatch(EVERY_UNIT, w, re.I)
    if unit:
        n = number(unit.group(1)) if unit.group(1) else 1
        return {"minutes": n * (60 if unit.group(2).startswith("h") else 1)}
    clock = re.search(CLOCK, w, re.I)
    part = re.search(PART, w)
    hour = PART_HOURS.get(part.group(0), 9) if part else 9
    time = f"{hour:02d}:00"
    if clock:
        said = clock.group(0) + (f" {part.group(0)}" if part else "")
        if not part and not re.search(r"[ap]m|noon|midnight", said):  # "every day at 9": the usual 9, 7 to 11 AM, 12 to 6 PM
            h = re.search(r"\d{1,2}", said)
            if h and 1 <= int(h.group(0)) <= 12:
                said += " am" if 7 <= int(h.group(0)) <= 11 else " pm"
        at = due(said, now)
        if at is None:
            return None
        time = f"{at:%H:%M}"
    month = re.search(EVERY_MONTH, w, re.I)
    if month:
        day = int(month.group(1) or month.group(2))
        return {"month_day": day, "time": time} if 1 <= day <= 31 else None
    if re.search(r"weekdays?", w):
        days = [0, 1, 2, 3, 4]
    elif re.search(r"weekends?", w):
        days = [5, 6]
    else:
        days = sorted({i for i, name in enumerate(WEEKDAYS) if name in w}) or list(range(7))  # "every day", "daily"
    return {"days": days, "time": time}


def following(rule: dict, after: datetime) -> datetime:
    """The repeat's next time after after."""
    if "minutes" in rule:
        return after + timedelta(minutes=rule["minutes"])
    hour, minute = (int(n) for n in rule["time"].split(":"))
    if "month_day" in rule:
        year, month = after.year, after.month
        for _ in range(13):
            day = min(rule["month_day"], calendar.monthrange(year, month)[1])  # The 31st: a short month's last day
            at = datetime(year, month, day, hour, minute)
            if at > after:
                return at
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    for ahead in range(8):
        d = after.date() + timedelta(days=ahead)
        at = datetime.combine(d, datetime.min.time()).replace(hour=hour, minute=minute)
        if d.weekday() in rule["days"] and at > after:
            return at
    raise ValueError(f"No next time for {rule}")


def every_words(rule: dict) -> str:
    """ "every day at 9 AM", "every weekday at 8 AM", "every Monday and Thursday at 10 AM", "every 2 hours",
    "on the 1st of every month at 9 AM"."""
    if "minutes" in rule:
        m = rule["minutes"]
        if m % 60 == 0:
            return "every hour" if m == 60 else f"every {m // 60} hours"
        return f"every {m} minutes"
    hour, minute = (int(n) for n in rule["time"].split(":"))
    clock = f"{hour % 12 or 12} {'AM' if hour < 12 else 'PM'}" if minute == 0 else f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"
    if "month_day" in rule:
        d = rule["month_day"]
        nth = "th" if 10 <= d % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(d % 10, "th")
        return f"on the {d}{nth} of every month at {clock}"
    days = rule["days"]
    if len(days) == 7:
        named = "day"
    elif days == [0, 1, 2, 3, 4]:
        named = "weekday"
    elif days == [5, 6]:
        named = "weekend"
    else:
        names = [WEEKDAYS[i].capitalize() for i in days]
        named = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return f"every {named} at {clock}"

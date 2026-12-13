"""The schedule's Simple rules: what to do, and when, as it was said ("in 20 minutes", "at 6 pm", "tomorrow at 9"), and when
that is (due). "Remind me ..." is a reminder; anything else said with a time is done then, as if you said it."""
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
WHEN = rf"(?:{IN}|(?:{DAY}\s+)?(?:{CLOCK})(?:\s+{DAY})?|{DAY})"
FIRST = re.compile(rf"^({WHEN})\s*,?\s+(.+)$", re.I)   # "At 6 pm, play Payal"
LAST = re.compile(rf"^(.+?)\s*,?\s+({WHEN})$", re.I)   # "Play Payal at 6 pm"
REMIND = re.compile(r"^(?:remind\s+me|set\s+(?:a|an)\s+reminder|add\s+(?:a|an)\s+reminder|create\s+(?:a|an)\s+reminder|"
                    r"(?:don't|do\s+not)\s+let\s+me\s+forget)\b\s*(?:(?:to|about|that|for)\s+)?", re.I)
TIMER = re.compile(rf"^(?:set\s+)?(?:a\s+)?timer\s+(?:for\s+)?({NUMBER}\s+{UNIT})$", re.I)
TO = re.compile(r"^(?:to|about|that)\s+", re.I)
CANCEL = re.compile(r"^(?:cancel|delete|remove|clear|forget)\s+(?:(all)\s+)?(?:(?:of\s+)?(?:my|the)\s+)?(?:(next)\s+)?"
                    r"(?:reminders?|scheduled\s+tasks?|tasks?|schedule)(?:\s+(?:to|about|for)\s+(.+))?$", re.I)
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
    for pattern, what, when in ((FIRST, 2, 1), (LAST, 1, 2)):
        m = pattern.match(t)
        if m and m.group(what).strip():
            return TO.sub("", m.group(what).strip(" ,")), when_of(m.group(when))
    return None


def understand(text: str) -> "Action | None":
    t = plain(text)
    if UPCOMING.match(t):
        return Action("upcoming")
    m = CANCEL.match(t)
    if m:
        every = m.group(1) or (not m.group(2) and not m.group(3) and t.lower().endswith("s"))  # "Cancel my reminders"
        return Action("cancel", "all" if every else m.group(3) or "next")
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
    if found and not re.fullmatch(DAY, found[1], re.I):  # Done then: at a time, not just "tomorrow"
        return Action("later", *found)
    return None


def remind(rest: str) -> "Action | None":
    """ "to call mom at 6 pm", "at 6 pm to call mom", "in 10 minutes" (nothing named)."""
    if re.fullmatch(WHEN, rest.strip(), re.I):
        return Action("remind", SOON, when_of(rest))
    found = split(rest.strip())
    return Action("remind", *found) if found else None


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

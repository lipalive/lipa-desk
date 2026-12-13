"""The schedule agent: "remind me to call mom at 6 pm", "in 20 minutes play Payal". A system agent, always on, offline.

  SKILL.md   its tools and examples (no site, no model: its Simple rules know the times)
  rules.py   the Simple rules: what, and when
  tools.py   keeps them, and at their time reminds you or does it as if you said it (lipa desk's host.say and host.run)
  ui/        its card (what is scheduled, each with ✕), its settings page (do it, or only remind) and icon
"""
from .tools import SKILLS, Schedule

__all__ = ["SKILLS", "Schedule"]

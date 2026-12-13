"""Open websites: "open Gmail", "go to GitHub", "search Amazon for running shoes". A new tab in your browser.

  SKILL.md   its tools, examples and its sites (network)
  rules.py   the Simple rules and its sites
  tools.py   opens them (and the sites you add in its settings)
  ui/        its settings page (your own sites) and icon
"""
from .tools import SKILLS, Browser

__all__ = ["SKILLS", "Browser"]

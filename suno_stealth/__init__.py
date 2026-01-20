"""
Suno Stealth Automation Package
Stealth Playwright automation for Suno.com
"""

__version__ = "1.0.0"
__author__ = "Guerrilla Content Factory"

from .browser import StealthBrowser
from .suno_automation import SunoAutomation
from .config import Config

__all__ = [
    "StealthBrowser",
    "SunoAutomation",
    "Config"
]

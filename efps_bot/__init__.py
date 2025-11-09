"""
EFPS Bot Package
================

A comprehensive automation package for the EFPS Gujarat portal.

Modules:
    automation: Main bot orchestration
    login: Login flow automation
    device_handler: Biometric device management
    post_login: Post-authentication navigation
    utils: Utility functions and helpers
    tests: Testing and validation
    scheduler: Task scheduling functionality
"""

from .automation import EFPSBot
from .config import EFPSConfig
from .browser_manager import BrowserManager

__version__ = "1.0.0"
__author__ = "Kilo Code"

__all__ = [
    "EFPSBot",
    "EFPSConfig", 
    "BrowserManager"
]
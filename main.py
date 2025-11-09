"""
EFPS Gujarat Login Bot - Main Entry Point
=========================================

This is the main entry point for the EFPS (e-Filing Processing System) 
automation bot for Gujarat. It provides a robust Selenium-based automation
that handles login, biometric authentication, and post-login navigation.

Author: Kilo Code
Version: 1.0.0
"""

import argparse
import sys
import os
import logging
from datetime import datetime
from pathlib import Path
import json

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from efps_bot.automation import EFPSBot
from efps_bot.utils import setup_logging, load_config, notify_operator
from efps_bot.scheduler import setup_scheduler


def create_directories():
    """Create necessary directories if they don't exist."""
    directories = ['logs', 'artifacts', 'screenshots', 'cookies']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)


def main():
    """Main entry point for the EFPS bot."""
    parser = argparse.ArgumentParser(
        description="EFPS Gujarat Portal Automation Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Run in interactive mode
  python main.py --headless         # Run in headless mode (not recommended)
  python main.py --profile-dir ./browser-profile  # Use persistent browser profile
  python main.py --schedule "0 9 * * 1-5"  # Run scheduled (weekdays at 9 AM)
  python main.py --test             # Run smoke test only

Note: Headless mode will not work for CAPTCHA/biometric authentication.
        """
    )
    
    parser.add_argument(
        '--headless',
        action='store_true',
        help='Run browser in headless mode (WARNING: Manual steps will fail)'
    )
    
    parser.add_argument(
        '--profile-dir',
        type=str,
        default=None,
        help='Path to Chrome profile directory (default: your real Chrome profile)'
    )
    
    parser.add_argument(
        '--schedule',
        type=str,
        help='Run on schedule using cron expression (e.g., "0 9 * * 1-5")'
    )
    
    parser.add_argument(
        '--test',
        action='store_true',
        help='Run smoke test only (verify selectors and page loading)'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )
    
    parser.add_argument(
        '--force-login',
        action='store_true',
        help='Force new login (ignore saved cookies)'
    )

    parser.add_argument(
        '--keep-browser-open',
        action='store_true',
        help='Keep browser open after automation completes (for debugging)'
    )

    parser.add_argument(
        '--browser',
        type=str,
        choices=['chrome', 'edge', 'auto'],
        default='auto',
        help='Browser to use (chrome, edge, or auto-detect)'
    )

    args = parser.parse_args()
    
    # Create necessary directories
    create_directories()
    
    # Setup logging
    log_level = logging.DEBUG if args.debug else logging.INFO
    setup_logging(log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info("EFPS Gujarat Automation Bot Starting")
    logger.info("=" * 60)
    
    try:
        # Load configuration
        config = load_config()
        
        if not config.get('EFPS_USER') or not config.get('EFPS_PASS'):
            logger.error("Missing credentials. Please set EFPS_USER and EFPS_PASS in .env file")
            return 1
        
        if args.schedule:
            logger.info(f"Setting up scheduler with cron expression: {args.schedule}")
            setup_scheduler(args, config)
            return 0
        
        if args.test:
            logger.info("Running smoke test...")
            # Import and run test
            from efps_bot.tests import run_smoke_test
            success = run_smoke_test(headless=args.headless, profile_dir=args.profile_dir)
            return 0 if success else 1
        
        # Run automation
        bot = EFPSBot(
            headless=args.headless,
            profile_dir=args.profile_dir,
            force_login=args.force_login,
            debug=args.debug,
            keep_browser_open=args.keep_browser_open,
            browser=args.browser
        )

        logger.info("Starting EFPS automation...")
        result = bot.run()

        if result:
            logger.info("EFPS automation completed successfully!")
            notify_operator("EFPS automation completed successfully!", "success")
        else:
            logger.error("EFPS automation failed!")
            notify_operator("EFPS automation failed!", "error")

        # Keep browser open if requested
        if args.keep_browser_open and hasattr(bot, 'browser_manager') and bot.browser_manager.driver:
            logger.info("Keeping browser open for debugging...")
            logger.info("Press Ctrl+C to close browser and exit")
            try:
                while True:
                    import time
                    time.sleep(1)
            except KeyboardInterrupt:
                logger.info("Closing browser...")

        return 0 if result else 1
        
    except KeyboardInterrupt:
        logger.info("Automation interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return 1
    finally:
        logger.info("EFPS automation bot shutdown")


if __name__ == "__main__":
    sys.exit(main())
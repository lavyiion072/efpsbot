"""
EFPS Bot Scheduler Module
=========================

Task scheduling functionality for automated EFPS bot execution.
Supports cron-like scheduling and periodic runs.
"""

import time
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.memory import MemoryJobStore
# APScheduler executor imports with fallbacks
try:
    # APScheduler 4.x+
    from apscheduler.executors.asyncio import AsyncIOExecutor  # type: ignore
    from apscheduler.executors.threadpool import ThreadPoolExecutor  # type: ignore
except ImportError:
    try:
        # APScheduler 3.x fallback
        from apscheduler.executors.asyncio import AsyncIOExecutor  # type: ignore
        from apscheduler.executors.pool import ThreadPoolExecutor  # type: ignore
    except ImportError:
        # Minimal fallback for basic functionality
        ThreadPoolExecutor = None  # type: ignore
        AsyncIOExecutor = None  # type: ignore

from .automation import EFPSBot
from .utils import notify_operator, setup_logging


class EFPSScheduler:
    """
    Scheduler for automated EFPS bot execution.
    
    Provides cron-like scheduling capabilities and periodic task execution.
    Supports both blocking and background scheduling modes.
    """
    
    def __init__(self, headless=False, profile_dir=None, force_login=False, debug=False):
        """
        Initialize the EFPS scheduler.
        
        Args:
            headless (bool): Run browser in headless mode
            profile_dir (str): Browser profile directory
            force_login (bool): Force new login on each run
            debug (bool): Enable debug logging
        """
        self.headless = headless
        self.profile_dir = profile_dir
        self.force_login = force_login
        self.debug = debug
        
        self.logger = logging.getLogger(__name__)
        self.scheduler = None
        
        # Job tracking
        self.jobs = []
        self.last_run = None
        self.run_count = 0
        
        self.logger.info("EFPS Scheduler initialized")
    
    def setup_scheduler(self, blocking=True):
        """
        Setup the APScheduler instance.
        
        Args:
            blocking (bool): Use blocking scheduler (default True)
        """
        jobstores = {
            'default': MemoryJobStore()
        }
        
        executors = {}
        if ThreadPoolExecutor:
            executors['default'] = ThreadPoolExecutor(1)  # Single thread for browser operations
        if AsyncIOExecutor:
            executors['asyncio'] = AsyncIOExecutor()

        # Fallback if no executors available
        if not executors:
            self.logger.warning("No APScheduler executors available, scheduler may not work properly")
            executors = {'default': None}
        
        job_defaults = {
            'coalesce': True,  # Combine multiple instances
            'max_instances': 1,  # Only one instance at a time
            'misfire_grace_time': 30  # 30 seconds grace time
        }
        
        if blocking:
            self.scheduler = BlockingScheduler(
                jobstores=jobstores,
                executors=executors,
                job_defaults=job_defaults,
                timezone='Asia/Kolkata'  # IST timezone
            )
        else:
            self.scheduler = BackgroundScheduler(
                jobstores=jobstores,
                executors=executors,
                job_defaults=job_defaults,
                timezone='Asia/Kolkata'
            )
        
        self.logger.info(f"Scheduler setup complete (blocking: {blocking})")
    
    def add_cron_job(self, cron_expression, job_id=None, **kwargs):
        """
        Add a cron job to the scheduler.
        
        Args:
            cron_expression (str): Cron expression (e.g., "0 9 * * 1-5")
            job_id (str): Unique job identifier
            **kwargs: Additional arguments for the job
            
        Returns:
            str: Job ID
        """
        if not self.scheduler:
            self.setup_scheduler()
        
        if not job_id:
            job_id = f"efps_job_{len(self.jobs) + 1}"
        
        # Parse cron expression
        try:
            trigger = CronTrigger.from_crontab(cron_expression)
        except Exception as e:
            self.logger.error(f"Invalid cron expression '{cron_expression}': {str(e)}")
            raise ValueError(f"Invalid cron expression: {cron_expression}")
        
        # Add job
        job = self.scheduler.add_job(
            func=self._run_efps_job,
            trigger=trigger,
            id=job_id,
            name=f"EFPS Automation - {job_id}",
            kwargs=kwargs,
            replace_existing=True
        )
        
        self.jobs.append(job)
        self.logger.info(f"Added cron job: {job_id} with schedule '{cron_expression}'")
        
        return job_id
    
    def add_interval_job(self, hours=0, minutes=0, seconds=0, job_id=None, **kwargs):
        """
        Add an interval job to the scheduler.
        
        Args:
            hours (int): Hours between runs
            minutes (int): Minutes between runs
            seconds (int): Seconds between runs
            job_id (str): Unique job identifier
            **kwargs: Additional arguments for the job
            
        Returns:
            str: Job ID
        """
        if not self.scheduler:
            self.setup_scheduler()
        
        if not job_id:
            job_id = f"efps_interval_job_{len(self.jobs) + 1}"
        
        # Calculate interval
        interval_seconds = hours * 3600 + minutes * 60 + seconds
        
        if interval_seconds <= 0:
            raise ValueError("Interval must be greater than 0")
        
        # Add job
        job = self.scheduler.add_job(
            func=self._run_efps_job,
            trigger="interval",
            seconds=interval_seconds,
            id=job_id,
            name=f"EFPS Automation - {job_id}",
            kwargs=kwargs,
            replace_existing=True
        )
        
        self.jobs.append(job)
        self.logger.info(f"Added interval job: {job_id} every {interval_seconds} seconds")
        
        return job_id
    
    def add_daily_job(self, hour=9, minute=0, job_id=None, **kwargs):
        """
        Add a daily job to the scheduler.
        
        Args:
            hour (int): Hour of day (0-23)
            minute (int): Minute of hour (0-59)
            job_id (str): Unique job identifier
            **kwargs: Additional arguments for the job
            
        Returns:
            str: Job ID
        """
        cron_expression = f"{minute} {hour} * * *"
        return self.add_cron_job(cron_expression, job_id, **kwargs)
    
    def add_weekday_job(self, hour=9, minute=0, job_id=None, **kwargs):
        """
        Add a weekday job to the scheduler (Monday-Friday).
        
        Args:
            hour (int): Hour of day (0-23)
            minute (int): Minute of hour (0-59)
            job_id (str): Unique job identifier
            **kwargs: Additional arguments for the job
            
        Returns:
            str: Job ID
        """
        cron_expression = f"{minute} {hour} * * 1-5"
        return self.add_cron_job(cron_expression, job_id, **kwargs)
    
    def _run_efps_job(self, **kwargs):
        """
        Execute the EFPS automation job.
        
        Args:
            **kwargs: Arguments passed to the job
        """
        self.run_count += 1
        self.last_run = datetime.now()
        
        self.logger.info("=" * 60)
        self.logger.info(f"Starting scheduled EFPS job #{self.run_count}")
        self.logger.info(f"Time: {self.last_run}")
        self.logger.info("=" * 60)
        
        try:
            # Create bot instance
            bot = EFPSBot(
                headless=self.headless,
                profile_dir=self.profile_dir,
                force_login=self.force_login,
                debug=self.debug
            )
            
            # Run automation
            success = bot.run()
            
            if success:
                self.logger.info(f"Scheduled job #{self.run_count} completed successfully")
                notify_operator(f"EFPS scheduled job #{self.run_count} completed successfully!", "success")
            else:
                self.logger.error(f"Scheduled job #{self.run_count} failed")
                notify_operator(f"EFPS scheduled job #{self.run_count} failed!", "error")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Scheduled job #{self.run_count} error: {str(e)}")
            notify_operator(f"EFPS scheduled job #{self.run_count} error: {str(e)}", "error")
            return False
    
    def start(self, blocking=True):
        """
        Start the scheduler.
        
        Args:
            blocking (bool): Block execution (for blocking scheduler)
        """
        if not self.scheduler:
            self.setup_scheduler(blocking=blocking)
        
        self.logger.info("Starting EFPS scheduler...")
        
        try:
            if blocking:
                self.logger.info("Scheduler running in blocking mode. Press Ctrl+C to exit.")
                self.scheduler.start()
            else:
                self.logger.info("Scheduler running in background mode.")
                self.scheduler.start()
                
        except KeyboardInterrupt:
            self.logger.info("Scheduler interrupted by user")
            self.stop()
        except Exception as e:
            self.logger.error(f"Scheduler error: {str(e)}")
            raise
    
    def stop(self):
        """
        Stop the scheduler.
        """
        if self.scheduler:
            self.logger.info("Stopping EFPS scheduler...")
            self.scheduler.shutdown(wait=True)
            self.logger.info("Scheduler stopped")
    
    def get_status(self):
        """
        Get scheduler status information.
        
        Returns:
            dict: Status information
        """
        status = {
            'running': self.scheduler and self.scheduler.running if self.scheduler else False,
            'jobs_count': len(self.jobs),
            'run_count': self.run_count,
            'last_run': self.last_run.isoformat() if self.last_run else None,
            'jobs': []
        }
        
        if self.scheduler:
            for job in self.scheduler.get_jobs():
                job_info = {
                    'id': job.id,
                    'name': job.name,
                    'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
                    'trigger': str(job.trigger)
                }
                status['jobs'].append(job_info)
        
        return status
    
    def list_jobs(self):
        """
        List all scheduled jobs.
        
        Returns:
            list: List of job information
        """
        if not self.scheduler:
            return []
        
        jobs_info = []
        for job in self.scheduler.get_jobs():
            job_info = {
                'id': job.id,
                'name': job.name,
                'next_run': job.next_run_time,
                'trigger': str(job.trigger)
            }
            jobs_info.append(job_info)
        
        return jobs_info
    
    def remove_job(self, job_id):
        """
        Remove a job from the scheduler.
        
        Args:
            job_id (str): Job ID to remove
            
        Returns:
            bool: True if job removed, False otherwise
        """
        if not self.scheduler:
            return False
        
        try:
            self.scheduler.remove_job(job_id)
            self.logger.info(f"Removed job: {job_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to remove job {job_id}: {str(e)}")
            return False


def setup_scheduler(args, config):
    """
    Setup and start the EFPS scheduler based on command line arguments.
    
    Args:
        args: Parsed command line arguments
        config: EFPS configuration
    """
    logger = logging.getLogger(__name__)
    
    try:
        # Create scheduler
        scheduler = EFPSScheduler(
            headless=args.headless,
            profile_dir=args.profile_dir,
            force_login=args.force_login,
            debug=args.debug
        )
        
        # Parse schedule expression
        if args.schedule:
            # Try to parse as cron expression
            try:
                scheduler.add_cron_job(args.schedule, job_id="main_schedule")
                logger.info(f"Scheduled EFPS automation with cron expression: {args.schedule}")
            except ValueError:
                logger.error(f"Invalid cron expression: {args.schedule}")
                logger.info("Examples of valid cron expressions:")
                logger.info("  '0 9 * * *'     - Daily at 9:00 AM")
                logger.info("  '0 9 * * 1-5'   - Weekdays at 9:00 AM")
                logger.info("  '*/30 9-17 * * 1-5' - Every 30 minutes during work hours")
                return
        
        # Start scheduler
        scheduler.start(blocking=True)
        
    except Exception as e:
        logger.error(f"Scheduler setup failed: {str(e)}")
        raise


def create_sample_schedules():
    """
    Create sample scheduler configurations for common use cases.
    
    Returns:
        dict: Sample schedule configurations
    """
    return {
        'daily_9am': {
            'description': 'Daily at 9:00 AM',
            'cron': '0 9 * * *',
            'function': 'add_daily_job',
            'args': {'hour': 9, 'minute': 0}
        },
        'weekdays_9am': {
            'description': 'Weekdays at 9:00 AM (Monday-Friday)',
            'cron': '0 9 * * 1-5',
            'function': 'add_weekday_job',
            'args': {'hour': 9, 'minute': 0}
        },
        'hourly': {
            'description': 'Every hour',
            'cron': '0 * * * *',
            'function': 'add_cron_job',
            'args': {'cron_expression': '0 * * * *'}
        },
        'every_4_hours': {
            'description': 'Every 4 hours',
            'cron': '0 */4 * * *',
            'function': 'add_interval_job',
            'args': {'hours': 4}
        },
        'work_hours': {
            'description': 'Every 2 hours during work hours (9 AM - 5 PM)',
            'cron': '0 9-17/2 * * 1-5',
            'function': 'add_cron_job',
            'args': {'cron_expression': '0 9-17/2 * * 1-5'}
        }
    }


if __name__ == "__main__":
    # Example usage
    import argparse
    
    parser = argparse.ArgumentParser(description="EFPS Scheduler Example")
    parser.add_argument('--schedule', type=str, help='Cron expression for scheduling')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--profile-dir', type=str, help='Browser profile directory')
    
    example_args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    
    # Create scheduler
    scheduler = EFPSScheduler(
        headless=example_args.headless,
        profile_dir=example_args.profile_dir
    )
    
    # Add sample job
    if example_args.schedule:
        scheduler.add_cron_job(example_args.schedule)
    
    # Start scheduler
    scheduler.start()
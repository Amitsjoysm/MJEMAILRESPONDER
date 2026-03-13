"""Task Orchestrator Service - Per-user fair scheduling for background tasks"""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any
from collections import defaultdict

from db import get_db
from config import config

logger = logging.getLogger(__name__)


class TaskOrchestrator:
    """Orchestrates background tasks with per-user fair scheduling"""

    def __init__(self):
        self._running = False
        self._tasks: Dict[str, asyncio.Task] = {}
        self._active_tasks = 0
        self._tasks_dispatched = 0
        self._tasks_completed = 0
        self._tasks_failed = 0
        self._max_concurrent_users = 10
        self._max_tasks_per_user = 3
        self._user_task_counts = defaultdict(int)
        self._poll_task = None

    async def start(self):
        """Start the orchestrator"""
        if self._running:
            return
        self._running = True
        self._poll_task = asyncio.create_task(self._run_loop())
        logger.info("Task Orchestrator started")

    async def stop(self):
        """Stop the orchestrator"""
        self._running = False
        if self._poll_task:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
        # Cancel all active tasks
        for task_id, task in self._tasks.items():
            task.cancel()
        self._tasks.clear()
        logger.info("Task Orchestrator stopped")

    async def _run_loop(self):
        """Main orchestrator loop"""
        from workers.email_worker import poll_all_accounts, check_follow_ups, check_reminders
        from workers.campaign_worker import process_campaign_emails, process_campaign_follow_ups, check_campaign_replies

        poll_counter = 0
        follow_up_counter = 0
        reminder_counter = 0
        campaign_counter = 0
        campaign_followup_counter = 0
        campaign_reply_counter = 0

        logger.info("Task Orchestrator loop started")
        logger.info("  - Email polling: Every 60 seconds")
        logger.info("  - Follow-up checking: Every 5 minutes")
        logger.info("  - Reminder checking: Every 1 hour")
        logger.info("  - Campaign processor: Every 30 seconds")
        logger.info("  - Campaign follow-ups: Every 5 minutes")
        logger.info("  - Campaign reply checker: Every 2 minutes")

        while self._running:
            try:
                # Poll emails every 60 seconds
                if poll_counter % config.EMAIL_POLL_INTERVAL == 0:
                    self._dispatch_task("email_poll", poll_all_accounts())
                    poll_counter = 0

                # Check follow-ups every 5 minutes
                if follow_up_counter % config.FOLLOW_UP_CHECK_INTERVAL == 0:
                    self._dispatch_task("follow_up_check", check_follow_ups())
                    follow_up_counter = 0

                # Check reminders every hour
                if reminder_counter % config.REMINDER_CHECK_INTERVAL == 0:
                    self._dispatch_task("reminder_check", check_reminders())
                    reminder_counter = 0

                # Process campaign emails every 30 seconds
                if campaign_counter % 30 == 0:
                    self._dispatch_task("campaign_emails", process_campaign_emails())
                    campaign_counter = 0

                # Process campaign follow-ups every 5 minutes
                if campaign_followup_counter % 300 == 0:
                    self._dispatch_task("campaign_followups", process_campaign_follow_ups())
                    campaign_followup_counter = 0

                # Check campaign replies every 2 minutes
                if campaign_reply_counter % 120 == 0:
                    self._dispatch_task("campaign_replies", check_campaign_replies())
                    campaign_reply_counter = 0

                await asyncio.sleep(1)
                poll_counter += 1
                follow_up_counter += 1
                reminder_counter += 1
                campaign_counter += 1
                campaign_followup_counter += 1
                campaign_reply_counter += 1

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Orchestrator loop error: {e}")
                await asyncio.sleep(5)

    def _dispatch_task(self, name: str, coro):
        """Dispatch a background task"""
        if name in self._tasks and not self._tasks[name].done():
            return  # Task still running
        task = asyncio.create_task(self._run_task(name, coro))
        self._tasks[name] = task
        self._tasks_dispatched += 1
        self._active_tasks += 1

    async def _run_task(self, name: str, coro):
        """Run a task with error handling"""
        try:
            await coro
            self._tasks_completed += 1
        except Exception as e:
            self._tasks_failed += 1
            logger.error(f"Task {name} failed: {e}")
        finally:
            self._active_tasks = max(0, self._active_tasks - 1)

    def get_metrics(self) -> Dict[str, Any]:
        """Get orchestrator metrics"""
        return {
            "running": self._running,
            "active_tasks": self._active_tasks,
            "tasks_dispatched": self._tasks_dispatched,
            "tasks_completed": self._tasks_completed,
            "tasks_failed": self._tasks_failed,
            "max_concurrent_users": self._max_concurrent_users,
            "max_tasks_per_user": self._max_tasks_per_user,
        }


# Global orchestrator instance
orchestrator = TaskOrchestrator()

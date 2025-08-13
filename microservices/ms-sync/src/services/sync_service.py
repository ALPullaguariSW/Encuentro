"""
Sync service for handling inter-microservice data synchronization
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import asyncio
import logging
import httpx
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from ..core.config import settings

logger = logging.getLogger(__name__)


class SyncService:
    """Service for managing data synchronization between microservices"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.sync_jobs = {}
        self.is_running = False
        
    async def start_scheduler(self):
        """Start the synchronization scheduler"""
        try:
            if not self.is_running:
                self.scheduler.start()
                self.is_running = True
                logger.info("Sync scheduler started successfully")
                
                # Setup default sync jobs
                await self.setup_default_sync_jobs()
                
        except Exception as e:
            logger.error(f"Error starting sync scheduler: {e}")
            raise
    
    async def stop_scheduler(self):
        """Stop the synchronization scheduler"""
        try:
            if self.is_running:
                self.scheduler.shutdown()
                self.is_running = False
                logger.info("Sync scheduler stopped successfully")
        except Exception as e:
            logger.error(f"Error stopping sync scheduler: {e}")
            raise
    
    async def schedule_sync_job(
        self, 
        job_name: str, 
        sync_function: str,
        interval_minutes: int = 5,
        enabled: bool = True
    ):
        """Schedule a new sync job"""
        try:
            if job_name in self.sync_jobs:
                # Remove existing job if it exists
                self.scheduler.remove_job(job_name)
            
            if enabled:
                # Add new job
                job = self.scheduler.add_job(
                    func=self._run_sync_function,
                    trigger=IntervalTrigger(minutes=interval_minutes),
                    args=[sync_function],
                    id=job_name,
                    name=job_name,
                    replace_existing=True
                )
                
                self.sync_jobs[job_name] = {
                    "job": job,
                    "function": sync_function,
                    "interval_minutes": interval_minutes,
                    "enabled": enabled,
                    "last_run": None,
                    "next_run": job.next_run_time,
                    "status": "scheduled"
                }
                
                logger.info(f"Sync job '{job_name}' scheduled successfully")
            else:
                self.sync_jobs[job_name] = {
                    "job": None,
                    "function": sync_function,
                    "interval_minutes": interval_minutes,
                    "enabled": False,
                    "last_run": None,
                    "next_run": None,
                    "status": "disabled"
                }
                
        except Exception as e:
            logger.error(f"Error scheduling sync job '{job_name}': {e}")
            raise
    
    async def remove_sync_job(self, job_name: str):
        """Remove a sync job"""
        try:
            if job_name in self.sync_jobs:
                if self.sync_jobs[job_name]["job"]:
                    self.scheduler.remove_job(job_name)
                
                del self.sync_jobs[job_name]
                logger.info(f"Sync job '{job_name}' removed successfully")
                
        except Exception as e:
            logger.error(f"Error removing sync job '{job_name}': {e}")
            raise
    
    async def _run_sync_function(self, sync_function: str):
        """Run a specific sync function"""
        try:
            job_name = f"{sync_function}_sync"
            if job_name in self.sync_jobs:
                self.sync_jobs[job_name]["status"] = "running"
                self.sync_jobs[job_name]["last_run"] = datetime.utcnow()
            
            logger.info(f"Running sync function: {sync_function}")
            
            # Run the appropriate sync function
            if sync_function == "users":
                await self._sync_users()
            elif sync_function == "events":
                await self._sync_events()
            elif sync_function == "venues":
                await self._sync_venues()
            elif sync_function == "purchases":
                await self._sync_purchases()
            elif sync_function == "notifications":
                await self._sync_notifications()
            else:
                logger.warning(f"Unknown sync function: {sync_function}")
                return
            
            # Update job status
            if job_name in self.sync_jobs:
                self.sync_jobs[job_name]["status"] = "completed"
                self.sync_jobs[job_name]["next_run"] = self.scheduler.get_job(job_name).next_run_time
            
            logger.info(f"Sync function '{sync_function}' completed successfully")
            
        except Exception as e:
            logger.error(f"Error running sync function '{sync_function}': {e}")
            
            # Update job status
            job_name = f"{sync_function}_sync"
            if job_name in self.sync_jobs:
                self.sync_jobs[job_name]["status"] = "failed"
    
    async def run_users_sync(self):
        """Manually run users synchronization"""
        await self._run_sync_function("users")
    
    async def run_events_sync(self):
        """Manually run events synchronization"""
        await self._run_sync_function("events")
    
    async def run_venues_sync(self):
        """Manually run venues synchronization"""
        await self._run_sync_function("venues")
    
    async def run_purchases_sync(self):
        """Manually run purchases synchronization"""
        await self._run_sync_function("purchases")
    
    async def run_notifications_sync(self):
        """Manually run notifications synchronization"""
        await self._run_sync_function("notifications")
    
    async def run_full_sync(self):
        """Run all synchronization functions"""
        try:
            logger.info("Starting full synchronization")
            
            sync_functions = ["users", "events", "venues", "purchases", "notifications"]
            
            for sync_function in sync_functions:
                try:
                    await self._run_sync_function(sync_function)
                    # Add delay between syncs to avoid overwhelming services
                    await asyncio.sleep(1)
                except Exception as e:
                    logger.error(f"Error in {sync_function} sync: {e}")
                    continue
            
            logger.info("Full synchronization completed")
            
        except Exception as e:
            logger.error(f"Error in full synchronization: {e}")
            raise
    
    async def get_sync_status(self) -> Dict[str, Any]:
        """Get the current status of all sync jobs"""
        try:
            status = {
                "scheduler_running": self.is_running,
                "total_jobs": len(self.sync_jobs),
                "jobs": {}
            }
            
            for job_name, job_info in self.sync_jobs.items():
                status["jobs"][job_name] = {
                    "function": job_info["function"],
                    "interval_minutes": job_info["interval_minutes"],
                    "enabled": job_info["enabled"],
                    "status": job_info["status"],
                    "last_run": job_info["last_run"].isoformat() if job_info["last_run"] else None,
                    "next_run": job_info["next_run"].isoformat() if job_info["next_run"] else None
                }
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting sync status: {e}")
            return {}
    
    async def setup_default_sync_jobs(self):
        """Setup default synchronization jobs"""
        try:
            default_jobs = [
                ("users_sync", "users", 10),      # Every 10 minutes
                ("events_sync", "events", 5),     # Every 5 minutes
                ("venues_sync", "venues", 15),    # Every 15 minutes
                ("purchases_sync", "purchases", 2), # Every 2 minutes
                ("notifications_sync", "notifications", 1) # Every minute
            ]
            
            for job_name, function, interval in default_jobs:
                enabled = getattr(settings, f"enable_{function}_sync", True)
                await self.schedule_sync_job(job_name, function, interval, enabled)
            
            logger.info("Default sync jobs configured successfully")
            
        except Exception as e:
            logger.error(f"Error setting up default sync jobs: {e}")
            raise
    
    async def validate_sync_config(self) -> Dict[str, Any]:
        """Validate the current sync configuration"""
        try:
            validation_result = {
                "valid": True,
                "errors": [],
                "warnings": []
            }
            
            # Check if scheduler is running
            if not self.is_running:
                validation_result["warnings"].append("Scheduler is not running")
            
            # Check if all required jobs are configured
            required_jobs = ["users", "events", "venues", "purchases", "notifications"]
            for job in required_jobs:
                job_name = f"{job}_sync"
                if job_name not in self.sync_jobs:
                    validation_result["errors"].append(f"Required job '{job_name}' not configured")
                elif not self.sync_jobs[job_name]["enabled"]:
                    validation_result["warnings"].append(f"Job '{job_name}' is disabled")
            
            # Check for errors
            if validation_result["errors"]:
                validation_result["valid"] = False
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating sync config: {e}")
            return {"valid": False, "errors": [str(e)], "warnings": []}
    
    async def get_sync_metrics(self) -> Dict[str, Any]:
        """Get synchronization metrics"""
        try:
            metrics = {
                "total_jobs": len(self.sync_jobs),
                "enabled_jobs": len([j for j in self.sync_jobs.values() if j["enabled"]]),
                "running_jobs": len([j for j in self.sync_jobs.values() if j["status"] == "running"]),
                "completed_jobs": len([j for j in self.sync_jobs.values() if j["status"] == "completed"]),
                "failed_jobs": len([j for j in self.sync_jobs.values() if j["status"] == "failed"]),
                "scheduler_uptime": datetime.utcnow() - self.scheduler.start_time if self.is_running else None
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error getting sync metrics: {e}")
            return {}
    
    # Individual sync function implementations
    async def _sync_users(self):
        """Synchronize user data from auth service"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{settings.auth_service_url}/users/sync")
                if response.status_code == 200:
                    logger.info("Users synchronization completed successfully")
                else:
                    logger.warning(f"Users synchronization returned status {response.status_code}")
        except Exception as e:
            logger.error(f"Error synchronizing users: {e}")
            raise
    
    async def _sync_events(self):
        """Synchronize event data from eventos service"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{settings.eventos_service_url}/events/sync")
                if response.status_code == 200:
                    logger.info("Events synchronization completed successfully")
                else:
                    logger.warning(f"Events synchronization returned status {response.status_code}")
        except Exception as e:
            logger.error(f"Error synchronizing events: {e}")
            raise
    
    async def _sync_venues(self):
        """Synchronize venue data from localidades service"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{settings.localidades_service_url}/venues/sync")
                if response.status_code == 200:
                    logger.info("Venues synchronization completed successfully")
                else:
                    logger.warning(f"Venues synchronization returned status {response.status_code}")
        except Exception as e:
            logger.error(f"Error synchronizing venues: {e}")
            raise
    
    async def _sync_purchases(self):
        """Synchronize purchase data from compras service"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{settings.compras_service_url}/purchases/sync")
                if response.status_code == 200:
                    logger.info("Purchases synchronization completed successfully")
                else:
                    logger.warning(f"Purchases synchronization returned status {response.status_code}")
        except Exception as e:
            logger.error(f"Error synchronizing purchases: {e}")
            raise
    
    async def _sync_notifications(self):
        """Synchronize notification data from notificaciones service"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{settings.notificaciones_service_url}/notifications/sync")
                if response.status_code == 200:
                    logger.info("Notifications synchronization completed successfully")
                else:
                    logger.warning(f"Notifications synchronization returned status {response.status_code}")
        except Exception as e:
            logger.error(f"Error synchronizing notifications: {e}")
            raise

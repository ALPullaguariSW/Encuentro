"""
Status service for monitoring system and microservice health
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import logging
import httpx
import psutil
import platform

from ..core.config import settings

logger = logging.getLogger(__name__)


class StatusService:
    """Service for monitoring system and microservice status"""
    
    def __init__(self):
        self.start_time = datetime.utcnow()
        self.error_logs = []
        self.performance_metrics = []
        
    async def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        try:
            # CPU information
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            
            # Memory information
            memory = psutil.virtual_memory()
            
            # Disk information
            disk = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            # Network information
            network = psutil.net_io_counters()
            
            # Process information
            process = psutil.Process()
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "system": {
                    "platform": platform.system(),
                    "platform_version": platform.version(),
                    "architecture": platform.architecture()[0],
                    "processor": platform.processor(),
                    "hostname": platform.node()
                },
                "cpu": {
                    "usage_percent": cpu_percent,
                    "count": cpu_count,
                    "frequency_mhz": cpu_freq.current if cpu_freq else None,
                    "frequency_min_mhz": cpu_freq.min if cpu_freq else None,
                    "frequency_max_mhz": cpu_freq.max if cpu_freq else None
                },
                "memory": {
                    "total_gb": round(memory.total / (1024**3), 2),
                    "available_gb": round(memory.available / (1024**3), 2),
                    "used_gb": round(memory.used / (1024**3), 2),
                    "usage_percent": memory.percent
                },
                "disk": {
                    "total_gb": round(disk.total / (1024**3), 2),
                    "used_gb": round(disk.used / (1024**3), 2),
                    "free_gb": round(disk.free / (1024**3), 2),
                    "usage_percent": round((disk.used / disk.total) * 100, 2)
                },
                "network": {
                    "bytes_sent": network.bytes_sent,
                    "bytes_recv": network.bytes_recv,
                    "packets_sent": network.packets_sent,
                    "packets_recv": network.packets_recv
                },
                "process": {
                    "pid": process.pid,
                    "memory_mb": round(process.memory_info().rss / (1024**2), 2),
                    "cpu_percent": process.cpu_percent(),
                    "num_threads": process.num_threads(),
                    "create_time": datetime.fromtimestamp(process.create_time()).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            return {"error": str(e)}
    
    async def check_service_health(self, service_url: str, service_name: str) -> Dict[str, Any]:
        """Check health of a specific service"""
        try:
            start_time = datetime.utcnow()
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{service_url}/health")
                
                end_time = datetime.utcnow()
                response_time = (end_time - start_time).total_seconds() * 1000  # milliseconds
                
                if response.status_code == 200:
                    health_data = response.json()
                    return {
                        "service": service_name,
                        "url": service_url,
                        "status": "healthy",
                        "response_time_ms": round(response_time, 2),
                        "timestamp": end_time.isoformat(),
                        "details": health_data
                    }
                else:
                    return {
                        "service": service_name,
                        "url": service_url,
                        "status": "unhealthy",
                        "response_time_ms": round(response_time, 2),
                        "timestamp": end_time.isoformat(),
                        "error": f"HTTP {response.status_code}"
                    }
                    
        except httpx.TimeoutException:
            return {
                "service": service_name,
                "url": service_url,
                "status": "timeout",
                "response_time_ms": None,
                "timestamp": datetime.utcnow().isoformat(),
                "error": "Request timeout"
            }
        except Exception as e:
            return {
                "service": service_name,
                "url": service_url,
                "status": "error",
                "response_time_ms": None,
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e)
            }
    
    async def check_all_services_health(self) -> Dict[str, Any]:
        """Check health of all microservices"""
        try:
            services = {
                "auth": settings.auth_service_url,
                "eventos": settings.eventos_service_url,
                "localidades": settings.localidades_service_url,
                "compras": settings.compras_service_url,
                "notificaciones": settings.notificaciones_service_url
            }
            
            health_checks = {}
            for service_name, service_url in services.items():
                health_checks[service_name] = await self.check_service_health(service_url, service_name)
            
            # Calculate overall health
            healthy_count = sum(1 for h in health_checks.values() if h["status"] == "healthy")
            total_count = len(health_checks)
            
            overall_status = "healthy" if healthy_count == total_count else "degraded"
            if healthy_count == 0:
                overall_status = "critical"
            
            return {
                "overall_status": overall_status,
                "healthy_services": healthy_count,
                "total_services": total_count,
                "timestamp": datetime.utcnow().isoformat(),
                "services": health_checks
            }
            
        except Exception as e:
            logger.error(f"Error checking all services health: {e}")
            return {"error": str(e)}
    
    async def get_sync_metrics(self) -> Dict[str, Any]:
        """Get synchronization metrics"""
        try:
            # This would typically come from the SyncService
            # For now, return basic metrics
            return {
                "total_sync_jobs": 5,
                "active_jobs": 3,
                "last_sync": datetime.utcnow().isoformat(),
                "sync_interval_minutes": settings.sync_interval_minutes,
                "batch_size": settings.batch_size,
                "max_retries": settings.max_retries
            }
            
        except Exception as e:
            logger.error(f"Error getting sync metrics: {e}")
            return {"error": str(e)}
    
    async def get_service_dependencies(self) -> Dict[str, Any]:
        """Get service dependency information"""
        try:
            return {
                "database": {
                    "type": "PostgreSQL",
                    "url": settings.database_url.split("@")[-1] if "@" in settings.database_url else "configured",
                    "status": "configured"
                },
                "cache": {
                    "type": "Redis",
                    "url": settings.redis_url,
                    "status": "configured"
                },
                "message_broker": {
                    "type": "RabbitMQ",
                    "url": settings.rabbitmq_url,
                    "status": "configured"
                },
                "service_discovery": {
                    "type": "Consul",
                    "host": settings.consul_host,
                    "port": settings.consul_port,
                    "status": "configured"
                },
                "external_services": {
                    "auth_service": settings.auth_service_url,
                    "eventos_service": settings.eventos_service_url,
                    "localidades_service": settings.localidades_service_url,
                    "compras_service": settings.compras_service_url,
                    "notificaciones_service": settings.notificaciones_service_url
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting service dependencies: {e}")
            return {"error": str(e)}
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics over time"""
        try:
            # Get current metrics
            current_metrics = await self.get_system_status()
            
            # Add to performance history (keep last 100 entries)
            self.performance_metrics.append({
                "timestamp": current_metrics["timestamp"],
                "cpu_percent": current_metrics["cpu"]["usage_percent"],
                "memory_percent": current_metrics["memory"]["usage_percent"],
                "disk_percent": current_metrics["disk"]["usage_percent"]
            })
            
            # Keep only last 100 entries
            if len(self.performance_metrics) > 100:
                self.performance_metrics = self.performance_metrics[-100:]
            
            # Calculate averages
            if self.performance_metrics:
                avg_cpu = sum(m["cpu_percent"] for m in self.performance_metrics) / len(self.performance_metrics)
                avg_memory = sum(m["memory_percent"] for m in self.performance_metrics) / len(self.performance_metrics)
                avg_disk = sum(m["disk_percent"] for m in self.performance_metrics) / len(self.performance_metrics)
                
                return {
                    "current": current_metrics,
                    "averages": {
                        "cpu_percent": round(avg_cpu, 2),
                        "memory_percent": round(avg_memory, 2),
                        "disk_percent": round(avg_disk, 2)
                    },
                    "history_count": len(self.performance_metrics),
                    "time_range": {
                        "start": self.performance_metrics[0]["timestamp"] if self.performance_metrics else None,
                        "end": self.performance_metrics[-1]["timestamp"] if self.performance_metrics else None
                    }
                }
            else:
                return {
                    "current": current_metrics,
                    "averages": None,
                    "history_count": 0,
                    "time_range": None
                }
                
        except Exception as e:
            logger.error(f"Error getting performance metrics: {e}")
            return {"error": str(e)}
    
    async def get_error_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent error logs"""
        try:
            # This would typically come from a logging service
            # For now, return basic error information
            return [
                {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": "ERROR",
                    "message": "Sample error log",
                    "service": "ms-sync"
                }
            ]
            
        except Exception as e:
            logger.error(f"Error getting error logs: {e}")
            return []
    
    async def get_uptime_info(self) -> Dict[str, Any]:
        """Get service uptime information"""
        try:
            current_time = datetime.utcnow()
            uptime = current_time - self.start_time
            
            return {
                "start_time": self.start_time.isoformat(),
                "current_time": current_time.isoformat(),
                "uptime_seconds": int(uptime.total_seconds()),
                "uptime_formatted": str(uptime).split('.')[0],  # Remove microseconds
                "uptime_days": uptime.days,
                "uptime_hours": uptime.seconds // 3600,
                "uptime_minutes": (uptime.seconds % 3600) // 60
            }
            
        except Exception as e:
            logger.error(f"Error getting uptime info: {e}")
            return {"error": str(e)}
    
    async def get_system_overview(self) -> Dict[str, Any]:
        """Get comprehensive system overview"""
        try:
            # Gather all information
            system_status = await self.get_system_status()
            services_health = await self.check_all_services_health()
            sync_metrics = await self.get_sync_metrics()
            dependencies = await self.get_service_dependencies()
            performance = await self.get_performance_metrics()
            uptime = await self.get_uptime_info()
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "overall_status": services_health.get("overall_status", "unknown"),
                "system": system_status,
                "services": services_health,
                "sync": sync_metrics,
                "dependencies": dependencies,
                "performance": performance,
                "uptime": uptime
            }
            
        except Exception as e:
            logger.error(f"Error getting system overview: {e}")
            return {"error": str(e)}

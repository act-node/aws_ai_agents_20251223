import logging
import json
import os
from datetime import datetime
from typing import Optional, Dict, Any
from logging import LoggerAdapter

try:
    import watchtower
except ImportError:
    watchtower = None

import boto3
from botocore.config import Config
import socket
from app.config import AppConfig


class JSONFormatter(logging.Formatter):
    """Format logs as JSON with standard fields and extras."""
    
    ALLOWED_EXTRAS = {
        "service", "request_id", "group", "action", 
        "status", "step", "metric", "data", "duration_ms"
    }

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "hostname": socket.gethostname(),
        }

        # Add allowed extras
        extras = {k: v for k, v in record.__dict__.items() 
                 if k in self.ALLOWED_EXTRAS and v is not None}
        if extras:
            log_entry.update(extras)
            
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_entry, ensure_ascii=False)


class Logger:
    """Simple logger wrapper with automatic setup and reliable flushing."""
    
    def __init__(self, service: str = "mimamori-ai-agent", 
                 request_id: str = None, group: str = None):
        # Always ensure service has a value
        self.context = {
            "service": service or "mimamori-ai-agent",
            "request_id": request_id,
            "group": group
        }
        LoggerService._ensure_setup()
        self._logger = LoggerAdapter(LoggerService._logger, {
            "service": service,
            "request_id": request_id,
            "group": group
        })

    def _log(self, level: int, msg: str, **kwargs) -> None:
        """Internal log method with context and reliable flushing."""
        # Merge context with any extra kwargs
        extra = {**self.context}
        if 'extra' in kwargs:
            extra.update(kwargs.pop('extra'))
        
        # Log the message
        self._logger.log(level, msg, extra=extra, **kwargs)
        
        # Force flush immediately for reliability in Docker
        self._force_flush()

    def _force_flush(self) -> None:
        """Force immediate flush to CloudWatch."""
        if LoggerService._cw_handler:
            try:
                LoggerService._cw_handler.flush()
            except Exception as e:
                print(f"Flush warning: {e}")

    def info(self, msg: str, **kwargs) -> None:
        """Log info message."""
        self._log(logging.INFO, msg, **kwargs)

    def debug(self, msg: str, **kwargs) -> None:
        """Log debug message."""
        self._log(logging.DEBUG, msg, **kwargs)

    def warning(self, msg: str, **kwargs) -> None:
        """Log warning message."""
        self._log(logging.WARNING, msg, **kwargs)

    def error(self, msg: str, exc_info: bool = True, **kwargs) -> None:
        """Log error message with traceback."""
        self._log(logging.ERROR, msg, exc_info=exc_info, **kwargs)

    def critical(self, msg: str, **kwargs) -> None:
        """Log critical message."""
        self._log(logging.CRITICAL, msg, **kwargs)

    def event(self, action: str, status: str = "info", msg: str = None, 
              data: Dict = None, level: int = logging.INFO) -> None:
        """Log a structured event."""
        self._log(level, msg or action, extra={
            "action": action,
            "status": status,
            "data": data
        })

    def step(self, step: str, msg: str, data: Any = None) -> None:
        """Log a processing step."""
        print(f"Step {step}: {msg} | data: {data}")
        self._log(logging.INFO, msg, extra={
            "step": step,
            "action": step,
            "status": "step",
            "data": str(data) if data else None
        })

    def metric(self, name: str, value: Any, unit: str = "count", 
               dims: Dict = None) -> None:
        """Log a metric."""
        self._log(logging.INFO, name, extra={
            "metric": {
                "name": name,
                "value": value,
                "unit": unit,
                "dims": dims
            }
        })


class LoggerService:
    """Backend service for logger initialization."""
    
    _logger: Optional[logging.Logger] = None
    _cw_handler: Optional[Any] = None
    _initialized = False

    @classmethod
    def setup(cls) -> None:
        """Initialize logger with CloudWatch and console handlers."""
        if cls._initialized:
            return
        cls._initialized = True
        
        # Get configuration
        region = "ap-northeast-1"
        log_group = getattr(AppConfig, "MIMAMORI_LOG_GROUP", "")
        stream_prefix = getattr(AppConfig, "MIMAMORI_LOG_STREAM_PREFIX", "mimamori-ai-agent")
        
        # Setup logger
        cls._logger = logging.getLogger()
        cls._logger.setLevel(logging.INFO)
        cls._logger.handlers.clear()
        
        # Add console handler (always)
        cls._add_console_handler()
        
        # Add CloudWatch handler (if available)
        if watchtower and log_group:
            cls._setup_cloudwatch(region, log_group, stream_prefix)
        else:
            print(f"CloudWatch disabled: watchtower={bool(watchtower)}, log_group={bool(log_group)}")

    @classmethod
    def _add_console_handler(cls) -> None:
        """Add console handler with JSON formatting."""
        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        cls._logger.addHandler(handler)
        print("Console handler added")

    @classmethod
    def _setup_cloudwatch(cls, region: str, log_group: str, stream_prefix: str) -> None:
        """Setup CloudWatch handler with proper configuration."""
        try:
            config = Config(
                region_name=region,
                connect_timeout=5,
                read_timeout=10,
                retries={'max_attempts': 2, 'mode': 'standard'}
            )
            
            logs_client = boto3.client("logs", config=config)
            cls._ensure_log_group_exists(logs_client, log_group)
            
            # More aggressive flushing for Docker reliability
            cls._cw_handler = watchtower.CloudWatchLogHandler(
                log_group=log_group,
                stream_name=stream_prefix,
                send_interval=1,  # Flush every 1 second
                max_batch_count=10,  # Smaller batches
                boto3_client=logs_client
            )
            cls._cw_handler.setFormatter(JSONFormatter())
            cls._logger.addHandler(cls._cw_handler)
            
            print(f"CloudWatch handler added: {log_group}/{stream_prefix}")
            
        except Exception as e:
            print(f"CloudWatch setup failed: {e}")
            cls._cw_handler = None

    @classmethod
    def _ensure_log_group_exists(cls, client, log_group: str) -> None:
        """Check if log group exists and create if needed."""
        try:
            response = client.describe_log_groups(
                logGroupNamePrefix=log_group,
                limit=1
            )
            exists = any(g.get("logGroupName") == log_group 
                        for g in response.get("logGroups", []))
            
            if not exists:
                client.create_log_group(logGroupName=log_group)
                print(f"Log group created: {log_group}")
        except Exception as e:
            print(f"Log group check warning: {e}")

    @classmethod
    def _ensure_setup(cls) -> None:
        """Ensure logger is initialized."""
        if cls._logger is None:
            cls.setup()

    @staticmethod
    def close() -> None:
        """Flush and close all handlers."""
        if LoggerService._cw_handler:
            try:
                LoggerService._cw_handler.flush()
                LoggerService._cw_handler.close()
            except Exception as e:
                print(f"Logger close warning: {e}")


# Convenience function to get logger
def get_logger(service: str = "mimamori-ai-agent", request_id: str = None, 
               group: str = None) -> Logger:
    """Get a logger instance with optional context."""
    return Logger(service=service, request_id=request_id, group=group)
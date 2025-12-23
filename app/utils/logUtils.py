import logging
import json
import os
from datetime import datetime
from logging import LoggerAdapter
from typing import Optional, Dict, Any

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


class LoggerService:
    """Centralized logging service with CloudWatch and console output."""
    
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
        
        # Log initialization
        # cls._logger.info("Logger initialized", extra={
        #     "action": "init",
        #     "status": "ok",
        #     "cloudwatch_enabled": cls._cw_handler is not None
        # })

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
            
            cls._cw_handler = watchtower.CloudWatchLogHandler(
                log_group=log_group,
                stream_name=stream_prefix,
                send_interval=5,
                max_batch_count=100,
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

    @classmethod
    def _safe_flush(cls) -> None:
        """Flush CloudWatch handler safely."""
        if cls._cw_handler:
            try:
                cls._cw_handler.flush()
            except Exception as e:
                print(f"CloudWatch flush warning: {e}")

    @staticmethod
    def get_service_logger(service: str = "mimamori-ai-agent", request_id: Optional[str] = None, 
                          group: Optional[str] = None) -> LoggerAdapter:
        """Get a logger adapter with service context."""
        LoggerService._ensure_setup()
        return LoggerAdapter(LoggerService._logger, {
            "service": service,
            "request_id": request_id,
            "group": group
        })

    @staticmethod
    def log_event(action: str, status: str = "info",
                  msg: Optional[str] = None, data: Optional[Dict] = None,
                  level: int = logging.INFO) -> None:
        """Log a structured event."""
        LoggerService._ensure_setup()
        logger = LoggerService.get_service_logger()

        logger.log(level, msg or action, extra={
            "action": action,
            "status": status,
            "data": data
        })
        LoggerService._safe_flush()

    @staticmethod
    def log_step(step: str, msg: str, 
                 data: Optional[Any] = None) -> None:
        """Log a processing step."""
        LoggerService._ensure_setup()
        logger = LoggerService.get_service_logger()

        print(f"Step {step}: {msg} | data: {data}")
        logger.info(str(data), extra={
            "step": step,
            "action": step,
            "status": "step",
            "data": str(data)
        })
        LoggerService._safe_flush()
    
    def log_info(msg: str, 
                 data: Optional[Any] = None) -> None:
        """Log an info message."""
        LoggerService._ensure_setup()
        logger = LoggerService.get_service_logger()
        
        logger.info(str(msg))
        LoggerService._safe_flush()

    @staticmethod
    def log_error(err: Exception, 
                  msg: Optional[str] = None, data: Optional[Dict] = None) -> None:
        """Log an error with traceback."""
        LoggerService._ensure_setup()
        logger = LoggerService.get_service_logger()

        logger.error(str(msg) or str(err), exc_info=True, extra={
            "status": "error",
            "data": data
        })

    @staticmethod
    def log_metric(logger: LoggerAdapter, name: str, value: Any,
                   unit: str = "count", dims: Optional[Dict] = None) -> None:
        """Log a metric."""
        LoggerService._ensure_setup()
        logger.info(name, extra={
            "metric": {
                "name": name,
                "value": value,
                "unit": unit,
                "dims": dims
            }
        })

    @staticmethod
    def close() -> None:
        """Flush and close all handlers."""
        if LoggerService._cw_handler:
            try:
                LoggerService._cw_handler.flush()
                LoggerService._cw_handler.close()
            except Exception as e:
                print(f"Logger close warning: {e}")
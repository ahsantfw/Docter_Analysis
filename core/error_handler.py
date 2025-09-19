"""
Error Handling and Logging for Healthcare Text-to-SQL System
Provides comprehensive error handling, logging, and monitoring
"""

import logging
import traceback
import time
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import json

class ErrorSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ErrorCategory(Enum):
    VALIDATION = "validation"
    DATABASE = "database"
    LLM = "llm"
    NETWORK = "network"
    SYSTEM = "system"
    SECURITY = "security"

@dataclass
class ErrorContext:
    """Context information for error reporting"""
    user_id: Optional[str] = None
    query: Optional[str] = None
    table_name: Optional[str] = None
    timestamp: float = None
    session_id: Optional[str] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()

class HealthcareError(Exception):
    """Base exception for healthcare system errors"""
    
    def __init__(self, message: str, category: ErrorCategory, severity: ErrorSeverity, 
                 context: Optional[ErrorContext] = None, original_error: Optional[Exception] = None):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.context = context or ErrorContext()
        self.original_error = original_error
        self.timestamp = time.time()

class ValidationError(HealthcareError):
    """Query validation errors"""
    def __init__(self, message: str, context: Optional[ErrorContext] = None, original_error: Optional[Exception] = None):
        super().__init__(message, ErrorCategory.VALIDATION, ErrorSeverity.MEDIUM, context, original_error)

class DatabaseError(HealthcareError):
    """Database operation errors"""
    def __init__(self, message: str, context: Optional[ErrorContext] = None, original_error: Optional[Exception] = None):
        super().__init__(message, ErrorCategory.DATABASE, ErrorSeverity.HIGH, context, original_error)

class LLMError(HealthcareError):
    """LLM generation errors"""
    def __init__(self, message: str, context: Optional[ErrorContext] = None, original_error: Optional[Exception] = None):
        super().__init__(message, ErrorCategory.LLM, ErrorSeverity.HIGH, context, original_error)

class SecurityError(HealthcareError):
    """Security-related errors"""
    def __init__(self, message: str, context: Optional[ErrorContext] = None, original_error: Optional[Exception] = None):
        super().__init__(message, ErrorCategory.SECURITY, ErrorSeverity.CRITICAL, context, original_error)

class ErrorHandler:
    """Main error handler for the healthcare system"""
    
    def __init__(self, log_level: str = "INFO"):
        self.logger = self._setup_logger(log_level)
        self.error_counts = {}
        self.performance_metrics = {}
    
    def _setup_logger(self, log_level: str) -> logging.Logger:
        """Setup structured logging"""
        logger = logging.getLogger("healthcare_sql")
        logger.setLevel(getattr(logging, log_level.upper()))
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # File handler (optional)
        try:
            file_handler = logging.FileHandler('healthcare_sql.log')
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except Exception:
            pass  # File logging is optional
        
        return logger
    
    def handle_error(self, error: HealthcareError) -> Dict[str, Any]:
        """Handle and log healthcare errors"""
        # Log the error
        self._log_error(error)
        
        # Track error counts
        self._track_error(error)
        
        # Return error response
        return self._create_error_response(error)
    
    def handle_exception(self, exception: Exception, context: Optional[ErrorContext] = None) -> Dict[str, Any]:
        """Handle unexpected exceptions"""
        # Convert to HealthcareError
        if isinstance(exception, HealthcareError):
            return self.handle_error(exception)
        
        # Create appropriate error type
        if "validation" in str(exception).lower():
            error = ValidationError(str(exception), context, exception)
        elif "database" in str(exception).lower() or "cosmos" in str(exception).lower():
            error = DatabaseError(str(exception), context, exception)
        elif "openai" in str(exception).lower() or "llm" in str(exception).lower():
            error = LLMError(str(exception), context, exception)
        else:
            error = HealthcareError(
                str(exception), 
                ErrorCategory.SYSTEM, 
                ErrorSeverity.MEDIUM, 
                context, 
                exception
            )
        
        return self.handle_error(error)
    
    def _log_error(self, error: HealthcareError) -> None:
        """Log error with appropriate level"""
        log_data = {
            "error_type": error.__class__.__name__,
            "message": error.message,
            "category": error.category.value,
            "severity": error.severity.value,
            "context": {
                "user_id": error.context.user_id,
                "query": error.context.query,
                "table_name": error.context.table_name,
                "session_id": error.context.session_id
            },
            "timestamp": error.timestamp
        }
        
        if error.original_error:
            log_data["original_error"] = str(error.original_error)
            log_data["traceback"] = traceback.format_exc()
        
        # Log based on severity
        if error.severity == ErrorSeverity.CRITICAL:
            self.logger.critical(json.dumps(log_data, indent=2))
        elif error.severity == ErrorSeverity.HIGH:
            self.logger.error(json.dumps(log_data, indent=2))
        elif error.severity == ErrorSeverity.MEDIUM:
            self.logger.warning(json.dumps(log_data, indent=2))
        else:
            self.logger.info(json.dumps(log_data, indent=2))
    
    def _track_error(self, error: HealthcareError) -> None:
        """Track error counts for monitoring"""
        key = f"{error.category.value}_{error.severity.value}"
        self.error_counts[key] = self.error_counts.get(key, 0) + 1
    
    def _create_error_response(self, error: HealthcareError) -> Dict[str, Any]:
        """Create user-friendly error response"""
        response = {
            "success": False,
            "error": {
                "type": error.__class__.__name__,
                "message": self._get_user_friendly_message(error),
                "category": error.category.value,
                "severity": error.severity.value,
                "timestamp": error.timestamp
            }
        }
        
        # Add context if available
        if error.context.query:
            response["error"]["query"] = error.context.query[:100] + "..." if len(error.context.query) > 100 else error.context.query
        
        return response
    
    def _get_user_friendly_message(self, error: HealthcareError) -> str:
        """Get user-friendly error message"""
        if error.category == ErrorCategory.VALIDATION:
            return "Query validation failed. Please check your question and try again."
        elif error.category == ErrorCategory.DATABASE:
            return "Database error occurred. Please try again later."
        elif error.category == ErrorCategory.LLM:
            return "AI processing error. Please rephrase your question and try again."
        elif error.category == ErrorCategory.SECURITY:
            return "Access denied. You don't have permission to access this data."
        else:
            return "An unexpected error occurred. Please try again later."
    
    def log_performance(self, operation: str, duration: float, context: Optional[ErrorContext] = None) -> None:
        """Log performance metrics"""
        self.performance_metrics[operation] = self.performance_metrics.get(operation, [])
        self.performance_metrics[operation].append(duration)
        
        self.logger.info(f"Performance: {operation} took {duration:.3f}s")
    
    def get_error_stats(self) -> Dict[str, Any]:
        """Get error statistics"""
        return {
            "error_counts": self.error_counts,
            "total_errors": sum(self.error_counts.values()),
            "performance_metrics": {
                operation: {
                    "count": len(times),
                    "avg_duration": sum(times) / len(times) if times else 0,
                    "min_duration": min(times) if times else 0,
                    "max_duration": max(times) if times else 0
                }
                for operation, times in self.performance_metrics.items()
            }
        }
    
    def reset_stats(self) -> None:
        """Reset error and performance statistics"""
        self.error_counts.clear()
        self.performance_metrics.clear()
        self.logger.info("Statistics reset")

def error_handler_decorator(func: Callable) -> Callable:
    """Decorator for automatic error handling"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            error_handler = ErrorHandler()
            context = ErrorContext()
            
            # Try to extract context from function arguments
            if args and hasattr(args[0], 'query'):
                context.query = args[0].query
            if 'query' in kwargs:
                context.query = kwargs['query']
            if 'table_name' in kwargs:
                context.table_name = kwargs['table_name']
            
            return error_handler.handle_exception(e, context)
    
    return wrapper

# Global error handler instance
error_handler = ErrorHandler()

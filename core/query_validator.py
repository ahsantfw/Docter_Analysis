"""
Query Validation and Sanitization for Healthcare Text-to-SQL System
Ensures SQL queries are safe and follow Cosmos DB syntax rules
"""

import re
import logging
from typing import List, Dict, Any, Tuple, Optional
from enum import Enum

logger = logging.getLogger(__name__)

class QueryValidationError(Exception):
    """Custom exception for query validation errors"""
    pass

class QueryType(Enum):
    SELECT = "SELECT"
    AGGREGATE = "AGGREGATE"
    INVALID = "INVALID"

class QueryValidator:
    """Validates and sanitizes SQL queries for Cosmos DB"""
    
    # Dangerous SQL patterns to block
    DANGEROUS_PATTERNS = [
        r'\b(DROP|DELETE|INSERT|UPDATE|CREATE|ALTER|TRUNCATE)\b',
        r'\b(EXEC|EXECUTE|SP_|XP_)\b',
        r'\b(UNION|UNION ALL)\b',
        r'\b(INTO|OUTFILE|DUMPFILE)\b',
        r'--.*$',  # SQL comments
        r'/\*.*?\*/',  # Multi-line comments
        r'\b(WAITFOR|DELAY)\b',
        r'\b(SHUTDOWN|RESTORE|BACKUP)\b'
    ]
    
    # Required Cosmos DB patterns
    REQUIRED_PATTERNS = [
        r'\bSELECT\b',
        r'\bFROM\s+c\b'  # Must use 'c' as container alias
    ]
    
    # Valid table names
    VALID_TABLES = [
        'bsa_metrics', 'caretracker', 'gains_losses', 'superdoc_app',
        'BSA', 'CareTracker', 'GainsLosses', 'SuperDocApp'
    ]
    
    def __init__(self):
        self.compiled_dangerous = [re.compile(pattern, re.IGNORECASE) for pattern in self.DANGEROUS_PATTERNS]
        self.compiled_required = [re.compile(pattern, re.IGNORECASE) for pattern in self.REQUIRED_PATTERNS]
    
    def validate_query(self, query: str) -> Tuple[bool, List[str]]:
        """Validate SQL query for safety and correctness"""
        errors = []
        
        # Clean the query
        clean_query = self._clean_query(query)
        
        # Check for dangerous patterns
        for pattern in self.compiled_dangerous:
            if pattern.search(clean_query):
                errors.append(f"Dangerous SQL pattern detected: {pattern.pattern}")
        
        # Check for required patterns
        for pattern in self.compiled_required:
            if not pattern.search(clean_query):
                errors.append(f"Required pattern missing: {pattern.pattern}")
        
        # Check query length
        if len(clean_query) > 10000:
            errors.append("Query too long (max 10,000 characters)")
        
        # Check for valid table references
        if not self._has_valid_table_reference(clean_query):
            errors.append("Query must reference valid healthcare tables")
        
        # Check for proper TOP usage
        if not self._has_proper_top_usage(clean_query):
            errors.append("Use TOP instead of LIMIT for Cosmos DB")
        
        return len(errors) == 0, errors
    
    def sanitize_query(self, query: str) -> str:
        """Sanitize SQL query for safe execution"""
        # Clean markdown code blocks
        clean_query = self._clean_query(query)
        
        # Ensure proper TOP usage
        clean_query = self._fix_top_usage(clean_query)
        
        # Remove any remaining dangerous patterns
        for pattern in self.compiled_dangerous:
            clean_query = pattern.sub('', clean_query)
        
        # Ensure proper formatting
        clean_query = clean_query.strip()
        
        return clean_query
    
    def _clean_query(self, query: str) -> str:
        """Clean query from markdown and extra whitespace"""
        # Remove markdown code blocks
        if query.startswith("```sql"):
            query = query[6:]
        if query.startswith("```"):
            query = query[3:]
        if query.endswith("```"):
            query = query[:-3]
        
        # Clean whitespace
        query = re.sub(r'\s+', ' ', query.strip())
        
        return query
    
    def _has_valid_table_reference(self, query: str) -> bool:
        """Check if query references valid healthcare tables"""
        # For now, allow any query that uses 'c' as container alias
        # In production, you might want to validate against specific table schemas
        return 'c' in query.lower()
    
    def _has_proper_top_usage(self, query: str) -> bool:
        """Check if query uses TOP instead of LIMIT"""
        query_lower = query.lower()
        if 'limit' in query_lower and 'top' not in query_lower:
            return False
        return True
    
    def _fix_top_usage(self, query: str) -> str:
        """Fix LIMIT to TOP usage for Cosmos DB"""
        # Simple replacement - in production, you might want more sophisticated parsing
        query = re.sub(r'\bLIMIT\s+(\d+)\b', r'TOP \1', query, flags=re.IGNORECASE)
        return query
    
    def get_query_type(self, query: str) -> QueryType:
        """Determine the type of query"""
        clean_query = self._clean_query(query)
        
        if any(pattern.search(clean_query) for pattern in self.compiled_dangerous):
            return QueryType.INVALID
        
        if re.search(r'\b(SELECT)\b', clean_query, re.IGNORECASE):
            if re.search(r'\b(COUNT|SUM|AVG|MIN|MAX|GROUP BY)\b', clean_query, re.IGNORECASE):
                return QueryType.AGGREGATE
            return QueryType.SELECT
        
        return QueryType.INVALID
    
    def validate_table_access(self, query: str, user_role: str) -> bool:
        """Validate if user role can access tables in query (placeholder)"""
        # Placeholder for future RBAC implementation
        # For now, allow all access
        return True

class QueryOptimizer:
    """Optimizes queries for better performance"""
    
    def __init__(self):
        self.max_items = 50
        self.timeout_seconds = 30
    
    def optimize_query(self, query: str) -> str:
        """Optimize query for Cosmos DB performance"""
        clean_query = query.strip()
        
        # Only add TOP if it's a regular SELECT query without DISTINCT or VALUE
        if ('top' not in clean_query.lower() and 'limit' not in clean_query.lower() and 
            'distinct' not in clean_query.lower() and 'value' not in clean_query.lower()):
            # Add TOP 50 if no limit specified for regular SELECT queries
            clean_query = f"SELECT TOP {self.max_items} * FROM c WHERE 1=1"
        elif 'limit' in clean_query.lower():
            # Replace LIMIT with TOP
            clean_query = re.sub(r'\bLIMIT\s+(\d+)\b', r'TOP \1', clean_query, flags=re.IGNORECASE)
        
        return clean_query
    
    def add_performance_hints(self, query: str) -> str:
        """Add performance hints to query"""
        # For Cosmos DB, we can add hints like enable_cross_partition_query
        # This is handled at the execution level, not in the query itself
        return query

def validate_and_sanitize_query(query: str) -> Tuple[str, bool, List[str]]:
    """Convenience function to validate and sanitize a query"""
    validator = QueryValidator()
    optimizer = QueryOptimizer()
    
    # Validate
    is_valid, errors = validator.validate_query(query)
    
    if not is_valid:
        return query, False, errors
    
    # Sanitize and optimize
    clean_query = validator.sanitize_query(query)
    optimized_query = optimizer.optimize_query(clean_query)
    
    return optimized_query, True, []

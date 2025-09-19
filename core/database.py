"""
Production Database Manager for Healthcare Text-to-SQL System
Supports multiple Cosmos DB containers with connection pooling and error handling
"""

import os
import time
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

try:
    from azure.cosmos import CosmosClient, PartitionKey
    from azure.cosmos.exceptions import CosmosResourceNotFoundError, CosmosHttpResponseError
except ImportError:
    raise ImportError("azure-cosmos not installed. Run: pip install azure-cosmos azure-identity")

# Configure logging - only show errors and warnings
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

class DatabaseType(Enum):
    COSMOS_DB = "cosmos_db"
    AZURE_SQL = "azure_sql"
    SQLITE = "sqlite"

@dataclass
class DatabaseConfig:
    """Database configuration"""
    account_name: str
    database_name: str
    connection_string: Optional[str] = None
    primary_key: Optional[str] = None
    endpoint: Optional[str] = None

class CosmosDBManager:
    """Production-ready Cosmos DB manager with connection pooling and error handling"""
    
    def __init__(self, config: DatabaseConfig):
        self.config = config
        self.client = None
        self.database = None
        self._containers = {}
        self._connection_time = None
        
    def connect(self) -> bool:
        """Establish connection to Cosmos DB"""
        try:
            if self.config.connection_string:
                self.client = CosmosClient.from_connection_string(self.config.connection_string)
            elif self.config.primary_key and self.config.endpoint:
                self.client = CosmosClient(
                    self.config.endpoint,
                    self.config.primary_key
                )
            else:
                raise ValueError("Either connection_string or primary_key+endpoint must be provided")
            
            self.database = self.client.get_database_client(self.config.database_name)
            self._connection_time = time.time()
            logger.info(f"Connected to Cosmos DB: {self.config.database_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Cosmos DB: {e}")
            return False
    
    def get_container(self, container_name: str):
        """Get container client with caching"""
        if container_name not in self._containers:
            try:
                self._containers[container_name] = self.database.get_container_client(container_name)
                logger.info(f"Connected to container: {container_name}")
            except CosmosResourceNotFoundError:
                logger.error(f"Container not found: {container_name}")
                raise
        return self._containers[container_name]
    
    def execute_query(self, container_name: str, query: str, max_items: int = 50) -> Tuple[List[Dict], float]:
        """Execute Cosmos DB query with error handling and performance tracking"""
        start_time = time.time()
        
        try:
            container = self.get_container(container_name)
            
            # Execute query with cross-partition support
            items = list(container.query_items(
                query, 
                enable_cross_partition_query=True,
                max_item_count=max_items
            ))
            
            execution_time = time.time() - start_time
            logger.info(f"Query executed in {execution_time:.3f}s, returned {len(items)} items")
            
            return items, execution_time
            
        except CosmosHttpResponseError as e:
            logger.error(f"Cosmos DB query error: {e}")
            raise RuntimeError(f"Query execution failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error executing query: {e}")
            raise RuntimeError(f"Query execution failed: {e}")
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            if not self.client:
                return self.connect()
            
            # Test with a simple query
            query = "SELECT TOP 1 * FROM c"
            container = self.get_container("BSA")  # Default test container
            items = list(container.query_items(query, enable_cross_partition_query=True))
            
            logger.info("Database connection test successful")
            return True
            
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False

class DatabaseManager:
    """Main database manager for the healthcare system"""
    
    def __init__(self, config: DatabaseConfig):
        self.config = config
        self.cosmos_manager = None
        
    def initialize(self) -> bool:
        """Initialize database connections"""
        try:
            if self.config.account_name:  # Cosmos DB
                self.cosmos_manager = CosmosDBManager(self.config)
                return self.cosmos_manager.connect()
            else:
                logger.error("No valid database configuration found")
                return False
                
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            return False
    
    def execute_query(self, table_name: str, query: str, max_items: int = 50) -> Tuple[List[Dict], float]:
        """Execute query on specified table"""
        if not self.cosmos_manager:
            raise RuntimeError("Database not initialized")
        
        # Map table names to container names
        container_mapping = {
            "bsa_metrics": "BSA",
            "caretracker": "CareTracker", 
            "gains_losses": "GainsLosses",
            "superdoc_app": "SuperDocApp"
        }
        
        container_name = container_mapping.get(table_name, table_name)
        return self.cosmos_manager.execute_query(container_name, query, max_items)
    
    def test_connection(self) -> bool:
        """Test all database connections"""
        if self.cosmos_manager:
            return self.cosmos_manager.test_connection()
        return False

def create_database_manager() -> DatabaseManager:
    """Create database manager from environment variables"""
    # Load from environment
    account_name = os.environ.get("COSMOS_DB_ACCOUNT_NAME", "")
    database_name = os.environ.get("COSMOS_DB_DATABASE_NAME", "")
    connection_string = os.environ.get("COSMOS_DB_CONNECTION_STRING", "")
    primary_key = os.environ.get("COSMOS_DB_PRIMARY_KEY", "")
    endpoint = os.environ.get("COSMOS_DB_ENDPOINT", "")
    
    # Build endpoint if not provided
    if not endpoint and account_name:
        endpoint = f"https://{account_name}.documents.azure.com:443/"
    
    config = DatabaseConfig(
        account_name=account_name,
        database_name=database_name,
        connection_string=connection_string,
        primary_key=primary_key,
        endpoint=endpoint
    )
    
    return DatabaseManager(config)

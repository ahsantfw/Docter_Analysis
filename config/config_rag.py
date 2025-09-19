"""
RAG Configuration for Healthcare Text-to-SQL System
Centralized configuration for all prompts, credentials, and settings
"""

import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

class VectorStoreType(Enum):
    GOOGLE_CLOUD = "google_cloud"
    IN_MEMORY = "in_memory"
    PINECONE = "pinecone"
    QDRANT = "qdrant"

class EmbeddingModel(Enum):
    AZURE_OPENAI = "azure_openai"
    SENTENCE_TRANSFORMERS = "sentence_transformers"
    OPENAI = "openai"

@dataclass
class DatabaseConfig:
    """Database configuration"""
    # Cosmos DB settings
    cosmos_connection_string: str = field(default_factory=lambda: os.environ.get("COSMOS_DB_CONNECTION_STRING", ""))
    cosmos_database_name: str = field(default_factory=lambda: os.environ.get("COSMOS_DB_DATABASE_NAME", "AM-Feeds"))
    cosmos_account_name: str = field(default_factory=lambda: os.environ.get("COSMOS_DB_ACCOUNT_NAME", ""))
    cosmos_primary_key: str = field(default_factory=lambda: os.environ.get("COSMOS_DB_PRIMARY_KEY", ""))
    cosmos_endpoint: str = field(default_factory=lambda: os.environ.get("COSMOS_DB_ENDPOINT", ""))
    
    # Container mappings
    container_mappings: Dict[str, str] = field(default_factory=lambda: {
        "bsa_metrics": "BSA",
        "caretracker": "CareTracker",
        "gains_losses": "GainsLosses",
        "superdoc_app": "SuperDocApp"
    })
    
    # Query settings
    max_items_per_query: int = 50
    query_timeout_seconds: int = 30
    enable_cross_partition_query: bool = True

@dataclass
class LLMConfig:
    """LLM configuration"""
    # Azure OpenAI settings
    azure_endpoint: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_ENDPOINT", ""))
    azure_api_key: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_API_KEY", ""))
    azure_api_version: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"))
    llm_model: str = field(default_factory=lambda: os.environ.get("LLM_MODEL", "gpt-4o-mini"))
    
    # OpenAI settings (fallback)
    openai_api_key: str = field(default_factory=lambda: os.environ.get("OPENAI_API_KEY", ""))
    openai_model: str = "gpt-4o-mini"
    
    # Generation settings
    temperature: float = 0.0
    max_tokens: int = 500
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0

@dataclass
class VectorStoreConfig:
    """Vector store configuration"""
    # Store type
    store_type: VectorStoreType = VectorStoreType.IN_MEMORY
    
    # Google Cloud settings
    google_cloud_project_id: str = field(default_factory=lambda: os.environ.get("GOOGLE_CLOUD_PROJECT_ID", ""))
    google_cloud_location: str = field(default_factory=lambda: os.environ.get("LOCATION", "global"))
    google_cloud_index_name: str = "healthcare-context-index"
    google_credentials_path: str = field(default_factory=lambda: os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", ""))
    data_store_id: str = field(default_factory=lambda: os.environ.get("DATA_STORE_ID", ""))
    search_engine_id: str = field(default_factory=lambda: os.environ.get("SEARCH_ENGINE_ID", ""))
    
    # Pinecone settings
    pinecone_api_key: str = field(default_factory=lambda: os.environ.get("PINECONE_API_KEY", ""))
    pinecone_environment: str = field(default_factory=lambda: os.environ.get("PINECONE_ENVIRONMENT", ""))
    pinecone_index_name: str = "healthcare-context"
    
    # Qdrant settings
    qdrant_url: str = field(default_factory=lambda: os.environ.get("QDRANT_URL", "http://localhost:6333"))
    qdrant_api_key: str = field(default_factory=lambda: os.environ.get("QDRANT_API_KEY", ""))
    qdrant_collection_name: str = "healthcare_context"
    
    # Vector settings
    embedding_dimension: int = 1536  # text-embedding-3-large dimension
    similarity_threshold: float = 0.3
    max_search_results: int = 10

@dataclass
class EmbeddingConfig:
    """Embedding configuration"""
    # Model settings
    model_type: EmbeddingModel = EmbeddingModel.AZURE_OPENAI
    model_name: str = "text-embedding-3-large"
    batch_size: int = 100
    
    # Azure OpenAI embedding settings
    azure_embedding_endpoint: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_ENDPOINT", ""))
    azure_embedding_api_key: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_API_KEY", ""))
    azure_embedding_api_version: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"))
    
    # Sentence transformers settings
    sentence_transformer_model: str = "all-MiniLM-L6-v2"
    
    # OpenAI embedding settings
    openai_embedding_model: str = "text-embedding-3-large"

@dataclass
class ContextConfig:
    """Context enhancement configuration"""
    # Knowledge base settings
    schema_path: str = "config/schema/healthcare_schema.yaml"
    export_path: str = "context_data"
    max_documents_per_table: int = 100
    max_values_per_column: int = 50
    
    # Context retrieval settings
    schema_context_top_k: int = 5
    data_context_top_k: int = 3
    similar_values_top_k: int = 10
    suggested_columns_top_k: int = 5
    
    # Confidence thresholds
    min_similarity_threshold: float = 0.3
    min_confidence_threshold: float = 0.2
    high_confidence_threshold: float = 0.7
    
    # Cache settings
    enable_context_cache: bool = True
    context_cache_ttl_seconds: int = 3600  # 1 hour
    max_cache_size: int = 1000

@dataclass
class ValueLookupConfig:
    """Value lookup configuration"""
    # Fuzzy matching settings
    fuzzy_threshold: float = 0.6
    max_fuzzy_results: int = 10
    
    # Pattern matching settings
    enable_regex_patterns: bool = True
    enable_phonetic_matching: bool = True
    
    # Column suggestion settings
    max_column_suggestions: int = 10
    min_relevance_score: float = 0.1
    
    # Cache settings
    enable_value_cache: bool = True
    value_cache_ttl_seconds: int = 1800  # 30 minutes
    max_value_cache_size: int = 500

@dataclass
class PromptTemplates:
    """Prompt templates for different use cases"""
    
    # Basic SQL generation prompt
    basic_sql_prompt: str = """You are a SQL assistant. Generate a single Cosmos DB SQL query that ONLY uses the container {container_name}.
Container: {container_name} (JSON documents with these fields):
{fields}

{cosmos_notes}

User question: {question}
SQL:"""

    # Enhanced SQL generation prompt with context
    enhanced_sql_prompt: str = """You are a SQL assistant. Generate a single Cosmos DB SQL query that ONLY uses the container {container_name}.

{enhanced_question}

Container: {container_name} (JSON documents with these fields):
{fields}

{cosmos_notes}

Rules:
- Output ONLY the SQL query, nothing else.
- Use Cosmos DB SQL syntax: SELECT * FROM c WHERE condition
- Use c as the container alias
- For limiting results, use: SELECT TOP 50 * FROM c WHERE condition
- Never reference containers other than {container_name}.
- For aggregations, use Cosmos DB functions like AVG(), COUNT(), etc.
- TOP must come immediately after SELECT, not at the end.
- For DISTINCT values, use: SELECT DISTINCT c.ACO FROM c
- For COUNT DISTINCT, use: SELECT VALUE COUNT(1) FROM (SELECT DISTINCT c.ACO FROM c)
- For ORDER BY with aggregations, use: ORDER BY SUM(c.AVG) DESC (not alias)
- For GROUP BY with ORDER BY, use: ORDER BY SUM(c.AVG) DESC
- Examples:
  * SELECT TOP 50 c.Practice, c.QTR3 FROM c WHERE c.Year = "2024"
  * SELECT DISTINCT c.ACO FROM c
  * SELECT VALUE COUNT(1) FROM c WHERE c.Year = "2024"
  * SELECT TOP 5 c.Practice, SUM(c.AVG) FROM c WHERE c.ACO = "ADACO" GROUP BY c.Practice ORDER BY SUM(c.AVG) DESC"""

    # Context enhancement prompt
    context_enhancement_prompt: str = """User Question: {original_question}

Database Context:
{schema_context}

Available Data:
{data_context}

Similar Values Found:
{similar_values}

Relevant Columns:
{suggested_columns}

Instructions:
- Use the context above to understand the database structure
- Use the similar values when constructing WHERE clauses
- Use the suggested columns in your SELECT and WHERE clauses
- Generate accurate Cosmos DB SQL query"""

    # Question validation prompt
    validation_prompt: str = """Analyze this question for a healthcare text-to-SQL system:

Question: {question}

Check for:
1. Clarity and specificity
2. Appropriate healthcare terminology
3. Potential data privacy concerns
4. SQL injection patterns
5. Ambiguous table/column references

Provide feedback and suggestions for improvement."""

    # Table suggestion prompt
    table_suggestion_prompt: str = """Based on this question, suggest the most appropriate healthcare table:

Question: {question}

Available tables:
- bsa_metrics: Business Services Agreement metrics
- caretracker: Patient care management data
- gains_losses: Financial performance data
- superdoc_app: Application usage and performance data

Consider keywords and context to suggest the best table."""

@dataclass
class SecurityConfig:
    """Security configuration"""
    # SQL injection patterns to block
    dangerous_sql_patterns: List[str] = field(default_factory=lambda: [
        r'\b(DROP|DELETE|INSERT|UPDATE|CREATE|ALTER|TRUNCATE)\b',
        r'\b(EXEC|EXECUTE|SP_|XP_)\b',
        r'\b(UNION|UNION ALL)\b',
        r'\b(INTO|OUTFILE|DUMPFILE)\b',
        r'--.*$',  # SQL comments
        r'/\*.*?\*/',  # Multi-line comments
        r'\b(WAITFOR|DELAY)\b',
        r'\b(SHUTDOWN|RESTORE|BACKUP)\b'
    ])
    
    # Required SQL patterns
    required_sql_patterns: List[str] = field(default_factory=lambda: [
        r'\bSELECT\b',
        r'\bFROM\s+c\b'  # Must use 'c' as container alias
    ])
    
    # Valid table names
    valid_tables: List[str] = field(default_factory=lambda: [
        'bsa_metrics', 'caretracker', 'gains_losses', 'superdoc_app',
        'BSA', 'CareTracker', 'GainsLosses', 'SuperDocApp'
    ])
    
    # Query length limits
    max_query_length: int = 10000
    max_question_length: int = 1000
    
    # Rate limiting
    enable_rate_limiting: bool = True
    max_queries_per_minute: int = 60
    max_queries_per_hour: int = 1000

@dataclass
class LoggingConfig:
    """Logging configuration"""
    # Log levels
    log_level: str = "WARNING"
    debug_mode: bool = False
    
    # Log files
    log_file: str = "rag_system.log"
    error_log_file: str = "rag_errors.log"
    performance_log_file: str = "rag_performance.log"
    
    # Log rotation
    max_log_size_mb: int = 10
    backup_count: int = 5
    
    # Performance logging
    log_performance_metrics: bool = True
    log_query_details: bool = False
    log_context_retrieval: bool = False

@dataclass
class PerformanceConfig:
    """Performance configuration"""
    # Caching settings
    enable_query_cache: bool = True
    enable_context_cache: bool = True
    enable_value_cache: bool = True
    
    # Cache TTL settings
    query_cache_ttl_seconds: int = 3600  # 1 hour
    context_cache_ttl_seconds: int = 1800  # 30 minutes
    value_cache_ttl_seconds: int = 900  # 15 minutes
    
    # Cache size limits
    max_query_cache_size: int = 1000
    max_context_cache_size: int = 500
    max_value_cache_size: int = 200
    
    # Timeout settings
    query_timeout_seconds: int = 30
    context_retrieval_timeout_seconds: int = 10
    value_lookup_timeout_seconds: int = 5
    
    # Batch processing
    enable_batch_processing: bool = True
    batch_size: int = 10
    max_batch_wait_seconds: int = 5

@dataclass
class RAGConfig:
    """Main RAG configuration container"""
    # Core configurations
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    vector_store: VectorStoreConfig = field(default_factory=VectorStoreConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    context: ContextConfig = field(default_factory=ContextConfig)
    value_lookup: ValueLookupConfig = field(default_factory=ValueLookupConfig)
    
    # Templates and settings
    prompts: PromptTemplates = field(default_factory=PromptTemplates)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)
    
    # System settings
    enable_context_enhancement: bool = True
    enable_debug_mode: bool = False
    environment: str = "production"  # development, staging, production
    
    def __post_init__(self):
        """Post-initialization validation and setup"""
        self._validate_config()
        self._setup_environment()
    
    def _validate_config(self):
        """Validate configuration settings"""
        # Validate required fields
        if not self.database.cosmos_connection_string and not self.database.cosmos_primary_key:
            raise ValueError("Either COSMOS_DB_CONNECTION_STRING or COSMOS_DB_PRIMARY_KEY must be provided")
        
        if not self.llm.azure_endpoint and not self.llm.openai_api_key:
            raise ValueError("Either Azure OpenAI or OpenAI API key must be provided")
        
        # Validate vector store configuration
        if self.vector_store.store_type == VectorStoreType.GOOGLE_CLOUD and not self.vector_store.google_cloud_project_id:
            raise ValueError("Google Cloud project ID is required for Google Cloud vector store")
    
    def _setup_environment(self):
        """Setup environment-specific configurations"""
        if self.environment == "development":
            self.logging.log_level = "DEBUG"
            self.logging.debug_mode = True
            self.performance.enable_query_cache = False
        elif self.environment == "staging":
            self.logging.log_level = "INFO"
            self.performance.enable_query_cache = True
        else:  # production
            self.logging.log_level = "WARNING"
            self.performance.enable_query_cache = True
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration as dictionary"""
        return {
            'connection_string': self.database.cosmos_connection_string,
            'database_name': self.database.cosmos_database_name,
            'account_name': self.database.cosmos_account_name,
            'primary_key': self.database.cosmos_primary_key,
            'endpoint': self.database.cosmos_endpoint,
            'container_mappings': self.database.container_mappings,
            'max_items_per_query': self.database.max_items_per_query,
            'query_timeout_seconds': self.database.query_timeout_seconds,
            'enable_cross_partition_query': self.database.enable_cross_partition_query
        }
    
    def get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration as dictionary"""
        return {
            'azure_endpoint': self.llm.azure_endpoint,
            'azure_api_key': self.llm.azure_api_key,
            'azure_api_version': self.llm.azure_api_version,
            'llm_model': self.llm.llm_model,
            'openai_api_key': self.llm.openai_api_key,
            'openai_model': self.llm.openai_model,
            'temperature': self.llm.temperature,
            'max_tokens': self.llm.max_tokens,
            'top_p': self.llm.top_p,
            'frequency_penalty': self.llm.frequency_penalty,
            'presence_penalty': self.llm.presence_penalty
        }
    
    def get_vector_store_config(self) -> Dict[str, Any]:
        """Get vector store configuration as dictionary"""
        return {
            'store_type': self.vector_store.store_type.value,
            'google_cloud_project_id': self.vector_store.google_cloud_project_id,
            'google_cloud_location': self.vector_store.google_cloud_location,
            'google_cloud_index_name': self.vector_store.google_cloud_index_name,
            'google_credentials_path': self.vector_store.google_credentials_path,
            'pinecone_api_key': self.vector_store.pinecone_api_key,
            'pinecone_environment': self.vector_store.pinecone_environment,
            'pinecone_index_name': self.vector_store.pinecone_index_name,
            'qdrant_url': self.vector_store.qdrant_url,
            'qdrant_api_key': self.vector_store.qdrant_api_key,
            'qdrant_collection_name': self.vector_store.qdrant_collection_name,
            'embedding_dimension': self.vector_store.embedding_dimension,
            'similarity_threshold': self.vector_store.similarity_threshold,
            'max_search_results': self.vector_store.max_search_results
        }
    
    def get_embedding_config(self) -> Dict[str, Any]:
        """Get embedding configuration as dictionary"""
        return {
            'model_type': self.embedding.model_type.value,
            'model_name': self.embedding.model_name,
            'batch_size': self.embedding.batch_size,
            'azure_embedding_endpoint': self.embedding.azure_embedding_endpoint,
            'azure_embedding_api_key': self.embedding.azure_embedding_api_key,
            'azure_embedding_api_version': self.embedding.azure_embedding_api_version,
            'sentence_transformer_model': self.embedding.sentence_transformer_model,
            'openai_embedding_model': self.embedding.openai_embedding_model
        }
    
    def get_context_config(self) -> Dict[str, Any]:
        """Get context configuration as dictionary"""
        return {
            'schema_path': self.context.schema_path,
            'export_path': self.context.export_path,
            'max_documents_per_table': self.context.max_documents_per_table,
            'max_values_per_column': self.context.max_values_per_column,
            'schema_context_top_k': self.context.schema_context_top_k,
            'data_context_top_k': self.context.data_context_top_k,
            'similar_values_top_k': self.context.similar_values_top_k,
            'suggested_columns_top_k': self.context.suggested_columns_top_k,
            'min_similarity_threshold': self.context.min_similarity_threshold,
            'min_confidence_threshold': self.context.min_confidence_threshold,
            'high_confidence_threshold': self.context.high_confidence_threshold,
            'enable_context_cache': self.context.enable_context_cache,
            'context_cache_ttl_seconds': self.context.context_cache_ttl_seconds,
            'max_cache_size': self.context.max_cache_size
        }
    
    def get_value_lookup_config(self) -> Dict[str, Any]:
        """Get value lookup configuration as dictionary"""
        return {
            'fuzzy_threshold': self.value_lookup.fuzzy_threshold,
            'max_fuzzy_results': self.value_lookup.max_fuzzy_results,
            'enable_regex_patterns': self.value_lookup.enable_regex_patterns,
            'enable_phonetic_matching': self.value_lookup.enable_phonetic_matching,
            'max_column_suggestions': self.value_lookup.max_column_suggestions,
            'min_relevance_score': self.value_lookup.min_relevance_score,
            'enable_value_cache': self.value_lookup.enable_value_cache,
            'value_cache_ttl_seconds': self.value_lookup.value_cache_ttl_seconds,
            'max_value_cache_size': self.value_lookup.max_value_cache_size
        }
    
    def get_security_config(self) -> Dict[str, Any]:
        """Get security configuration as dictionary"""
        return {
            'dangerous_sql_patterns': self.security.dangerous_sql_patterns,
            'required_sql_patterns': self.security.required_sql_patterns,
            'valid_tables': self.security.valid_tables,
            'max_query_length': self.security.max_query_length,
            'max_question_length': self.security.max_question_length,
            'enable_rate_limiting': self.security.enable_rate_limiting,
            'max_queries_per_minute': self.security.max_queries_per_minute,
            'max_queries_per_hour': self.security.max_queries_per_hour
        }
    
    def get_performance_config(self) -> Dict[str, Any]:
        """Get performance configuration as dictionary"""
        return {
            'enable_query_cache': self.performance.enable_query_cache,
            'enable_context_cache': self.performance.enable_context_cache,
            'enable_value_cache': self.performance.enable_value_cache,
            'query_cache_ttl_seconds': self.performance.query_cache_ttl_seconds,
            'context_cache_ttl_seconds': self.performance.context_cache_ttl_seconds,
            'value_cache_ttl_seconds': self.performance.value_cache_ttl_seconds,
            'max_query_cache_size': self.performance.max_query_cache_size,
            'max_context_cache_size': self.performance.max_context_cache_size,
            'max_value_cache_size': self.performance.max_value_cache_size,
            'query_timeout_seconds': self.performance.query_timeout_seconds,
            'context_retrieval_timeout_seconds': self.performance.context_retrieval_timeout_seconds,
            'value_lookup_timeout_seconds': self.performance.value_lookup_timeout_seconds,
            'enable_batch_processing': self.performance.enable_batch_processing,
            'batch_size': self.performance.batch_size,
            'max_batch_wait_seconds': self.performance.max_batch_wait_seconds
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration as dictionary"""
        return {
            'log_level': self.logging.log_level,
            'debug_mode': self.logging.debug_mode,
            'log_file': self.logging.log_file,
            'error_log_file': self.logging.error_log_file,
            'performance_log_file': self.logging.performance_log_file,
            'max_log_size_mb': self.logging.max_log_size_mb,
            'backup_count': self.logging.backup_count,
            'log_performance_metrics': self.logging.log_performance_metrics,
            'log_query_details': self.logging.log_query_details,
            'log_context_retrieval': self.logging.log_context_retrieval
        }
    
    def update_from_env(self):
        """Update configuration from environment variables"""
        # Update database config
        if os.environ.get("COSMOS_DB_CONNECTION_STRING"):
            self.database.cosmos_connection_string = os.environ.get("COSMOS_DB_CONNECTION_STRING")
        if os.environ.get("COSMOS_DB_DATABASE_NAME"):
            self.database.cosmos_database_name = os.environ.get("COSMOS_DB_DATABASE_NAME")
        
        # Update LLM config
        if os.environ.get("AZURE_OPENAI_ENDPOINT"):
            self.llm.azure_endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
        if os.environ.get("AZURE_OPENAI_API_KEY"):
            self.llm.azure_api_key = os.environ.get("AZURE_OPENAI_API_KEY")
        if os.environ.get("LLM_MODEL"):
            self.llm.llm_model = os.environ.get("LLM_MODEL")
        
        # Update vector store config
        if os.environ.get("GOOGLE_CLOUD_PROJECT_ID"):
            self.vector_store.google_cloud_project_id = os.environ.get("GOOGLE_CLOUD_PROJECT_ID")
            self.vector_store.store_type = VectorStoreType.GOOGLE_CLOUD
        
        # Update embedding config
        if os.environ.get("AZURE_OPENAI_ENDPOINT"):
            self.embedding.azure_embedding_endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
        if os.environ.get("AZURE_OPENAI_API_KEY"):
            self.embedding.azure_embedding_api_key = os.environ.get("AZURE_OPENAI_API_KEY")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert entire configuration to dictionary"""
        return {
            'database': self.get_database_config(),
            'llm': self.get_llm_config(),
            'vector_store': self.get_vector_store_config(),
            'embedding': self.get_embedding_config(),
            'context': self.get_context_config(),
            'value_lookup': self.get_value_lookup_config(),
            'security': self.get_security_config(),
            'performance': self.get_performance_config(),
            'logging': self.get_logging_config(),
            'prompts': {
                'basic_sql_prompt': self.prompts.basic_sql_prompt,
                'enhanced_sql_prompt': self.prompts.enhanced_sql_prompt,
                'context_enhancement_prompt': self.prompts.context_enhancement_prompt,
                'validation_prompt': self.prompts.validation_prompt,
                'table_suggestion_prompt': self.prompts.table_suggestion_prompt
            },
            'system': {
                'enable_context_enhancement': self.enable_context_enhancement,
                'enable_debug_mode': self.enable_debug_mode,
                'environment': self.environment
            }
        }

# Global configuration instance
rag_config = RAGConfig()

# Convenience functions for easy access
def get_rag_config() -> RAGConfig:
    """Get the global RAG configuration"""
    return rag_config

def update_rag_config(**kwargs) -> None:
    """Update RAG configuration with new values"""
    global rag_config
    for key, value in kwargs.items():
        if hasattr(rag_config, key):
            setattr(rag_config, key, value)
        else:
            raise ValueError(f"Unknown configuration key: {key}")

def load_config_from_file(file_path: str) -> RAGConfig:
    """Load configuration from JSON file"""
    import json
    with open(file_path, 'r') as f:
        config_dict = json.load(f)
    
    # Create new config instance
    config = RAGConfig()
    
    # Update with loaded values
    for section, values in config_dict.items():
        if hasattr(config, section):
            section_obj = getattr(config, section)
            for key, value in values.items():
                if hasattr(section_obj, key):
                    setattr(section_obj, key, value)
    
    return config

def save_config_to_file(config: RAGConfig, file_path: str) -> None:
    """Save configuration to JSON file"""
    import json
    with open(file_path, 'w') as f:
        json.dump(config.to_dict(), f, indent=2)

# Environment-specific configurations
def get_development_config() -> RAGConfig:
    """Get development configuration"""
    config = RAGConfig()
    config.environment = "development"
    config.enable_debug_mode = True
    config.logging.log_level = "DEBUG"
    config.performance.enable_query_cache = False
    config.vector_store.store_type = VectorStoreType.IN_MEMORY
    return config

def get_staging_config() -> RAGConfig:
    """Get staging configuration"""
    config = RAGConfig()
    config.environment = "staging"
    config.logging.log_level = "INFO"
    config.performance.enable_query_cache = True
    return config

def get_production_config() -> RAGConfig:
    """Get production configuration"""
    config = RAGConfig()
    config.environment = "production"
    config.logging.log_level = "WARNING"
    config.performance.enable_query_cache = True
    config.security.enable_rate_limiting = True
    return config

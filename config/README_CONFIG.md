# 🔧 RAG Configuration System

## 📋 Overview

The RAG Configuration System provides a centralized way to manage all settings, prompts, credentials, and hardcoded values for the healthcare text-to-SQL system. This ensures consistency across all components and makes it easy to maintain and update configurations.

## 🏗️ Architecture

### **Configuration Files**

1. **`config_rag.py`** - Main configuration definitions and classes
2. **`config_manager.py`** - Configuration management utilities
3. **`rag_config_example.json`** - Example configuration file
4. **`.env.template`** - Environment variables template

### **Configuration Structure**

```
RAGConfig
├── DatabaseConfig          # Cosmos DB settings
├── LLMConfig              # Azure OpenAI settings
├── VectorStoreConfig      # Vector store settings
├── EmbeddingConfig        # Embedding model settings
├── ContextConfig          # Context enhancement settings
├── ValueLookupConfig      # Value lookup settings
├── SecurityConfig         # Security and validation
├── PerformanceConfig      # Caching and performance
├── LoggingConfig          # Logging settings
└── PromptTemplates        # All prompt templates
```

## 🚀 Quick Start

### **1. Basic Usage**

```python
from config_rag import get_rag_config

# Get global configuration
config = get_rag_config()

# Access specific settings
print(f"LLM Model: {config.llm.llm_model}")
print(f"Vector Store: {config.vector_store.store_type.value}")
print(f"Context Enhancement: {config.enable_context_enhancement}")
```

### **2. Using Configuration Manager**

```python
from config_manager import create_config_manager

# Create configuration manager
config_manager = create_config_manager("my_config.json")

# Load configuration from file
config_manager.import_config("rag_config_example.json")

# Update configuration
config_manager.update_config(enable_context_enhancement=True)

# Save configuration
config_manager.save_config()

# Validate configuration
validation = config_manager.validate_config()
print(f"Valid: {validation['valid']}")
```

### **3. Environment Variables**

```bash
# Create environment template
python config_manager.py --action create-env-template

# Copy and edit the template
cp .env.template .env

# Update with your values
# Edit .env file with your actual credentials
```

## 📝 Configuration Sections

### **Database Configuration**

```python
config.database.cosmos_connection_string = "your-connection-string"
config.database.cosmos_database_name = "AM-Feeds"
config.database.max_items_per_query = 50
config.database.query_timeout_seconds = 30
```

**Key Settings:**
- `cosmos_connection_string`: Cosmos DB connection string
- `cosmos_database_name`: Database name
- `container_mappings`: Table to container mappings
- `max_items_per_query`: Maximum items per query
- `query_timeout_seconds`: Query timeout

### **LLM Configuration**

```python
config.llm.azure_endpoint = "https://your-resource.openai.azure.com/"
config.llm.azure_api_key = "your-api-key"
config.llm.llm_model = "gpt-4o-mini"
config.llm.temperature = 0.0
config.llm.max_tokens = 500
```

**Key Settings:**
- `azure_endpoint`: Azure OpenAI endpoint
- `azure_api_key`: API key
- `llm_model`: Model name
- `temperature`: Generation temperature
- `max_tokens`: Maximum tokens to generate

### **Vector Store Configuration**

```python
config.vector_store.store_type = VectorStoreType.GOOGLE_CLOUD
config.vector_store.google_cloud_project_id = "your-project-id"
config.vector_store.similarity_threshold = 0.3
config.vector_store.max_search_results = 10
```

**Supported Types:**
- `google_cloud`: Google Cloud Vector Store
- `in_memory`: In-memory store (development)
- `pinecone`: Pinecone vector database
- `qdrant`: Qdrant vector database

### **Context Configuration**

```python
config.context.schema_path = "schema/healthcare_schema.yaml"
config.context.schema_context_top_k = 5
config.context.min_similarity_threshold = 0.3
config.context.enable_context_cache = True
```

**Key Settings:**
- `schema_path`: Path to schema file
- `schema_context_top_k`: Number of schema documents to retrieve
- `min_similarity_threshold`: Minimum similarity for context retrieval
- `enable_context_cache`: Enable context caching

### **Security Configuration**

```python
config.security.dangerous_sql_patterns = [
    r'\b(DROP|DELETE|INSERT|UPDATE)\b',
    r'--.*$',  # SQL comments
    # ... more patterns
]
config.security.max_query_length = 10000
config.security.enable_rate_limiting = True
```

**Key Settings:**
- `dangerous_sql_patterns`: Patterns to block
- `required_sql_patterns`: Required patterns
- `max_query_length`: Maximum query length
- `enable_rate_limiting`: Enable rate limiting

### **Performance Configuration**

```python
config.performance.enable_query_cache = True
config.performance.query_cache_ttl_seconds = 3600
config.performance.max_query_cache_size = 1000
config.performance.query_timeout_seconds = 30
```

**Key Settings:**
- `enable_query_cache`: Enable query result caching
- `query_cache_ttl_seconds`: Cache TTL
- `max_query_cache_size`: Maximum cache size
- `query_timeout_seconds`: Query timeout

## 🎯 Prompt Templates

### **Basic SQL Prompt**

```python
config.prompts.basic_sql_prompt = """You are a SQL assistant. Generate a single Cosmos DB SQL query that ONLY uses the container {container_name}.
Container: {container_name} (JSON documents with these fields):
{fields}

{cosmos_notes}

User question: {question}
SQL:"""
```

### **Enhanced SQL Prompt**

```python
config.prompts.enhanced_sql_prompt = """You are a SQL assistant. Generate a single Cosmos DB SQL query that ONLY uses the container {container_name}.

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
```

### **Context Enhancement Prompt**

```python
config.prompts.context_enhancement_prompt = """User Question: {original_question}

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
```

## 🛠️ Configuration Management

### **Command Line Interface**

```bash
# Show configuration summary
python config_manager.py --action show

# Validate configuration
python config_manager.py --action validate

# Save configuration
python config_manager.py --action save --file my_config.json

# Load configuration
python config_manager.py --action load --file my_config.json

# Reset to defaults
python config_manager.py --action reset

# Create environment template
python config_manager.py --action create-env-template
```

### **Programmatic Management**

```python
from config_manager import create_config_manager

# Create manager
config_manager = create_config_manager("rag_config.json")

# Load from file
config_manager.import_config("rag_config_example.json")

# Update from environment
config_manager.update_from_env()

# Validate configuration
validation = config_manager.validate_config()
if not validation['valid']:
    print("Configuration errors:", validation['errors'])

# Save configuration
config_manager.save_config()

# Get configuration summary
summary = config_manager.get_config_summary()
print(f"Database configured: {summary['database_configured']}")
print(f"LLM configured: {summary['llm_configured']}")
print(f"Vector store type: {summary['vector_store_type']}")
```

## 🔄 Environment-Specific Configurations

### **Development Configuration**

```python
from config_rag import get_development_config

config = get_development_config()
# - Debug mode enabled
# - In-memory vector store
# - Query cache disabled
# - Verbose logging
```

### **Staging Configuration**

```python
from config_rag import get_staging_config

config = get_staging_config()
# - Info level logging
# - Query cache enabled
# - Moderate performance settings
```

### **Production Configuration**

```python
from config_rag import get_production_config

config = get_production_config()
# - Warning level logging
# - Query cache enabled
# - Rate limiting enabled
# - Optimized performance settings
```

## 📊 Configuration Validation

### **Automatic Validation**

The configuration system automatically validates settings on initialization:

```python
# This will raise an error if required settings are missing
config = RAGConfig()
```

### **Manual Validation**

```python
from config_manager import create_config_manager

config_manager = create_config_manager()
validation = config_manager.validate_config()

if validation['valid']:
    print("✅ Configuration is valid")
else:
    print("❌ Configuration has errors:")
    for error in validation['errors']:
        print(f"  - {error}")

if validation['warnings']:
    print("⚠️  Configuration warnings:")
    for warning in validation['warnings']:
        print(f"  - {warning}")
```

## 🔐 Security Considerations

### **Credential Management**

1. **Environment Variables**: Store sensitive credentials in environment variables
2. **Configuration Files**: Never commit configuration files with real credentials
3. **Template Files**: Use template files for examples
4. **Validation**: Always validate configuration before use

### **Best Practices**

```python
# ✅ Good: Use environment variables
config.llm.azure_api_key = os.environ.get("AZURE_OPENAI_API_KEY")

# ❌ Bad: Hardcode credentials
config.llm.azure_api_key = "your-actual-key-here"

# ✅ Good: Use template files
config_manager.create_env_template(".env.template")

# ❌ Bad: Commit real credentials
# Don't commit .env files with real values
```

## 🚀 Integration Examples

### **Enhanced SQL Agent**

```python
from agents.enhanced_production_sql_agent import EnhancedProductionSQLAgent
from config_rag import get_rag_config

# Use global configuration
agent = EnhancedProductionSQLAgent()

# Or use custom configuration
from config_rag import RAGConfig
custom_config = RAGConfig()
custom_config.llm.llm_model = "gpt-4o"
custom_config.enable_context_enhancement = True
agent = EnhancedProductionSQLAgent(config=custom_config)
```

### **Setup Script**

```python
from setup_context_enhancement import setup_context_enhancement
from config_rag import get_rag_config

# Use global configuration
setup_context_enhancement()

# Or use custom configuration
custom_config = get_rag_config()
custom_config.vector_store.store_type = "google_cloud"
custom_config.vector_store.google_cloud_project_id = "my-project"
setup_context_enhancement(config=custom_config)
```

## 📈 Performance Tuning

### **Caching Settings**

```python
# Enable all caches for better performance
config.performance.enable_query_cache = True
config.performance.enable_context_cache = True
config.performance.enable_value_cache = True

# Set appropriate TTL values
config.performance.query_cache_ttl_seconds = 3600  # 1 hour
config.performance.context_cache_ttl_seconds = 1800  # 30 minutes
config.performance.value_cache_ttl_seconds = 900  # 15 minutes

# Set cache size limits
config.performance.max_query_cache_size = 1000
config.performance.max_context_cache_size = 500
config.performance.max_value_cache_size = 200
```

### **Timeout Settings**

```python
# Set appropriate timeouts
config.performance.query_timeout_seconds = 30
config.performance.context_retrieval_timeout_seconds = 10
config.performance.value_lookup_timeout_seconds = 5
```

### **Batch Processing**

```python
# Enable batch processing for better throughput
config.performance.enable_batch_processing = True
config.performance.batch_size = 10
config.performance.max_batch_wait_seconds = 5
```

## 🐛 Troubleshooting

### **Common Issues**

#### 1. Configuration Not Loading
```python
# Check if config file exists
import os
if not os.path.exists("rag_config.json"):
    print("Configuration file not found")

# Check file permissions
if not os.access("rag_config.json", os.R_OK):
    print("Cannot read configuration file")
```

#### 2. Validation Errors
```python
# Check validation results
validation = config_manager.validate_config()
if not validation['valid']:
    for error in validation['errors']:
        print(f"Error: {error}")
```

#### 3. Environment Variables Not Set
```python
# Check environment variables
import os
required_vars = [
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_KEY",
    "COSMOS_DB_CONNECTION_STRING"
]

for var in required_vars:
    if not os.environ.get(var):
        print(f"Warning: {var} not set")
```

### **Debug Mode**

```python
# Enable debug mode for detailed logging
config.enable_debug_mode = True
config.logging.log_level = "DEBUG"
config.logging.log_query_details = True
config.logging.log_context_retrieval = True
```

## 📚 API Reference

### **RAGConfig Class**

```python
class RAGConfig:
    def __init__(self)
    def get_database_config(self) -> Dict[str, Any]
    def get_llm_config(self) -> Dict[str, Any]
    def get_vector_store_config(self) -> Dict[str, Any]
    def get_embedding_config(self) -> Dict[str, Any]
    def get_context_config(self) -> Dict[str, Any]
    def get_value_lookup_config(self) -> Dict[str, Any]
    def get_security_config(self) -> Dict[str, Any]
    def get_performance_config(self) -> Dict[str, Any]
    def get_logging_config(self) -> Dict[str, Any]
    def update_from_env(self) -> None
    def to_dict(self) -> Dict[str, Any]
```

### **ConfigManager Class**

```python
class ConfigManager:
    def __init__(self, config_file: str = "rag_config.json")
    def save_config(self, file_path: Optional[str] = None) -> None
    def update_from_env(self) -> None
    def get_config(self) -> RAGConfig
    def update_config(self, **kwargs) -> None
    def reset_to_defaults(self) -> None
    def validate_config(self) -> Dict[str, Any]
    def create_env_template(self, file_path: str = ".env.template") -> None
    def export_config(self, file_path: str) -> None
    def import_config(self, file_path: str) -> None
    def get_config_summary(self) -> Dict[str, Any]
```

## 🤝 Contributing

### **Adding New Configuration Options**

1. Add new fields to the appropriate config class
2. Update the `to_dict()` method
3. Update validation logic
4. Add to example configuration file
5. Update documentation

### **Adding New Prompt Templates**

1. Add to `PromptTemplates` class
2. Update example configuration
3. Update documentation
4. Test with actual usage

## 📄 License

This configuration system is part of the Healthcare Text-to-SQL project and follows the same licensing terms.

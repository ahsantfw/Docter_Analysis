"""
Enhanced Production SQL Agent with Context Enhancement
Integrates RAG system and data lookup for improved SQL generation accuracy
"""

import os
import time
import yaml
import logging
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Import our core modules
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.database import create_database_manager, DatabaseManager
from core.query_validator import validate_and_sanitize_query, QueryValidator
from core.cache import cache_manager
from core.error_handler import error_handler, ErrorContext, ValidationError, DatabaseError, LLMError

# Import new context enhancement modules
from rag.context_builder import ContextKnowledgeBase, build_context_knowledge_base
from rag.vector_store import create_vector_store, GoogleCloudVectorStore
from core.context_retriever import create_context_retriever, ContextRetriever
from core.value_lookup import create_value_lookup_engine, ValueLookupEngine
from core.context_enhancer import create_context_enhancer, ContextEnhancer
from config.config_rag import get_rag_config, RAGConfig

# Configure logging - only show errors and warnings
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

@dataclass
class EnhancedQueryResult:
    """Enhanced query result with context information"""
    success: bool
    data: List[Dict[str, Any]]
    sql: str
    execution_time: float
    generation_time: float
    total_time: float
    rows_returned: int
    error: Optional[str] = None
    cache_hit: bool = False
    
    # Context enhancement fields
    original_question: str = ""
    enhanced_question: str = ""
    context_confidence: float = 0.0
    suggested_table: Optional[str] = None
    similar_values_found: List[str] = None
    suggested_columns: List[Dict[str, Any]] = None

class EnhancedProductionSQLAgent:
    """Enhanced production SQL agent with context enhancement"""
    
    def __init__(
        self, 
        config: RAGConfig = None,
        schema_path: str = None,
        enable_context_enhancement: bool = None,
        google_cloud_project_id: str = None
    ):
        # Use provided config or get global config
        self.config = config or get_rag_config()
        
        # Override with provided parameters if given
        self.schema_path = schema_path or self.config.context.schema_path
        self.enable_context_enhancement = enable_context_enhancement if enable_context_enhancement is not None else self.config.enable_context_enhancement
        self.google_cloud_project_id = google_cloud_project_id or self.config.vector_store.google_cloud_project_id
        
        # Initialize core components
        self.schema = self._load_schema()
        self.db_manager = None
        self.llm_client = None
        self.validator = QueryValidator()
        
        # Initialize context enhancement components
        self.context_kb = None
        self.vector_store = None
        self.context_retriever = None
        self.value_lookup = None
        self.context_enhancer = None
        
        # Initialize components
        self._initialize_database()
        self._initialize_llm()
        
        if self.enable_context_enhancement:
            self._initialize_context_enhancement()
    
    def _load_schema(self) -> Dict[str, Any]:
        """Load healthcare schema from YAML file"""
        try:
            with open(self.schema_path, 'r') as file:
                schema = yaml.safe_load(file)
            logger.info(f"Loaded schema with {len(schema.get('tables', {}))} tables")
            return schema
        except Exception as e:
            logger.error(f"Failed to load schema: {e}")
            return {}
    
    def _initialize_database(self) -> None:
        """Initialize database connection"""
        try:
            self.db_manager = create_database_manager()
            if not self.db_manager.initialize():
                raise DatabaseError("Failed to initialize database connection")
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise
    
    def _initialize_llm(self) -> None:
        """Initialize LLM client"""
        try:
            from openai import AzureOpenAI
            
            # Use config values
            endpoint = self.config.llm.azure_endpoint
            api_key = self.config.llm.azure_api_key
            api_version = self.config.llm.azure_api_version
            
            if not endpoint or not api_key:
                raise LLMError("Azure OpenAI credentials not configured")
            
            self.llm_client = AzureOpenAI(
                azure_endpoint=endpoint,
                api_key=api_key,
                api_version=api_version
            )
            logger.info("LLM client initialized successfully")
        except Exception as e:
            logger.error(f"LLM initialization failed: {e}")
            raise
    
    def _initialize_context_enhancement(self) -> None:
        """Initialize context enhancement components"""
        try:
            # Build context knowledge base
            self.context_kb = build_context_knowledge_base(self.schema_path, self.db_manager)
            logger.info("Context knowledge base built")
            
            # Create vector store using config
            vector_store_config = self.config.get_vector_store_config()
            self.vector_store = create_vector_store(**vector_store_config)
            
            # Convert context documents to vector documents
            vector_docs = []
            for doc in self.context_kb.get_all_documents():
                vector_doc = {
                    'id': f"{doc.doc_type}_{doc.table_name or 'global'}_{doc.column_name or 'overview'}",
                    'content': doc.content,
                    'metadata': doc.metadata
                }
                vector_docs.append(vector_doc)
            
            # Add documents to vector store
            if vector_docs:
                self.vector_store.add_documents(vector_docs)
                logger.info(f"Added {len(vector_docs)} documents to vector store")
            
            # Initialize context components
            self.context_retriever = create_context_retriever(self.vector_store)
            self.value_lookup = create_value_lookup_engine(self.db_manager)
            self.context_enhancer = create_context_enhancer(
                self.context_retriever, 
                self.value_lookup, 
                self.context_kb
            )
            
            logger.info("Context enhancement initialized successfully")
            
        except Exception as e:
            logger.error(f"Context enhancement initialization failed: {e}")
            # Continue without context enhancement
            self.enable_context_enhancement = False
    
    def _generate_sql(self, question: str, table_name: str) -> Tuple[str, float]:
        """Generate SQL query using LLM with optional context enhancement"""
        start_time = time.time()
        
        try:
            # Get table schema
            table_schema = self.schema.get('tables', {}).get(table_name, {})
            if not table_schema:
                raise ValidationError(f"Unknown table: {table_name}")
            
            # Build enhanced prompt
            if self.enable_context_enhancement and self.context_enhancer:
                # Use context enhancement
                enhanced_question = self.context_enhancer.enhance_question(question)
                prompt = self._build_enhanced_prompt(enhanced_question, table_schema)
            else:
                # Use basic prompt
                prompt = self._build_basic_prompt(question, table_schema)
            
            print(f"🔍 DEBUG: Sending prompt to LLM...")
            print(f"📝 Prompt: {prompt[:500]}...")
            print()
            
            # Generate SQL using config settings
            response = self.llm_client.chat.completions.create(
                model=self.config.llm.llm_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.config.llm.temperature,
                max_tokens=self.config.llm.max_tokens,
                top_p=self.config.llm.top_p,
                frequency_penalty=self.config.llm.frequency_penalty,
                presence_penalty=self.config.llm.presence_penalty
            )
            
            raw_response = response.choices[0].message.content.strip()
            
            print(f"🤖 DEBUG: Raw LLM Response:")
            print(f"   {raw_response}")
            print()
            
            # Clean SQL
            sql = self._clean_sql(raw_response)
            
            print(f"🧹 DEBUG: Cleaned SQL:")
            print(f"   {sql}")
            print()
            
            generation_time = time.time() - start_time
            logger.info(f"Generated SQL in {generation_time:.3f}s: {sql[:100]}...")
            
            return sql, generation_time
            
        except Exception as e:
            generation_time = time.time() - start_time
            logger.error(f"SQL generation failed: {e}")
            raise LLMError(f"Failed to generate SQL: {e}")
    
    def _build_enhanced_prompt(self, enhanced_question, table_schema: Dict[str, Any]) -> str:
        """Build enhanced prompt with context using config template"""
        container_name = table_schema.get('container', 'c')
        fields = table_schema.get('fields', {})
        cosmos_notes = table_schema.get('cosmos_sql_notes', '')
        
        # Build fields string
        fields_str = ""
        for field, description in fields.items():
            fields_str += f"- {field}: {description}\n"
        
        # Use config template
        prompt = self.config.prompts.enhanced_sql_prompt.format(
            container_name=container_name,
            enhanced_question=enhanced_question,
            fields=fields_str,
            cosmos_notes=cosmos_notes
        )
        
        return prompt
    
    def _build_basic_prompt(self, question: str, table_schema: Dict[str, Any]) -> str:
        """Build basic prompt without context enhancement using config template"""
        container_name = table_schema.get('container', 'c')
        fields = table_schema.get('fields', {})
        cosmos_notes = table_schema.get('cosmos_sql_notes', '')
        
        # Build fields string
        fields_str = ""
        for field, description in fields.items():
            fields_str += f"- {field}: {description}\n"
        
        # Use config template
        prompt = self.config.prompts.basic_sql_prompt.format(
            container_name=container_name,
            fields=fields_str,
            cosmos_notes=cosmos_notes,
            question=question
        )
        
        return prompt
    
    def _clean_sql(self, sql: str) -> str:
        """Clean SQL from markdown and extra whitespace"""
        # Remove markdown code blocks
        if sql.startswith("```sql"):
            sql = sql[6:]
        if sql.startswith("```"):
            sql = sql[3:]
        if sql.endswith("```"):
            sql = sql[:-3]
        
        # Clean whitespace
        import re
        sql = re.sub(r'\s+', ' ', sql.strip())
        
        return sql
    
    def _determine_table(self, question: str) -> str:
        """Determine which table to query based on question content"""
        if self.enable_context_enhancement and self.context_enhancer:
            # Use context enhancer for better table selection
            enhanced = self.context_enhancer.enhance_question(question)
            if enhanced.suggested_table:
                return enhanced.suggested_table
        
        # Fallback to basic keyword matching
        question_lower = question.lower()
        
        if any(keyword in question_lower for keyword in ['bsa', 'metric', 'quarter', 'qtr', 'aco', 'practice']):
            return 'bsa_metrics'
        elif any(keyword in question_lower for keyword in ['patient', 'care', 'visit', 'appointment', 'medical']):
            return 'caretracker'
        elif any(keyword in question_lower for keyword in ['revenue', 'cost', 'profit', 'financial', 'gain', 'loss']):
            return 'gains_losses'
        elif any(keyword in question_lower for keyword in ['app', 'user', 'feature', 'usage', 'session']):
            return 'superdoc_app'
        else:
            return 'bsa_metrics'
    
    def execute_query(self, question: str, user_role: str = "executive") -> EnhancedQueryResult:
        """Execute a natural language query with context enhancement"""
        start_time = time.time()
        context = ErrorContext(query=question)
        
        try:
            # Determine table
            table_name = self._determine_table(question)
            context.table_name = table_name
            
            # Get context enhancement info
            context_info = {}
            if self.enable_context_enhancement and self.context_enhancer:
                enhanced = self.context_enhancer.enhance_question(question)
                context_info = {
                    'original_question': enhanced.original_question,
                    'enhanced_question': enhanced.enhanced_question,
                    'context_confidence': enhanced.confidence_score,
                    'suggested_table': enhanced.suggested_table,
                    'similar_values_found': enhanced.similar_values,
                    'suggested_columns': [
                        {
                            'table': col.table_name,
                            'column': col.column_name,
                            'description': col.description,
                            'relevance': col.relevance_score
                        }
                        for col in enhanced.suggested_columns
                    ]
                }
            
            # Check cache first
            cached_result = cache_manager.get_query_result(question, table_name)
            if cached_result:
                data, execution_time = cached_result
                total_time = time.time() - start_time
                return EnhancedQueryResult(
                    success=True,
                    data=data,
                    sql="[CACHED]",
                    execution_time=execution_time,
                    generation_time=0.0,
                    total_time=total_time,
                    rows_returned=len(data),
                    cache_hit=True,
                    **context_info
                )
            
            # Generate SQL
            sql, generation_time = self._generate_sql(question, table_name)
            
            # Validate SQL
            clean_sql, is_valid, errors = validate_and_sanitize_query(sql)
            if not is_valid:
                raise ValidationError(f"Query validation failed: {', '.join(errors)}")
            
            # Execute query
            data, execution_time = self.db_manager.execute_query(table_name, clean_sql)
            
            # Cache result
            cache_manager.set_query_result(question, table_name, (data, execution_time))
            
            total_time = time.time() - start_time
            
            # Log performance
            error_handler.log_performance("query_execution", total_time, context)
            
            return EnhancedQueryResult(
                success=True,
                data=data,
                sql=clean_sql,
                execution_time=execution_time,
                generation_time=generation_time,
                total_time=total_time,
                rows_returned=len(data),
                cache_hit=False,
                **context_info
            )
            
        except Exception as e:
            total_time = time.time() - start_time
            error_response = error_handler.handle_exception(e, context)
            
            return EnhancedQueryResult(
                success=False,
                data=[],
                sql="",
                execution_time=0.0,
                generation_time=0.0,
                total_time=total_time,
                rows_returned=0,
                error=error_response.get('error', {}).get('message', str(e)),
                **context_info
            )
    
    def get_context_summary(self, question: str) -> Dict[str, Any]:
        """Get context summary for a question"""
        if self.enable_context_enhancement and self.context_enhancer:
            return self.context_enhancer.get_context_summary(question)
        else:
            return {
                'original_question': question,
                'suggested_table': None,
                'confidence_score': 0.0,
                'schema_context_available': False,
                'data_context_available': False,
                'similar_values_count': 0,
                'suggested_columns_count': 0,
                'top_similar_values': [],
                'top_suggested_columns': []
            }
    
    def validate_question(self, question: str) -> Dict[str, Any]:
        """Validate user question and provide feedback"""
        if self.enable_context_enhancement and self.context_enhancer:
            return self.context_enhancer.validate_question(question)
        else:
            return {
                'is_valid': True,
                'issues': [],
                'suggestions': [],
                'confidence': 0.0
            }
    
    def display_schema(self) -> None:
        """Display the healthcare schema once"""
        print("📋 Healthcare Data Schema")
        print("=" * 50)
        tables = self.schema.get('tables', {})
        for table_name, table_info in tables.items():
            print(f"\n🔹 {table_name.upper()}")
            print(f"   Description: {table_info.get('description', 'N/A')}")
            print(f"   Container: {table_info.get('container', 'N/A')}")
            print(f"   Fields: {len(table_info.get('fields', {}))} fields")
        print("=" * 50)
        print()
    
    def get_schema_info(self, table_name: str) -> Dict[str, Any]:
        """Get schema information for a table"""
        return self.schema.get('tables', {}).get(table_name, {})
    
    def get_available_tables(self) -> List[str]:
        """Get list of available tables"""
        return list(self.schema.get('tables', {}).keys())
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return cache_manager.get_stats()
    
    def get_error_stats(self) -> Dict[str, Any]:
        """Get error statistics"""
        return error_handler.get_error_stats()
    
    def clear_cache(self) -> None:
        """Clear all caches"""
        cache_manager.clear_all()
        if self.value_lookup:
            self.value_lookup.clear_cache()
        logger.info("All caches cleared")
    
    def test_connection(self) -> bool:
        """Test database connection"""
        if self.db_manager:
            return self.db_manager.test_connection()
        return False

def main():
    """Main function for testing"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced Production SQL Agent")
    parser.add_argument("--question", "-q", required=True, help="Natural language question")
    parser.add_argument("--role", "-r", default="executive", help="User role")
    parser.add_argument("--table", "-t", help="Specific table to query")
    parser.add_argument("--no-context", action="store_true", help="Disable context enhancement")
    parser.add_argument("--context-summary", action="store_true", help="Show context summary")
    args = parser.parse_args()
    
    try:
        agent = EnhancedProductionSQLAgent(
            enable_context_enhancement=not args.no_context,
            google_cloud_project_id=os.environ.get("GOOGLE_CLOUD_PROJECT_ID")
        )
        
        # Show schema once
        agent.display_schema()
        
        if args.table:
            # Override table selection
            agent._determine_table = lambda x: args.table
        
        # Show context summary if requested
        if args.context_summary and agent.enable_context_enhancement:
            context_summary = agent.get_context_summary(args.question)
            print("🔍 Context Summary:")
            print(f"   Suggested Table: {context_summary.get('suggested_table', 'None')}")
            print(f"   Confidence Score: {context_summary.get('confidence_score', 0.0):.2f}")
            print(f"   Similar Values: {context_summary.get('similar_values_count', 0)}")
            print(f"   Suggested Columns: {context_summary.get('suggested_columns_count', 0)}")
            print()
        
        result = agent.execute_query(args.question, args.role)
        
        # Clean output format
        print("🔍 User Question:")
        print(f"   {args.question}")
        print()
        
        if result.enhanced_question and result.enhanced_question != args.question:
            print("🧠 Enhanced Question:")
            print(f"   {result.enhanced_question[:200]}...")
            print()
        
        print("🤖 SQL Query Generated by LLM:")
        if result.sql:
            print(f"   {result.sql}")
        else:
            print("   [No SQL generated]")
        print()
        
        if result.success:
            print("✅ Execution Response:")
            print(f"   Rows returned: {result.rows_returned}")
            print(f"   Execution time: {result.execution_time:.3f}s")
            print(f"   Total time: {result.total_time:.3f}s")
            if result.cache_hit:
                print("   💾 Cache hit!")
            if result.context_confidence > 0:
                print(f"   🧠 Context confidence: {result.context_confidence:.2f}")
            print()
            
            if result.data:
                print("📊 Results:")
                if len(result.data) > 0:
                    # Show first 5 rows in a simple format
                    for i, item in enumerate(result.data[:5]):
                        # Filter out Cosmos DB internal fields
                        filtered_item = {k: v for k, v in item.items() if not k.startswith('_')}
                        print(f"   Row {i+1}: {filtered_item}")
                    
                    if len(result.data) > 5:
                        print(f"   ... and {len(result.data) - 5} more rows")
        else:
            print("❌ Execution Error:")
            print(f"   {result.error}")
    
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")

if __name__ == "__main__":
    main()

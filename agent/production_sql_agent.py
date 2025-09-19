"""
Production SQL Agent for Healthcare Text-to-SQL System
Integrates all components: database, validation, caching, error handling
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

# Configure logging - only show errors and warnings
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

@dataclass
class QueryResult:
    """Structured query result"""
    success: bool
    data: List[Dict[str, Any]]
    sql: str
    execution_time: float
    generation_time: float
    total_time: float
    rows_returned: int
    error: Optional[str] = None
    cache_hit: bool = False

class ProductionSQLAgent:
    """Production-ready SQL agent with all healthcare tables"""
    
    def __init__(self, schema_path: str = "config/schema/healthcare_schema.yaml"):
        self.schema_path = schema_path
        self.schema = self._load_schema()
        self.db_manager = None
        self.llm_client = None
        self.validator = QueryValidator()
        
        # Initialize components
        self._initialize_database()
        self._initialize_llm()
    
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
            
            endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
            api_key = os.environ.get("AZURE_OPENAI_API_KEY")
            api_version = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
            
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
    
    def _generate_sql(self, question: str, table_name: str) -> Tuple[str, float]:
        """Generate SQL query using LLM"""
        start_time = time.time()
        
        try:
            # Get table schema
            table_schema = self.schema.get('tables', {}).get(table_name, {})
            if not table_schema:
                raise ValidationError(f"Unknown table: {table_name}")
            
            # Build schema hint
            schema_hint = self._build_schema_hint(table_schema)
            
            # Create prompt
            prompt = f"""{schema_hint}

User question: {question}
SQL:"""
            
            print(f"🔍 DEBUG: Sending prompt to LLM...")
            print(f"📝 Prompt: {prompt[:300]}...")
            print()
            
            # Generate SQL
            response = self.llm_client.chat.completions.create(
                model=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=500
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
    
    def _build_schema_hint(self, table_schema: Dict[str, Any]) -> str:
        """Build schema hint for LLM"""
        container_name = table_schema.get('container', 'c')
        fields = table_schema.get('fields', {})
        cosmos_notes = table_schema.get('cosmos_sql_notes', '')
        
        schema_hint = f"""You are a SQL assistant. Generate a single Cosmos DB SQL query that ONLY uses the container {container_name}.
Container: {container_name} (JSON documents with these fields):
"""
        
        for field, description in fields.items():
            schema_hint += f"- {field}: {description}\n"
        
        schema_hint += f"""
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
  * SELECT TOP 5 c.Practice, SUM(c.AVG) FROM c WHERE c.ACO = "ADACO" GROUP BY c.Practice ORDER BY SUM(c.AVG) DESC
"""
        
        return schema_hint
    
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
        question_lower = question.lower()
        
        # Simple keyword-based table selection
        if any(keyword in question_lower for keyword in ['bsa', 'metric', 'quarter', 'qtr', 'aco', 'practice']):
            return 'bsa_metrics'
        elif any(keyword in question_lower for keyword in ['patient', 'care', 'visit', 'appointment', 'medical']):
            return 'caretracker'
        elif any(keyword in question_lower for keyword in ['revenue', 'cost', 'profit', 'financial', 'gain', 'loss']):
            return 'gains_losses'
        elif any(keyword in question_lower for keyword in ['app', 'user', 'feature', 'usage', 'session']):
            return 'superdoc_app'
        else:
            # Default to BSA for general questions
            return 'bsa_metrics'
    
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

    def execute_query(self, question: str, user_role: str = "executive") -> QueryResult:
        """Execute a natural language query"""
        start_time = time.time()
        context = ErrorContext(query=question)
        
        try:
            # Determine table
            table_name = self._determine_table(question)
            context.table_name = table_name
            
            # Check cache first
            cached_result = cache_manager.get_query_result(question, table_name)
            if cached_result:
                data, execution_time = cached_result
                total_time = time.time() - start_time
                return QueryResult(
                    success=True,
                    data=data,
                    sql="[CACHED]",
                    execution_time=execution_time,
                    generation_time=0.0,
                    total_time=total_time,
                    rows_returned=len(data),
                    cache_hit=True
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
            
            return QueryResult(
                success=True,
                data=data,
                sql=clean_sql,
                execution_time=execution_time,
                generation_time=generation_time,
                total_time=total_time,
                rows_returned=len(data),
                cache_hit=False
            )
            
        except Exception as e:
            total_time = time.time() - start_time
            error_response = error_handler.handle_exception(e, context)
            
            return QueryResult(
                success=False,
                data=[],
                sql="",
                execution_time=0.0,
                generation_time=0.0,
                total_time=total_time,
                rows_returned=0,
                error=error_response.get('error', {}).get('message', str(e))
            )
    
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
        logger.info("All caches cleared")
    
    def test_connection(self) -> bool:
        """Test database connection"""
        if self.db_manager:
            return self.db_manager.test_connection()
        return False

def main():
    """Main function for testing"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Production SQL Agent")
    parser.add_argument("--question", "-q", required=True, help="Natural language question")
    parser.add_argument("--role", "-r", default="executive", help="User role")
    parser.add_argument("--table", "-t", help="Specific table to query")
    args = parser.parse_args()
    
    try:
        agent = ProductionSQLAgent()
        
        # Show schema once
        agent.display_schema()
        
        if args.table:
            # Override table selection
            agent._determine_table = lambda x: args.table
        
        result = agent.execute_query(args.question, args.role)
        
        # Clean output format
        print("🔍 User Question:")
        print(f"   {args.question}")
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
            print()
            
            if result.data:
                print("📊 Results:")
                from tabulate import tabulate
                if len(result.data) > 0:
                    # Show first 10 rows
                    sample_data = result.data[:10]
                    if sample_data:
                        try:
                            # Filter out Cosmos DB internal fields
                            filtered_data = []
                            for item in sample_data:
                                filtered_item = {k: v for k, v in item.items() if not k.startswith('_')}
                                filtered_data.append(filtered_item)
                            
                            # Show first 5 rows in a simple format
                            for i, item in enumerate(filtered_data[:5]):
                                print(f"   Row {i+1}: {item}")
                            
                            if len(result.data) > 5:
                                print(f"   ... and {len(result.data) - 5} more rows")
                        except Exception as e:
                            print(f"   Error displaying results: {e}")
                            print(f"   Raw data: {sample_data[:3]}...")
        else:
            print("❌ Execution Error:")
            print(f"   {result.error}")
    
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")

if __name__ == "__main__":
    main()

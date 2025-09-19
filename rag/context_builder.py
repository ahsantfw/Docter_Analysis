"""
Context Knowledge Base Builder for Healthcare Text-to-SQL System
Builds comprehensive knowledge base for schema and data context using RAG
"""

import os
import yaml
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import json

logger = logging.getLogger(__name__)

@dataclass
class ContextDocument:
    """Document for context knowledge base"""
    content: str
    metadata: Dict[str, Any]
    doc_type: str  # 'schema', 'data', 'example', 'glossary'
    table_name: Optional[str] = None
    column_name: Optional[str] = None

class ContextKnowledgeBase:
    """Builds and manages context knowledge base for healthcare data"""
    
    def __init__(self, schema_path: str = "config/schema/healthcare_schema.yaml"):
        self.schema_path = schema_path
        self.schema = self._load_schema()
        self.context_documents = []
        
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
    
    def build_schema_context(self) -> List[ContextDocument]:
        """Build comprehensive schema context documents"""
        documents = []
        tables = self.schema.get('tables', {})
        
        for table_name, table_info in tables.items():
            # Table overview document
            table_doc = self._create_table_overview_doc(table_name, table_info)
            documents.append(table_doc)
            
            # Column-specific documents
            for column_name, column_info in table_info.get('fields', {}).items():
                column_doc = self._create_column_doc(table_name, column_name, column_info)
                documents.append(column_doc)
            
            # Query examples document
            examples_doc = self._create_examples_doc(table_name, table_info)
            documents.append(examples_doc)
        
        # Business glossary document
        glossary_doc = self._create_glossary_doc()
        documents.append(glossary_doc)
        
        # Cross-table relationships document
        relationships_doc = self._create_relationships_doc()
        documents.append(relationships_doc)
        
        self.context_documents.extend(documents)
        logger.info(f"Built {len(documents)} schema context documents")
        return documents
    
    def build_data_context(self, db_manager) -> List[ContextDocument]:
        """Build data context documents from actual database values"""
        documents = []
        
        try:
            # Get sample data from each table
            for table_name in self.schema.get('tables', {}).keys():
                table_docs = self._create_data_context_docs(table_name, db_manager)
                documents.extend(table_docs)
                
        except Exception as e:
            logger.error(f"Failed to build data context: {e}")
        
        self.context_documents.extend(documents)
        logger.info(f"Built {len(documents)} data context documents")
        return documents
    
    def _create_table_overview_doc(self, table_name: str, table_info: Dict[str, Any]) -> ContextDocument:
        """Create table overview document"""
        container = table_info.get('container', 'Unknown')
        description = table_info.get('description', 'No description available')
        fields = table_info.get('fields', {})
        
        content = f"""Table: {table_name}
Container: {container}
Description: {description}

This table contains {len(fields)} fields and is used for {description.lower()}.

Key fields include:
"""
        
        # Add key fields (first 5)
        for i, (field_name, field_desc) in enumerate(list(fields.items())[:5]):
            content += f"- {field_name}: {field_desc}\n"
        
        if len(fields) > 5:
            content += f"... and {len(fields) - 5} more fields\n"
        
        return ContextDocument(
            content=content,
            metadata={
                'table_name': table_name,
                'container': container,
                'field_count': len(fields),
                'doc_type': 'table_overview'
            },
            doc_type='schema',
            table_name=table_name
        )
    
    def _create_column_doc(self, table_name: str, column_name: str, column_info: str) -> ContextDocument:
        """Create column-specific document"""
        content = f"""Column: {column_name}
Table: {table_name}
Description: {column_info}

This column is part of the {table_name} table and contains {column_info.lower()}.
"""
        
        # Add data type hints
        if 'string' in column_info.lower():
            content += "Data type: String (text values)\n"
        elif 'number' in column_info.lower():
            content += "Data type: Number (numeric values)\n"
        elif 'array' in column_info.lower():
            content += "Data type: Array (list of values)\n"
        
        return ContextDocument(
            content=content,
            metadata={
                'table_name': table_name,
                'column_name': column_name,
                'data_type': self._extract_data_type(column_info),
                'doc_type': 'column'
            },
            doc_type='schema',
            table_name=table_name,
            column_name=column_name
        )
    
    def _create_examples_doc(self, table_name: str, table_info: Dict[str, Any]) -> ContextDocument:
        """Create query examples document"""
        examples = table_info.get('query_examples', [])
        if not examples:
            return None
        
        content = f"""Query Examples for {table_name}:

Common questions you can ask about this table:
"""
        
        for i, example in enumerate(examples, 1):
            content += f"{i}. {example}\n"
        
        content += f"""
These examples show the types of questions you can ask about the {table_name} table.
Use these patterns to formulate your own questions.
"""
        
        return ContextDocument(
            content=content,
            metadata={
                'table_name': table_name,
                'example_count': len(examples),
                'doc_type': 'examples'
            },
            doc_type='example',
            table_name=table_name
        )
    
    def _create_glossary_doc(self) -> ContextDocument:
        """Create business glossary document"""
        content = """Healthcare Business Glossary:

Key Terms:
- ACO: Accountable Care Organization - A group of healthcare providers who work together to provide coordinated care
- BSA: Business Services Agreement - Contract between healthcare practices and service providers
- TIN: Tax Identification Number - Unique identifier for healthcare practices
- PDV: Patient Days of Care - Metric for patient care volume
- Risk Score: Patient risk assessment score (0-100)
- PHI: Protected Health Information - Sensitive patient data requiring special handling
- Practice: Healthcare practice or clinic
- Quarter (QTR): Three-month reporting period (Q1, Q2, Q3, Q4)
- YTD: Year to Date - Cumulative values from start of year
- Revenue: Income from patient care and services
- Cost: Expenses for providing care
- Net Gain/Loss: Revenue minus costs
- Care Plan: Treatment plan for patient care
- Chronic Conditions: Long-term health conditions
- Care Team: Healthcare professionals assigned to patient
- Session Duration: Time spent using SuperDoc app
- Success Rate: Percentage of successful app interactions
- Satisfaction Score: User rating of app experience (1-5)

Common Data Patterns:
- Years: "2024", "2023", etc.
- Quarters: "QTR1", "QTR2", "QTR3", "QTR4"
- ACO Names: "ADACO", "CCPACO", "NJPACO"
- Practice Names: Various practice names
- Patient IDs: Alphanumeric identifiers
- Dates: ISO format or string format
"""
        
        return ContextDocument(
            content=content,
            metadata={
                'doc_type': 'glossary',
                'term_count': 18
            },
            doc_type='glossary'
        )
    
    def _create_relationships_doc(self) -> ContextDocument:
        """Create cross-table relationships document"""
        content = """Table Relationships:

1. BSA Metrics ↔ Gains & Losses:
   - Linked by: practice_id (TIN)
   - Relationship: Financial performance metrics and BSA compliance

2. CareTracker ↔ BSA Metrics:
   - Linked by: practice_id (TIN)
   - Relationship: Patient care data and practice performance

3. SuperDoc App ↔ All Tables:
   - Linked by: practice_id (TIN)
   - Relationship: App usage data across all practice operations

4. Common Linking Fields:
   - practice_id/TIN: Primary identifier for practices
   - practice_name: Human-readable practice name
   - year: Time-based filtering
   - period: Reporting period (quarters, months)

Query Patterns:
- To get practice performance: Join BSA Metrics with Gains & Losses
- To get patient care insights: Use CareTracker with practice filters
- To get app usage: Use SuperDoc App with practice/role filters
- To get comprehensive view: Join all tables by practice_id
"""
        
        return ContextDocument(
            content=content,
            metadata={
                'doc_type': 'relationships',
                'relationship_count': 4
            },
            doc_type='schema'
        )
    
    def _create_data_context_docs(self, table_name: str, db_manager) -> List[ContextDocument]:
        """Create data context documents from actual database values"""
        documents = []
        
        try:
            # Get sample data to understand actual values
            sample_query = f"SELECT TOP 10 * FROM c"
            data, _ = db_manager.execute_query(table_name, sample_query, max_items=10)
            
            if not data:
                return documents
            
            # Analyze unique values in key columns
            table_info = self.schema.get('tables', {}).get(table_name, {})
            key_columns = self._get_key_columns(table_info)
            
            for column in key_columns:
                if column in data[0]:  # Check if column exists in sample
                    unique_values = self._get_unique_values(table_name, column, db_manager)
                    if unique_values:
                        doc = self._create_value_doc(table_name, column, unique_values)
                        documents.append(doc)
                        
        except Exception as e:
            logger.warning(f"Failed to create data context for {table_name}: {e}")
        
        return documents
    
    def _create_value_doc(self, table_name: str, column: str, values: List[str]) -> ContextDocument:
        """Create document with actual column values"""
        content = f"""Column Values for {table_name}.{column}:

Sample values found in this column:
"""
        
        # Show first 20 values
        for value in values[:20]:
            content += f"- {value}\n"
        
        if len(values) > 20:
            content += f"... and {len(values) - 20} more values\n"
        
        content += f"""
Total unique values: {len(values)}
Use these values when asking questions about {column}.
"""
        
        return ContextDocument(
            content=content,
            metadata={
                'table_name': table_name,
                'column_name': column,
                'value_count': len(values),
                'doc_type': 'values'
            },
            doc_type='data',
            table_name=table_name,
            column_name=column
        )
    
    def _get_key_columns(self, table_info: Dict[str, Any]) -> List[str]:
        """Get key columns for data analysis"""
        fields = table_info.get('fields', {})
        key_columns = []
        
        # Prioritize columns that are likely to have interesting values
        for field_name, field_desc in fields.items():
            if any(keyword in field_desc.lower() for keyword in 
                   ['name', 'id', 'category', 'type', 'status', 'role', 'feature']):
                key_columns.append(field_name)
        
        return key_columns[:5]  # Limit to 5 columns per table
    
    def _get_unique_values(self, table_name: str, column: str, db_manager) -> List[str]:
        """Get unique values for a column"""
        try:
            query = f"SELECT DISTINCT c.{column} FROM c WHERE c.{column} IS NOT NULL"
            data, _ = db_manager.execute_query(table_name, query, max_items=100)
            
            values = []
            for item in data:
                if column in item and item[column]:
                    values.append(str(item[column]))
            
            return values[:50]  # Limit to 50 values
            
        except Exception as e:
            logger.warning(f"Failed to get unique values for {table_name}.{column}: {e}")
            return []
    
    def _extract_data_type(self, column_info: str) -> str:
        """Extract data type from column description"""
        if 'string' in column_info.lower():
            return 'string'
        elif 'number' in column_info.lower():
            return 'number'
        elif 'array' in column_info.lower():
            return 'array'
        else:
            return 'unknown'
    
    def get_all_documents(self) -> List[ContextDocument]:
        """Get all context documents"""
        return self.context_documents
    
    def get_documents_by_type(self, doc_type: str) -> List[ContextDocument]:
        """Get documents by type"""
        return [doc for doc in self.context_documents if doc.doc_type == doc_type]
    
    def get_documents_by_table(self, table_name: str) -> List[ContextDocument]:
        """Get documents by table name"""
        return [doc for doc in self.context_documents if doc.table_name == table_name]
    
    def export_to_json(self, file_path: str) -> None:
        """Export context documents to JSON file"""
        data = []
        for doc in self.context_documents:
            data.append({
                'content': doc.content,
                'metadata': doc.metadata,
                'doc_type': doc.doc_type,
                'table_name': doc.table_name,
                'column_name': doc.column_name
            })
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        logger.info(f"Exported {len(data)} documents to {file_path}")

def build_context_knowledge_base(schema_path: str, db_manager=None) -> ContextKnowledgeBase:
    """Build complete context knowledge base"""
    kb = ContextKnowledgeBase(schema_path)
    
    # Build schema context
    kb.build_schema_context()
    
    # Build data context if database manager provided
    if db_manager:
        kb.build_data_context(db_manager)
    
    return kb

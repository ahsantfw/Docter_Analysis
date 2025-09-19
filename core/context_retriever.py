"""
Context Retriever for Healthcare Text-to-SQL System
Retrieves relevant context from knowledge base to enhance user questions
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import re

from rag.context_builder import ContextDocument
from rag.vector_store import VectorDocument, GoogleCloudVectorStore

logger = logging.getLogger(__name__)

@dataclass
class ContextResult:
    """Result of context retrieval"""
    schema_context: str
    data_context: str
    similar_values: List[str]
    suggested_columns: List[Dict[str, Any]]
    confidence_score: float

class ContextRetriever:
    """Retrieves relevant context for user questions"""
    
    def __init__(self, vector_store: GoogleCloudVectorStore):
        self.vector_store = vector_store
        self.schema_documents = []
        self.data_documents = []
        self._load_documents()
    
    def _load_documents(self):
        """Load and categorize documents from vector store"""
        try:
            # Get all documents
            all_docs = self.vector_store.documents
            
            # Categorize documents
            for doc in all_docs:
                if doc.metadata.get('doc_type') in ['schema', 'table_overview', 'column', 'glossary', 'relationships']:
                    self.schema_documents.append(doc)
                elif doc.metadata.get('doc_type') in ['data', 'values']:
                    self.data_documents.append(doc)
            
            logger.info(f"Loaded {len(self.schema_documents)} schema docs and {len(self.data_documents)} data docs")
            
        except Exception as e:
            logger.error(f"Failed to load documents: {e}")
    
    def retrieve_schema_context(self, question: str) -> str:
        """Retrieve schema context for question"""
        try:
            # Search for relevant schema documents
            results = self.vector_store.search_similar(
                query=question,
                top_k=5,
                filters={'doc_type': ['schema', 'table_overview', 'column', 'glossary', 'relationships']}
            )
            
            if not results:
                return "No schema context found."
            
            # Build context string
            context_parts = []
            context_parts.append("📋 Database Schema Context:")
            context_parts.append("=" * 50)
            
            for doc, similarity in results:
                if similarity > 0.3:  # Only include relevant results
                    context_parts.append(f"\n{doc.content}")
                    context_parts.append(f"[Relevance: {similarity:.2f}]")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Failed to retrieve schema context: {e}")
            return "Error retrieving schema context."
    
    def retrieve_data_context(self, question: str) -> str:
        """Retrieve data context for question"""
        try:
            # Search for relevant data documents
            results = self.vector_store.search_similar(
                query=question,
                top_k=3,
                filters={'doc_type': ['data', 'values']}
            )
            
            if not results:
                return "No data context found."
            
            # Build context string
            context_parts = []
            context_parts.append("📊 Data Context:")
            context_parts.append("=" * 30)
            
            for doc, similarity in results:
                if similarity > 0.2:  # Lower threshold for data context
                    context_parts.append(f"\n{doc.content}")
                    context_parts.append(f"[Relevance: {similarity:.2f}]")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Failed to retrieve data context: {e}")
            return "Error retrieving data context."
    
    def retrieve_similar_values(self, question: str, table_name: str = None, column_name: str = None) -> List[str]:
        """Retrieve similar values for question"""
        try:
            # Extract potential values from question
            potential_values = self._extract_potential_values(question)
            
            if not potential_values:
                return []
            
            # Search for similar values in data documents
            similar_values = []
            
            for value in potential_values:
                results = self.vector_store.search_similar(
                    query=value,
                    top_k=3,
                    filters={'doc_type': 'values'}
                )
                
                for doc, similarity in results:
                    if similarity > 0.5:  # High similarity threshold
                        # Extract values from document content
                        values = self._extract_values_from_content(doc.content)
                        similar_values.extend(values)
            
            # Remove duplicates and return top 10
            unique_values = list(set(similar_values))
            return unique_values[:10]
            
        except Exception as e:
            logger.error(f"Failed to retrieve similar values: {e}")
            return []
    
    def get_suggested_columns(self, question: str) -> List[Dict[str, Any]]:
        """Get suggested columns based on question"""
        try:
            # Search for relevant column documents
            results = self.vector_store.search_similar(
                query=question,
                top_k=10,
                filters={'doc_type': 'column'}
            )
            
            suggestions = []
            for doc, similarity in results:
                if similarity > 0.3:
                    suggestion = {
                        'table_name': doc.metadata.get('table_name'),
                        'column_name': doc.metadata.get('column_name'),
                        'description': doc.content,
                        'relevance': similarity
                    }
                    suggestions.append(suggestion)
            
            # Sort by relevance
            suggestions.sort(key=lambda x: x['relevance'], reverse=True)
            return suggestions[:5]
            
        except Exception as e:
            logger.error(f"Failed to get suggested columns: {e}")
            return []
    
    def retrieve_comprehensive_context(self, question: str) -> ContextResult:
        """Retrieve comprehensive context for question"""
        try:
            # Get all types of context
            schema_context = self.retrieve_schema_context(question)
            data_context = self.retrieve_data_context(question)
            similar_values = self.retrieve_similar_values(question)
            suggested_columns = self.get_suggested_columns(question)
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence_score(
                schema_context, data_context, similar_values, suggested_columns
            )
            
            return ContextResult(
                schema_context=schema_context,
                data_context=data_context,
                similar_values=similar_values,
                suggested_columns=suggested_columns,
                confidence_score=confidence_score
            )
            
        except Exception as e:
            logger.error(f"Failed to retrieve comprehensive context: {e}")
            return ContextResult(
                schema_context="Error retrieving context",
                data_context="",
                similar_values=[],
                suggested_columns=[],
                confidence_score=0.0
            )
    
    def _extract_potential_values(self, question: str) -> List[str]:
        """Extract potential values from question"""
        values = []
        
        # Look for quoted strings
        quoted_strings = re.findall(r'"([^"]*)"', question)
        values.extend(quoted_strings)
        
        # Look for capitalized words (potential proper nouns)
        capitalized_words = re.findall(r'\b[A-Z][a-zA-Z]+\b', question)
        values.extend(capitalized_words)
        
        # Look for numbers
        numbers = re.findall(r'\b\d+\b', question)
        values.extend(numbers)
        
        # Look for common patterns
        patterns = [
            r'\b(ADACO|CCPACO|NJPACO)\b',  # ACO names
            r'\b(QTR[1-4]|Q[1-4])\b',  # Quarters
            r'\b(202[0-9])\b',  # Years
            r'\b(Doctor|Nurse|Admin)\b',  # Roles
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, question, re.IGNORECASE)
            values.extend(matches)
        
        return list(set(values))  # Remove duplicates
    
    def _extract_values_from_content(self, content: str) -> List[str]:
        """Extract values from document content"""
        values = []
        
        # Look for bullet points with values
        lines = content.split('\n')
        for line in lines:
            if line.strip().startswith('- '):
                value = line.strip()[2:].strip()
                if value and not value.startswith('['):  # Skip metadata
                    values.append(value)
        
        return values
    
    def _calculate_confidence_score(
        self, 
        schema_context: str, 
        data_context: str, 
        similar_values: List[str], 
        suggested_columns: List[Dict[str, Any]]
    ) -> float:
        """Calculate confidence score for context retrieval"""
        score = 0.0
        
        # Schema context score
        if schema_context and "No schema context found" not in schema_context:
            score += 0.3
        
        # Data context score
        if data_context and "No data context found" not in data_context:
            score += 0.2
        
        # Similar values score
        if similar_values:
            score += min(0.3, len(similar_values) * 0.05)
        
        # Suggested columns score
        if suggested_columns:
            score += min(0.2, len(suggested_columns) * 0.04)
        
        return min(1.0, score)
    
    def get_table_suggestions(self, question: str) -> List[Dict[str, Any]]:
        """Get table suggestions based on question"""
        try:
            # Search for table overview documents
            results = self.vector_store.search_similar(
                query=question,
                top_k=5,
                filters={'doc_type': 'table_overview'}
            )
            
            suggestions = []
            for doc, similarity in results:
                if similarity > 0.2:
                    suggestion = {
                        'table_name': doc.metadata.get('table_name'),
                        'description': doc.content,
                        'relevance': similarity
                    }
                    suggestions.append(suggestion)
            
            # Sort by relevance
            suggestions.sort(key=lambda x: x['relevance'], reverse=True)
            return suggestions
            
        except Exception as e:
            logger.error(f"Failed to get table suggestions: {e}")
            return []
    
    def get_query_examples(self, table_name: str) -> List[str]:
        """Get query examples for a specific table"""
        try:
            # Search for example documents for the table
            results = self.vector_store.search_similar(
                query=f"examples {table_name}",
                top_k=3,
                filters={'table_name': table_name, 'doc_type': 'examples'}
            )
            
            examples = []
            for doc, similarity in results:
                if similarity > 0.3:
                    # Extract examples from content
                    lines = doc.content.split('\n')
                    for line in lines:
                        if re.match(r'\d+\.', line.strip()):
                            example = line.strip().split('.', 1)[1].strip()
                            examples.append(example)
            
            return examples
            
        except Exception as e:
            logger.error(f"Failed to get query examples: {e}")
            return []
    
    def refresh_documents(self):
        """Refresh document cache"""
        self._load_documents()
        logger.info("Refreshed document cache")

def create_context_retriever(vector_store: GoogleCloudVectorStore) -> ContextRetriever:
    """Create context retriever instance"""
    return ContextRetriever(vector_store)

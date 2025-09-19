"""
Context Enhancer for Healthcare Text-to-SQL System
Enhances user questions with database context to improve SQL generation accuracy
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from core.context_retriever import ContextRetriever, ContextResult
from .value_lookup import ValueLookupEngine, ColumnSuggestion
from rag.context_builder import ContextKnowledgeBase

logger = logging.getLogger(__name__)

@dataclass
class EnhancedQuestion:
    """Enhanced question with context"""
    original_question: str
    enhanced_question: str
    schema_context: str
    data_context: str
    similar_values: List[str]
    suggested_columns: List[ColumnSuggestion]
    confidence_score: float
    suggested_table: Optional[str] = None

class ContextEnhancer:
    """Enhances user questions with database context"""
    
    def __init__(
        self, 
        context_retriever: ContextRetriever,
        value_lookup: ValueLookupEngine,
        schema_kb: ContextKnowledgeBase
    ):
        self.context_retriever = context_retriever
        self.value_lookup = value_lookup
        self.schema_kb = schema_kb
        
    def enhance_question(self, question: str) -> EnhancedQuestion:
        """Enhance user question with comprehensive context"""
        try:
            # Get comprehensive context
            context_result = self.context_retriever.retrieve_comprehensive_context(question)
            
            # Get column suggestions
            column_suggestions = self.value_lookup.get_column_suggestions(question)
            
            # Suggest table based on question content
            suggested_table = self._suggest_table(question)
            
            # Build enhanced question
            enhanced_question = self._build_enhanced_question(
                question, 
                context_result, 
                column_suggestions,
                suggested_table
            )
            
            return EnhancedQuestion(
                original_question=question,
                enhanced_question=enhanced_question,
                schema_context=context_result.schema_context,
                data_context=context_result.data_context,
                similar_values=context_result.similar_values,
                suggested_columns=column_suggestions,
                confidence_score=context_result.confidence_score,
                suggested_table=suggested_table
            )
            
        except Exception as e:
            logger.error(f"Failed to enhance question: {e}")
            return EnhancedQuestion(
                original_question=question,
                enhanced_question=question,
                schema_context="Error retrieving context",
                data_context="",
                similar_values=[],
                suggested_columns=[],
                confidence_score=0.0
            )
    
    def _build_enhanced_question(
        self, 
        question: str, 
        context_result: ContextResult,
        column_suggestions: List[ColumnSuggestion],
        suggested_table: Optional[str]
    ) -> str:
        """Build enhanced question with context"""
        
        enhanced_parts = []
        
        # Original question
        enhanced_parts.append(f"User Question: {question}")
        enhanced_parts.append("")
        
        # Database context
        if context_result.schema_context and "No schema context found" not in context_result.schema_context:
            enhanced_parts.append("Database Context:")
            enhanced_parts.append(context_result.schema_context)
            enhanced_parts.append("")
        
        # Data context
        if context_result.data_context and "No data context found" not in context_result.data_context:
            enhanced_parts.append("Available Data:")
            enhanced_parts.append(context_result.data_context)
            enhanced_parts.append("")
        
        # Similar values
        if context_result.similar_values:
            enhanced_parts.append("Similar Values Found:")
            for value in context_result.similar_values[:5]:
                enhanced_parts.append(f"- {value}")
            enhanced_parts.append("")
        
        # Column suggestions
        if column_suggestions:
            enhanced_parts.append("Relevant Columns:")
            for suggestion in column_suggestions[:3]:
                enhanced_parts.append(f"- {suggestion.table_name}.{suggestion.column_name}: {suggestion.description}")
            enhanced_parts.append("")
        
        # Table suggestion
        if suggested_table:
            enhanced_parts.append(f"Suggested Table: {suggested_table}")
            enhanced_parts.append("")
        
        # Instructions
        enhanced_parts.append("Instructions:")
        enhanced_parts.append("- Use the context above to understand the database structure")
        enhanced_parts.append("- Use the similar values when constructing WHERE clauses")
        enhanced_parts.append("- Use the suggested columns in your SELECT and WHERE clauses")
        enhanced_parts.append("- Generate accurate Cosmos DB SQL query")
        
        return "\n".join(enhanced_parts)
    
    def _suggest_table(self, question: str) -> Optional[str]:
        """Suggest table based on question content"""
        question_lower = question.lower()
        
        # Table selection logic based on keywords
        table_keywords = {
            'bsa_metrics': ['bsa', 'metric', 'quarter', 'qtr', 'aco', 'practice', 'performance'],
            'caretracker': ['patient', 'care', 'visit', 'appointment', 'medical', 'treatment'],
            'gains_losses': ['revenue', 'cost', 'profit', 'financial', 'gain', 'loss', 'money'],
            'superdoc_app': ['app', 'user', 'feature', 'usage', 'session', 'application']
        }
        
        # Calculate scores for each table
        table_scores = {}
        for table, keywords in table_keywords.items():
            score = sum(1 for keyword in keywords if keyword in question_lower)
            if score > 0:
                table_scores[table] = score
        
        # Return table with highest score
        if table_scores:
            return max(table_scores, key=table_scores.get)
        
        return None
    
    def get_context_summary(self, question: str) -> Dict[str, Any]:
        """Get context summary for question"""
        try:
            enhanced = self.enhance_question(question)
            
            return {
                'original_question': enhanced.original_question,
                'suggested_table': enhanced.suggested_table,
                'confidence_score': enhanced.confidence_score,
                'schema_context_available': "No schema context found" not in enhanced.schema_context,
                'data_context_available': "No data context found" not in enhanced.data_context,
                'similar_values_count': len(enhanced.similar_values),
                'suggested_columns_count': len(enhanced.suggested_columns),
                'top_similar_values': enhanced.similar_values[:3],
                'top_suggested_columns': [
                    {
                        'table': col.table_name,
                        'column': col.column_name,
                        'description': col.description,
                        'relevance': col.relevance_score
                    }
                    for col in enhanced.suggested_columns[:3]
                ]
            }
            
        except Exception as e:
            logger.error(f"Failed to get context summary: {e}")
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
    
    def suggest_question_improvements(self, question: str) -> List[str]:
        """Suggest improvements to user question"""
        suggestions = []
        
        try:
            # Check if question is too vague
            if len(question.split()) < 3:
                suggestions.append("Please provide more specific details about what you want to know")
            
            # Check for common issues
            if '?' not in question:
                suggestions.append("Consider phrasing as a question for better results")
            
            # Check for table-specific suggestions
            suggested_table = self._suggest_table(question)
            if suggested_table:
                table_examples = self._get_table_examples(suggested_table)
                if table_examples:
                    suggestions.append(f"Here are some example questions for {suggested_table}:")
                    suggestions.extend([f"- {example}" for example in table_examples[:3]])
            
            # Check for value suggestions
            enhanced = self.enhance_question(question)
            if enhanced.similar_values:
                suggestions.append("Consider using these specific values in your question:")
                suggestions.extend([f"- {value}" for value in enhanced.similar_values[:3]])
            
        except Exception as e:
            logger.error(f"Failed to suggest improvements: {e}")
            suggestions.append("Unable to provide suggestions at this time")
        
        return suggestions
    
    def _get_table_examples(self, table_name: str) -> List[str]:
        """Get example questions for a table"""
        try:
            # Get examples from schema
            table_info = self.schema_kb.schema.get('tables', {}).get(table_name, {})
            examples = table_info.get('query_examples', [])
            
            return examples
            
        except Exception as e:
            logger.error(f"Failed to get table examples: {e}")
            return []
    
    def validate_question(self, question: str) -> Dict[str, Any]:
        """Validate user question and provide feedback"""
        validation_result = {
            'is_valid': True,
            'issues': [],
            'suggestions': [],
            'confidence': 0.0
        }
        
        try:
            # Basic validation
            if not question or len(question.strip()) < 3:
                validation_result['is_valid'] = False
                validation_result['issues'].append("Question is too short")
                return validation_result
            
            # Check for SQL injection patterns
            sql_patterns = [';', '--', '/*', '*/', 'DROP', 'DELETE', 'INSERT', 'UPDATE']
            for pattern in sql_patterns:
                if pattern.upper() in question.upper():
                    validation_result['issues'].append(f"Potentially unsafe pattern detected: {pattern}")
            
            # Get context and confidence
            enhanced = self.enhance_question(question)
            validation_result['confidence'] = enhanced.confidence_score
            
            # Check if we have good context
            if enhanced.confidence_score < 0.3:
                validation_result['suggestions'].append("Consider providing more specific details about your question")
            
            if not enhanced.suggested_table:
                validation_result['suggestions'].append("Consider specifying which data area you're interested in (e.g., patient care, financial data, app usage)")
            
            # Get improvement suggestions
            improvement_suggestions = self.suggest_question_improvements(question)
            validation_result['suggestions'].extend(improvement_suggestions)
            
        except Exception as e:
            logger.error(f"Failed to validate question: {e}")
            validation_result['is_valid'] = False
            validation_result['issues'].append("Validation failed")
        
        return validation_result

def create_context_enhancer(
    context_retriever: ContextRetriever,
    value_lookup: ValueLookupEngine,
    schema_kb: ContextKnowledgeBase
) -> ContextEnhancer:
    """Create context enhancer instance"""
    return ContextEnhancer(context_retriever, value_lookup, schema_kb)

"""
Value Lookup Engine for Healthcare Text-to-SQL System
Finds similar values and suggests columns using fuzzy matching and pattern analysis
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from difflib import SequenceMatcher
import Levenshtein

logger = logging.getLogger(__name__)

@dataclass
class ValueMatch:
    """Value match result"""
    value: str
    similarity: float
    match_type: str  # 'exact', 'fuzzy', 'pattern', 'phonetic'

@dataclass
class ColumnSuggestion:
    """Column suggestion result"""
    table_name: str
    column_name: str
    description: str
    relevance_score: float
    sample_values: List[str]

class ValueLookupEngine:
    """Engine for finding similar values and suggesting columns"""
    
    def __init__(self, db_manager=None):
        self.db_manager = db_manager
        self.value_cache = {}
        self.pattern_cache = {}
        
    def find_similar_values(
        self, 
        table_name: str, 
        column: str, 
        query: str,
        max_results: int = 10
    ) -> List[ValueMatch]:
        """Find similar values in a column"""
        try:
            # Get cached values or fetch from database
            cache_key = f"{table_name}.{column}"
            if cache_key not in self.value_cache:
                self.value_cache[cache_key] = self._get_column_values(table_name, column)
            
            values = self.value_cache[cache_key]
            if not values:
                return []
            
            # Find matches
            matches = []
            
            # Exact matches
            exact_matches = [v for v in values if v.lower() == query.lower()]
            for match in exact_matches:
                matches.append(ValueMatch(
                    value=match,
                    similarity=1.0,
                    match_type='exact'
                ))
            
            # Fuzzy matches
            fuzzy_matches = self._find_fuzzy_matches(values, query)
            matches.extend(fuzzy_matches)
            
            # Pattern matches
            pattern_matches = self._find_pattern_matches(values, query)
            matches.extend(pattern_matches)
            
            # Phonetic matches
            phonetic_matches = self._find_phonetic_matches(values, query)
            matches.extend(phonetic_matches)
            
            # Remove duplicates and sort by similarity
            unique_matches = self._deduplicate_matches(matches)
            unique_matches.sort(key=lambda x: x.similarity, reverse=True)
            
            return unique_matches[:max_results]
            
        except Exception as e:
            logger.error(f"Failed to find similar values: {e}")
            return []
    
    def get_column_suggestions(self, question: str) -> List[ColumnSuggestion]:
        """Get column suggestions based on question"""
        try:
            # Extract keywords from question
            keywords = self._extract_keywords(question)
            
            # Define column patterns and their relevance
            column_patterns = {
                'practice': ['practice', 'clinic', 'office', 'facility'],
                'patient': ['patient', 'person', 'individual', 'client'],
                'financial': ['revenue', 'cost', 'profit', 'money', 'financial', 'gain', 'loss'],
                'time': ['date', 'time', 'year', 'quarter', 'month', 'period'],
                'metric': ['metric', 'score', 'rate', 'percentage', 'value'],
                'app': ['app', 'application', 'feature', 'usage', 'session'],
                'care': ['care', 'treatment', 'medical', 'health', 'condition'],
                'role': ['role', 'doctor', 'nurse', 'admin', 'user']
            }
            
            suggestions = []
            
            # Map to actual columns based on healthcare schema
            column_mappings = {
                'practice': [
                    ('bsa_metrics', 'Practice', 'Practice name'),
                    ('caretracker', 'practice_name', 'Practice name'),
                    ('gains_losses', 'practice_name', 'Practice name'),
                    ('superdoc_app', 'practice_name', 'Practice name')
                ],
                'patient': [
                    ('caretracker', 'patient_name', 'Patient name'),
                    ('caretracker', 'patient_id', 'Patient ID')
                ],
                'financial': [
                    ('gains_losses', 'revenue', 'Revenue amount'),
                    ('gains_losses', 'costs', 'Cost amount'),
                    ('gains_losses', 'net_gain_loss', 'Net gain/loss'),
                    ('bsa_metrics', 'AVG', 'Average value'),
                    ('bsa_metrics', 'WgtAvg', 'Weighted average')
                ],
                'time': [
                    ('bsa_metrics', 'Year', 'Year'),
                    ('bsa_metrics', 'QTR1', 'Quarter 1'),
                    ('bsa_metrics', 'QTR2', 'Quarter 2'),
                    ('bsa_metrics', 'QTR3', 'Quarter 3'),
                    ('bsa_metrics', 'QTR4', 'Quarter 4'),
                    ('caretracker', 'last_visit', 'Last visit date'),
                    ('caretracker', 'next_appointment', 'Next appointment')
                ],
                'metric': [
                    ('bsa_metrics', 'Metric', 'Metric name'),
                    ('bsa_metrics', 'AVG', 'Average value'),
                    ('caretracker', 'risk_score', 'Risk score'),
                    ('superdoc_app', 'success_rate', 'Success rate'),
                    ('superdoc_app', 'satisfaction_score', 'Satisfaction score')
                ],
                'app': [
                    ('superdoc_app', 'feature_used', 'Feature used'),
                    ('superdoc_app', 'usage_count', 'Usage count'),
                    ('superdoc_app', 'session_duration', 'Session duration'),
                    ('superdoc_app', 'total_sessions', 'Total sessions')
                ],
                'care': [
                    ('caretracker', 'care_plan', 'Care plan'),
                    ('caretracker', 'chronic_conditions', 'Chronic conditions'),
                    ('caretracker', 'medications', 'Medications'),
                    ('caretracker', 'care_team', 'Care team')
                ],
                'role': [
                    ('superdoc_app', 'role', 'User role'),
                    ('superdoc_app', 'user_name', 'User name')
                ]
            }
            
            # Calculate relevance scores
            for pattern, keywords_list in column_patterns.items():
                relevance = self._calculate_keyword_relevance(keywords, keywords_list)
                if relevance > 0.1:  # Only include relevant patterns
                    if pattern in column_mappings:
                        for table, column, description in column_mappings[pattern]:
                            suggestion = ColumnSuggestion(
                                table_name=table,
                                column_name=column,
                                description=description,
                                relevance_score=relevance,
                                sample_values=self._get_sample_values(table, column)
                            )
                            suggestions.append(suggestion)
            
            # Sort by relevance
            suggestions.sort(key=lambda x: x.relevance_score, reverse=True)
            return suggestions[:10]
            
        except Exception as e:
            logger.error(f"Failed to get column suggestions: {e}")
            return []
    
    def suggest_value_formats(self, column: str) -> List[str]:
        """Suggest value formats for a column"""
        try:
            # Define format patterns based on column names
            format_patterns = {
                'year': ['2024', '2023', '2022'],
                'quarter': ['QTR1', 'QTR2', 'QTR3', 'QTR4', 'Q1', 'Q2', 'Q3', 'Q4'],
                'aco': ['ADACO', 'CCPACO', 'NJPACO'],
                'role': ['Doctor', 'Nurse', 'Admin', 'Manager'],
                'status': ['Active', 'Inactive', 'Discharged'],
                'id': ['12345', 'ABC123', 'P-001'],
                'date': ['2024-01-15', '01/15/2024', 'January 15, 2024'],
                'percentage': ['85.5%', '85.5', '0.855'],
                'score': ['85', '85.5', '8.5/10']
            }
            
            # Match column to format patterns
            column_lower = column.lower()
            for pattern, formats in format_patterns.items():
                if pattern in column_lower:
                    return formats
            
            return ['Sample value']
            
        except Exception as e:
            logger.error(f"Failed to suggest value formats: {e}")
            return ['Sample value']
    
    def _get_column_values(self, table_name: str, column: str) -> List[str]:
        """Get unique values from a column"""
        try:
            if not self.db_manager:
                return []
            
            # Query for distinct values
            query = f"SELECT DISTINCT c.{column} FROM c WHERE c.{column} IS NOT NULL"
            data, _ = self.db_manager.execute_query(table_name, query, max_items=100)
            
            values = []
            for item in data:
                if column in item and item[column]:
                    values.append(str(item[column]))
            
            return values
            
        except Exception as e:
            logger.warning(f"Failed to get column values for {table_name}.{column}: {e}")
            return []
    
    def _find_fuzzy_matches(self, values: List[str], query: str) -> List[ValueMatch]:
        """Find fuzzy matches using Levenshtein distance"""
        matches = []
        
        for value in values:
            # Calculate similarity using Levenshtein distance
            distance = Levenshtein.distance(query.lower(), value.lower())
            max_len = max(len(query), len(value))
            similarity = 1 - (distance / max_len) if max_len > 0 else 0
            
            if similarity > 0.6:  # Threshold for fuzzy matches
                matches.append(ValueMatch(
                    value=value,
                    similarity=similarity,
                    match_type='fuzzy'
                ))
        
        return matches
    
    def _find_pattern_matches(self, values: List[str], query: str) -> List[ValueMatch]:
        """Find pattern matches using regex"""
        matches = []
        
        # Convert query to regex pattern
        pattern = self._query_to_regex(query)
        
        for value in values:
            if re.search(pattern, value, re.IGNORECASE):
                # Calculate similarity based on pattern match
                similarity = SequenceMatcher(None, query.lower(), value.lower()).ratio()
                matches.append(ValueMatch(
                    value=value,
                    similarity=similarity,
                    match_type='pattern'
                ))
        
        return matches
    
    def _find_phonetic_matches(self, values: List[str], query: str) -> List[ValueMatch]:
        """Find phonetic matches using Soundex"""
        matches = []
        
        try:
            query_soundex = self._soundex(query)
            
            for value in values:
                value_soundex = self._soundex(value)
                if query_soundex == value_soundex:
                    similarity = SequenceMatcher(None, query.lower(), value.lower()).ratio()
                    matches.append(ValueMatch(
                        value=value,
                        similarity=similarity,
                        match_type='phonetic'
                    ))
        except Exception as e:
            logger.warning(f"Phonetic matching failed: {e}")
        
        return matches
    
    def _query_to_regex(self, query: str) -> str:
        """Convert query to regex pattern"""
        # Escape special regex characters
        escaped = re.escape(query)
        
        # Replace spaces with optional characters
        pattern = escaped.replace(r'\ ', r'\s*')
        
        # Make it case insensitive
        return f"(?i){pattern}"
    
    def _soundex(self, word: str) -> str:
        """Generate Soundex code for phonetic matching"""
        if not word:
            return ""
        
        word = word.upper()
        
        # Keep first letter
        soundex = word[0]
        
        # Replace consonants with digits
        replacements = {
            'BFPV': '1',
            'CGJKQSXZ': '2',
            'DT': '3',
            'L': '4',
            'MN': '5',
            'R': '6'
        }
        
        for chars, digit in replacements.items():
            for char in chars:
                word = word.replace(char, digit)
        
        # Remove vowels and H, W, Y
        word = re.sub(r'[AEIOUHWY]', '', word[1:])
        
        # Remove duplicates
        word = re.sub(r'(.)\1+', r'\1', word)
        
        # Pad with zeros and truncate
        soundex += word
        soundex = soundex.ljust(4, '0')[:4]
        
        return soundex
    
    def _deduplicate_matches(self, matches: List[ValueMatch]) -> List[ValueMatch]:
        """Remove duplicate matches, keeping the best similarity score"""
        seen = set()
        unique_matches = []
        
        for match in matches:
            if match.value not in seen:
                seen.add(match.value)
                unique_matches.append(match)
        
        return unique_matches
    
    def _extract_keywords(self, question: str) -> List[str]:
        """Extract keywords from question"""
        # Convert to lowercase and split
        words = question.lower().split()
        
        # Remove common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'can', 'what', 'when', 'where', 'why', 'how'
        }
        
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        return keywords
    
    def _calculate_keyword_relevance(self, question_keywords: List[str], pattern_keywords: List[str]) -> float:
        """Calculate relevance score based on keyword overlap"""
        if not question_keywords or not pattern_keywords:
            return 0.0
        
        # Count matches
        matches = sum(1 for keyword in question_keywords if keyword in pattern_keywords)
        
        # Calculate relevance score
        relevance = matches / len(pattern_keywords)
        
        return relevance
    
    def _get_sample_values(self, table_name: str, column: str) -> List[str]:
        """Get sample values for a column"""
        try:
            if not self.db_manager:
                return []
            
            # Get a few sample values
            query = f"SELECT TOP 5 c.{column} FROM c WHERE c.{column} IS NOT NULL"
            data, _ = self.db_manager.execute_query(table_name, query, max_items=5)
            
            values = []
            for item in data:
                if column in item and item[column]:
                    values.append(str(item[column]))
            
            return values
            
        except Exception as e:
            logger.warning(f"Failed to get sample values for {table_name}.{column}: {e}")
            return []
    
    def clear_cache(self):
        """Clear value cache"""
        self.value_cache = {}
        self.pattern_cache = {}
        logger.info("Cleared value lookup cache")

def create_value_lookup_engine(db_manager=None) -> ValueLookupEngine:
    """Create value lookup engine instance"""
    return ValueLookupEngine(db_manager)

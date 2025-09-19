"""
Google Cloud Vector Store Integration for Healthcare Text-to-SQL System
Manages vector embeddings and similarity search using Google Cloud services
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import numpy as np

logger = logging.getLogger(__name__)

try:
    from google.cloud import aiplatform
    from google.cloud.aiplatform import matching_engine
    from google.cloud.aiplatform.matching_engine import MatchingEngineIndexEndpoint
    from google.cloud import storage
    from google.oauth2 import service_account
except ImportError:
    logger.warning("Google Cloud AI Platform not installed. Run: pip install google-cloud-aiplatform")
    aiplatform = None
    matching_engine = None
    MatchingEngineIndexEndpoint = None
    storage = None
    service_account = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    logger.warning("Sentence transformers not installed. Run: pip install sentence-transformers")
    SentenceTransformer = None

try:
    import openai
except ImportError:
    logger.warning("OpenAI not installed. Run: pip install openai")
    openai = None

@dataclass
class VectorDocument:
    """Document with vector embedding"""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[np.ndarray] = None

class GoogleCloudVectorStore:
    """Google Cloud Vector Store for context documents"""
    
    def __init__(
        self,
        project_id: str,
        location: str = "global",
        index_name: str = "healthcare-context-index",
        credentials_path: Optional[str] = None,
        data_store_id: Optional[str] = None,
        search_engine_id: Optional[str] = None
    ):
        self.project_id = project_id
        self.location = location
        self.index_name = index_name
        self.credentials_path = credentials_path
        self.data_store_id = data_store_id
        self.search_engine_id = search_engine_id
        
        # Initialize clients
        self._initialize_clients()
        
        # Initialize embedding model
        self.embedding_model = self._initialize_embedding_model()
        
        # Vector store state
        self.documents = []
        self.index_endpoint = None
        self.index = None
        
    def _initialize_clients(self):
        """Initialize Google Cloud clients"""
        try:
            if self.credentials_path and os.path.exists(self.credentials_path):
                credentials = service_account.Credentials.from_service_account_file(
                    self.credentials_path
                )
                aiplatform.init(
                    project=self.project_id,
                    location=self.location,
                    credentials=credentials
                )
            else:
                aiplatform.init(
                    project=self.project_id,
                    location=self.location
                )
            
            logger.info(f"Initialized Google Cloud AI Platform for project {self.project_id}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Cloud clients: {e}")
            raise
    
    def _initialize_embedding_model(self):
        """Initialize embedding model"""
        try:
            # Try to use Azure OpenAI for embeddings if available
            if openai and os.environ.get("AZURE_OPENAI_API_KEY"):
                return "azure_openai"
            elif SentenceTransformer:
                # Use sentence-transformers as fallback
                model = SentenceTransformer('all-MiniLM-L6-v2')
                logger.info("Using sentence-transformers for embeddings")
                return model
            else:
                logger.warning("No embedding model available")
                return None
                
        except Exception as e:
            logger.error(f"Failed to initialize embedding model: {e}")
            return None
    
    def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to vector store"""
        try:
            # Generate embeddings for documents
            for doc in documents:
                if doc.embedding is None:
                    doc.embedding = self._generate_embedding(doc.content)
            
            self.documents.extend(documents)
            logger.info(f"Added {len(documents)} documents to vector store")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            return False
    
    def search_similar(
        self, 
        query: str, 
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[VectorDocument, float]]:
        """Search for similar documents"""
        try:
            # Generate query embedding
            query_embedding = self._generate_embedding(query)
            
            # Calculate similarities
            similarities = []
            for doc in self.documents:
                # Apply filters if provided
                if filters and not self._matches_filters(doc.metadata, filters):
                    continue
                
                # Calculate cosine similarity
                similarity = self._cosine_similarity(query_embedding, doc.embedding)
                similarities.append((doc, similarity))
            
            # Sort by similarity and return top_k
            similarities.sort(key=lambda x: x[1], reverse=True)
            return similarities[:top_k]
            
        except Exception as e:
            logger.error(f"Failed to search similar documents: {e}")
            return []
    
    def search_by_metadata(self, filters: Dict[str, Any]) -> List[VectorDocument]:
        """Search documents by metadata filters"""
        try:
            results = []
            for doc in self.documents:
                if self._matches_filters(doc.metadata, filters):
                    results.append(doc)
            
            logger.info(f"Found {len(results)} documents matching filters")
            return results
            
        except Exception as e:
            logger.error(f"Failed to search by metadata: {e}")
            return []
    
    def _generate_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for text"""
        try:
            if self.embedding_model == "azure_openai":
                return self._generate_azure_openai_embedding(text)
            elif hasattr(self.embedding_model, 'encode'):
                # Sentence transformer
                embedding = self.embedding_model.encode(text)
                return embedding
            else:
                # Fallback: simple hash-based embedding
                return self._generate_hash_embedding(text)
                
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            return self._generate_hash_embedding(text)
    
    def _generate_azure_openai_embedding(self, text: str) -> np.ndarray:
        """Generate embedding using Azure OpenAI"""
        try:
            response = openai.Embedding.create(
                input=text,
                engine="text-embedding-3-large"  # or text-embedding-3-small
            )
            embedding = response['data'][0]['embedding']
            return np.array(embedding)
            
        except Exception as e:
            logger.error(f"Azure OpenAI embedding failed: {e}")
            return self._generate_hash_embedding(text)
    
    def _generate_hash_embedding(self, text: str) -> np.ndarray:
        """Generate simple hash-based embedding as fallback"""
        import hashlib
        
        # Create a simple hash-based embedding
        hash_obj = hashlib.md5(text.encode())
        hash_bytes = hash_obj.digest()
        
        # Convert to numpy array (pad or truncate to 384 dimensions)
        embedding = np.frombuffer(hash_bytes, dtype=np.uint8)
        
        # Pad or truncate to 384 dimensions
        if len(embedding) < 384:
            embedding = np.pad(embedding, (0, 384 - len(embedding)), mode='constant')
        else:
            embedding = embedding[:384]
        
        # Normalize
        embedding = embedding.astype(np.float32)
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
        
        return embedding
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            dot_product = np.dot(a, b)
            norm_a = np.linalg.norm(a)
            norm_b = np.linalg.norm(b)
            
            if norm_a == 0 or norm_b == 0:
                return 0.0
            
            return dot_product / (norm_a * norm_b)
            
        except Exception as e:
            logger.error(f"Failed to calculate cosine similarity: {e}")
            return 0.0
    
    def _matches_filters(self, metadata: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if document metadata matches filters"""
        try:
            for key, value in filters.items():
                if key not in metadata:
                    return False
                
                if isinstance(value, list):
                    if metadata[key] not in value:
                        return False
                else:
                    if metadata[key] != value:
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to check filters: {e}")
            return False
    
    def get_document_count(self) -> int:
        """Get total number of documents"""
        return len(self.documents)
    
    def clear_documents(self) -> None:
        """Clear all documents"""
        self.documents = []
        logger.info("Cleared all documents from vector store")
    
    def export_documents(self, file_path: str) -> None:
        """Export documents to JSON file"""
        try:
            data = []
            for doc in self.documents:
                data.append({
                    'id': doc.id,
                    'content': doc.content,
                    'metadata': doc.metadata,
                    'embedding': doc.embedding.tolist() if doc.embedding is not None else None
                })
            
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Exported {len(data)} documents to {file_path}")
            
        except Exception as e:
            logger.error(f"Failed to export documents: {e}")
    
    def import_documents(self, file_path: str) -> bool:
        """Import documents from JSON file"""
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            documents = []
            for item in data:
                doc = VectorDocument(
                    id=item['id'],
                    content=item['content'],
                    metadata=item['metadata'],
                    embedding=np.array(item['embedding']) if item['embedding'] else None
                )
                documents.append(doc)
            
            self.documents = documents
            logger.info(f"Imported {len(documents)} documents from {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to import documents: {e}")
            return False

class InMemoryVectorStore:
    """Simple in-memory vector store for development/testing"""
    
    def __init__(self, embedding_model=None):
        self.embedding_model = embedding_model
        self.documents = []
    
    def add_documents(self, documents: List[VectorDocument]) -> bool:
        """Add documents to vector store"""
        try:
            for doc in documents:
                if doc.embedding is None and self.embedding_model:
                    doc.embedding = self._generate_embedding(doc.content)
            
            self.documents.extend(documents)
            return True
            
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            return False
    
    def search_similar(
        self, 
        query: str, 
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[VectorDocument, float]]:
        """Search for similar documents"""
        try:
            query_embedding = self._generate_embedding(query)
            
            similarities = []
            for doc in self.documents:
                if filters and not self._matches_filters(doc.metadata, filters):
                    continue
                
                if doc.embedding is not None:
                    similarity = self._cosine_similarity(query_embedding, doc.embedding)
                    similarities.append((doc, similarity))
            
            similarities.sort(key=lambda x: x[1], reverse=True)
            return similarities[:top_k]
            
        except Exception as e:
            logger.error(f"Failed to search similar documents: {e}")
            return []
    
    def _generate_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for text"""
        if self.embedding_model and hasattr(self.embedding_model, 'encode'):
            return self.embedding_model.encode(text)
        else:
            # Simple hash-based embedding
            import hashlib
            hash_obj = hashlib.md5(text.encode())
            hash_bytes = hash_obj.digest()
            embedding = np.frombuffer(hash_bytes, dtype=np.uint8)
            if len(embedding) < 384:
                embedding = np.pad(embedding, (0, 384 - len(embedding)), mode='constant')
            else:
                embedding = embedding[:384]
            embedding = embedding.astype(np.float32)
            norm = np.linalg.norm(embedding)
            if norm > 0:
                embedding = embedding / norm
            return embedding
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity"""
        try:
            dot_product = np.dot(a, b)
            norm_a = np.linalg.norm(a)
            norm_b = np.linalg.norm(b)
            if norm_a == 0 or norm_b == 0:
                return 0.0
            return dot_product / (norm_a * norm_b)
        except:
            return 0.0
    
    def _matches_filters(self, metadata: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if document matches filters"""
        for key, value in filters.items():
            if key not in metadata:
                return False
            if isinstance(value, list):
                if metadata[key] not in value:
                    return False
            else:
                if metadata[key] != value:
                    return False
        return True

def create_vector_store(
    project_id: str = None,
    use_google_cloud: bool = True,
    store_type: str = "in_memory",
    **kwargs
) -> GoogleCloudVectorStore:
    """Create vector store instance"""
    if store_type == "google_cloud" and project_id:
        return GoogleCloudVectorStore(project_id=project_id, **kwargs)
    elif use_google_cloud and project_id:
        return GoogleCloudVectorStore(project_id=project_id, **kwargs)
    else:
        # Fallback to in-memory store
        return InMemoryVectorStore()

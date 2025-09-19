"""
Setup script for Context Enhancement features
Initializes the knowledge base and vector store for the healthcare text-to-SQL system
"""

import os
import sys
import json
import logging
from typing import Dict, Any

# Add the production directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag.context_builder import build_context_knowledge_base
from rag.vector_store import create_vector_store
from core.database import create_database_manager
from config.config_rag import get_rag_config, RAGConfig
from config_manager import create_config_manager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup_context_enhancement(
    config: RAGConfig = None,
    schema_path: str = None,
    google_cloud_project_id: str = None,
    export_path: str = None
):
    """Setup context enhancement components"""
    
    print("🚀 Setting up Context Enhancement for Healthcare Text-to-SQL")
    print("=" * 70)
    print()
    
    # Use provided config or get global config
    if config is None:
        config = get_rag_config()
    
    # Override with provided parameters
    if schema_path:
        config.context.schema_path = schema_path
    if google_cloud_project_id:
        config.vector_store.google_cloud_project_id = google_cloud_project_id
        config.vector_store.store_type = "google_cloud"
    if export_path:
        config.context.export_path = export_path
    
    # Step 1: Initialize database connection
    print("📊 Step 1: Initializing database connection...")
    try:
        db_manager = create_database_manager()
        if not db_manager.initialize():
            raise Exception("Failed to initialize database connection")
        print("✅ Database connection established")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("   Continuing without data context...")
        db_manager = None
    
    # Step 2: Build context knowledge base
    print("\n📚 Step 2: Building context knowledge base...")
    try:
        context_kb = build_context_knowledge_base(config.context.schema_path, db_manager)
        print(f"✅ Built knowledge base with {len(context_kb.get_all_documents())} documents")
        
        # Show document breakdown
        schema_docs = context_kb.get_documents_by_type('schema')
        data_docs = context_kb.get_documents_by_type('data')
        example_docs = context_kb.get_documents_by_type('example')
        glossary_docs = context_kb.get_documents_by_type('glossary')
        
        print(f"   - Schema documents: {len(schema_docs)}")
        print(f"   - Data documents: {len(data_docs)}")
        print(f"   - Example documents: {len(example_docs)}")
        print(f"   - Glossary documents: {len(glossary_docs)}")
        
    except Exception as e:
        print(f"❌ Knowledge base build failed: {e}")
        return False
    
    # Step 3: Create vector store
    print("\n🔍 Step 3: Creating vector store...")
    try:
        vector_store_config = config.get_vector_store_config()
        vector_store = create_vector_store(**vector_store_config)
        print(f"✅ Vector store created")
        print(f"   - Store type: {config.vector_store.store_type.value}")
        print(f"   - Google Cloud: {'Enabled' if config.vector_store.google_cloud_project_id else 'Disabled'}")
        print(f"   - Project ID: {config.vector_store.google_cloud_project_id or 'Using in-memory store'}")
        
    except Exception as e:
        print(f"❌ Vector store creation failed: {e}")
        return False
    
    # Step 4: Index documents
    print("\n📝 Step 4: Indexing documents...")
    try:
        # Convert context documents to vector documents
        vector_docs = []
        for doc in context_kb.get_all_documents():
            vector_doc = {
                'id': f"{doc.doc_type}_{doc.table_name or 'global'}_{doc.column_name or 'overview'}",
                'content': doc.content,
                'metadata': doc.metadata
            }
            vector_docs.append(vector_doc)
        
        # Add documents to vector store
        if vector_docs:
            success = vector_store.add_documents(vector_docs)
            if success:
                print(f"✅ Indexed {len(vector_docs)} documents")
            else:
                print("❌ Failed to index documents")
                return False
        else:
            print("⚠️  No documents to index")
            
    except Exception as e:
        print(f"❌ Document indexing failed: {e}")
        return False
    
    # Step 5: Export context data
    print("\n💾 Step 5: Exporting context data...")
    try:
        os.makedirs(export_path, exist_ok=True)
        
        # Export knowledge base
        kb_export_path = os.path.join(export_path, "knowledge_base.json")
        context_kb.export_to_json(kb_export_path)
        print(f"✅ Exported knowledge base to {kb_export_path}")
        
        # Export vector store
        vector_export_path = os.path.join(export_path, "vector_store.json")
        vector_store.export_documents(vector_export_path)
        print(f"✅ Exported vector store to {vector_export_path}")
        
        # Export configuration
        config = {
            'schema_path': schema_path,
            'google_cloud_project_id': google_cloud_project_id,
            'document_count': len(vector_docs),
            'export_path': export_path
        }
        config_path = os.path.join(export_path, "config.json")
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"✅ Exported configuration to {config_path}")
        
    except Exception as e:
        print(f"❌ Export failed: {e}")
        return False
    
    # Step 6: Test the setup
    print("\n🧪 Step 6: Testing setup...")
    try:
        from core.context_retriever import create_context_retriever
        from core.value_lookup import create_value_lookup_engine
        from core.context_enhancer import create_context_enhancer
        
        # Test context retriever
        context_retriever = create_context_retriever(vector_store)
        test_results = context_retriever.search_similar("practice performance", top_k=3)
        print(f"✅ Context retriever test: Found {len(test_results)} similar documents")
        
        # Test value lookup
        value_lookup = create_value_lookup_engine(db_manager)
        print("✅ Value lookup engine initialized")
        
        # Test context enhancer
        context_enhancer = create_context_enhancer(context_retriever, value_lookup, context_kb)
        test_enhanced = context_enhancer.enhance_question("Show me practice data")
        print(f"✅ Context enhancer test: Confidence score {test_enhanced.confidence_score:.2f}")
        
    except Exception as e:
        print(f"❌ Setup test failed: {e}")
        return False
    
    print("\n🎉 Context Enhancement Setup Complete!")
    print("=" * 70)
    print()
    print("Next steps:")
    print("1. Run the enhanced demo: python demo_enhanced.py")
    print("2. Test individual queries: python agents/enhanced_production_sql_agent.py --question 'Your question here'")
    print("3. View context analysis: python demo_enhanced.py --context-only")
    print()
    
    return True

def main():
    """Main setup function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Setup Context Enhancement")
    parser.add_argument("--schema", default="config/schema/healthcare_schema.yaml", help="Path to schema file")
    parser.add_argument("--project-id", help="Google Cloud project ID")
    parser.add_argument("--export-path", default="context_data", help="Path to export context data")
    args = parser.parse_args()
    
    # Get Google Cloud project ID from environment or argument
    google_cloud_project_id = args.project_id or os.environ.get("GOOGLE_CLOUD_PROJECT_ID")
    
    success = setup_context_enhancement(
        schema_path=args.schema,
        google_cloud_project_id=google_cloud_project_id,
        export_path=args.export_path
    )
    
    if success:
        print("✅ Setup completed successfully!")
        sys.exit(0)
    else:
        print("❌ Setup failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()

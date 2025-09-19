#!/usr/bin/env python3
"""
Simplified RAG System Test (Without Cosmos DB)
"""

import os
import sys
import logging
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def test_google_cloud_credentials():
    """Test Google Cloud credentials"""
    logger.info("🔧 Testing Google Cloud Credentials")
    logger.info("=" * 50)
    
    # Check environment variables
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT_ID")
    location = os.environ.get("LOCATION")
    data_store_id = os.environ.get("DATA_STORE_ID")
    search_engine_id = os.environ.get("SEARCH_ENGINE_ID")
    
    logger.info(f"Project ID: {project_id}")
    logger.info(f"Location: {location}")
    logger.info(f"Data Store ID: {data_store_id}")
    logger.info(f"Search Engine ID: {search_engine_id}")
    
    if all([project_id, location, data_store_id, search_engine_id]):
        logger.info("✅ All Google Cloud credentials are set!")
        return True
    else:
        logger.error("❌ Missing Google Cloud credentials!")
        return False

def test_vector_store_creation():
    """Test vector store creation"""
    logger.info("\n🔍 Testing Vector Store Creation")
    logger.info("=" * 50)
    
    try:
        from rag.vector_store import create_vector_store
        
        logger.info("Creating Google Cloud vector store...")
        vector_store = create_vector_store(
            project_id=os.environ.get("GOOGLE_CLOUD_PROJECT_ID"),
            location=os.environ.get("LOCATION", "global"),
            data_store_id=os.environ.get("DATA_STORE_ID"),
            search_engine_id=os.environ.get("SEARCH_ENGINE_ID"),
            store_type="google_cloud"
        )
        
        logger.info(f"✅ Vector store created: {type(vector_store).__name__}")
        logger.info(f"   Project ID: {vector_store.project_id}")
        logger.info(f"   Location: {vector_store.location}")
        logger.info(f"   Data Store ID: {vector_store.data_store_id}")
        logger.info(f"   Search Engine ID: {vector_store.search_engine_id}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Failed to create vector store: {e}")
        return False

def test_context_builder():
    """Test context builder"""
    logger.info("\n🏗️ Testing Context Builder")
    logger.info("=" * 50)
    
    try:
        from rag.context_builder import build_context_knowledge_base
        
        logger.info("Building context knowledge base...")
        schema_path = "config/schema/healthcare_schema.yaml"
        context_kb = build_context_knowledge_base(schema_path)
        
        logger.info(f"✅ Context knowledge base created: {type(context_kb).__name__}")
        logger.info(f"   Schema loaded: {hasattr(context_kb, 'schema')}")
        
        if hasattr(context_kb, 'schema'):
            tables = context_kb.schema.get('tables', {})
            logger.info(f"   Tables available: {list(tables.keys())}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Failed to create context builder: {e}")
        return False

def test_value_lookup():
    """Test value lookup engine"""
    logger.info("\n🔍 Testing Value Lookup Engine")
    logger.info("=" * 50)
    
    try:
        from core.value_lookup import create_value_lookup_engine
        
        logger.info("Creating value lookup engine...")
        lookup_engine = create_value_lookup_engine()
        
        logger.info(f"✅ Value lookup engine created: {type(lookup_engine).__name__}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Failed to create value lookup engine: {e}")
        return False

def test_context_enhancer():
    """Test context enhancer"""
    logger.info("\n🧠 Testing Context Enhancer")
    logger.info("=" * 50)
    
    try:
        from core.context_enhancer import create_context_enhancer
        
        logger.info("Creating context enhancer...")
        enhancer = create_context_enhancer()
        
        logger.info(f"✅ Context enhancer created: {type(enhancer).__name__}")
        
        return True
    except Exception as e:
        logger.error(f"❌ Failed to create context enhancer: {e}")
        return False

def main():
    """Run simplified RAG tests"""
    logger.info("🚀 Starting Simplified RAG System Tests")
    logger.info("=" * 60)
    
    tests = [
        ("Google Cloud Credentials", test_google_cloud_credentials),
        ("Vector Store Creation", test_vector_store_creation),
        ("Context Builder", test_context_builder),
        ("Value Lookup Engine", test_value_lookup),
        ("Context Enhancer", test_context_enhancer)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*20} {test_name} {'='*20}")
        try:
            results[test_name] = test_func()
        except Exception as e:
            logger.error(f"Test '{test_name}' failed with exception: {e}")
            results[test_name] = False
    
    # Summary
    logger.info("\n📊 Test Results Summary")
    logger.info("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{test_name}: {status}")
        if result:
            passed += 1
    
    logger.info(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All RAG system tests passed!")
        return True
    else:
        logger.error(f"❌ {total - passed} tests failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

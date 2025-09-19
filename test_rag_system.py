#!/usr/bin/env python3
"""
Test RAG System with Comprehensive Logging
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
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('rag_test.log')
    ]
)

logger = logging.getLogger(__name__)

def test_environment_variables():
    """Test environment variable loading"""
    logger.info("🔧 Testing Environment Variables")
    logger.info("=" * 50)
    
    # Google Cloud variables
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT_ID")
    location = os.environ.get("LOCATION")
    data_store_id = os.environ.get("DATA_STORE_ID")
    search_engine_id = os.environ.get("SEARCH_ENGINE_ID")
    
    logger.info(f"GOOGLE_CLOUD_PROJECT_ID: {project_id}")
    logger.info(f"LOCATION: {location}")
    logger.info(f"DATA_STORE_ID: {data_store_id}")
    logger.info(f"SEARCH_ENGINE_ID: {search_engine_id}")
    
    # Cosmos DB variables
    cosmos_connection = os.environ.get("COSMOS_DB_CONNECTION_STRING")
    cosmos_db_name = os.environ.get("COSMOS_DB_DATABASE_NAME")
    
    logger.info(f"COSMOS_DB_CONNECTION_STRING: {'Set' if cosmos_connection else 'Not set'}")
    logger.info(f"COSMOS_DB_DATABASE_NAME: {cosmos_db_name}")
    
    return all([project_id, location, data_store_id, search_engine_id])

def test_config_loading():
    """Test RAG configuration loading"""
    logger.info("\n📋 Testing RAG Configuration Loading")
    logger.info("=" * 50)
    
    try:
        from config.config_rag import get_rag_config
        config = get_rag_config()
        
        logger.info(f"Vector Store Type: {config.vector_store.store_type}")
        logger.info(f"Google Cloud Project ID: {config.vector_store.google_cloud_project_id}")
        logger.info(f"Google Cloud Location: {config.vector_store.google_cloud_location}")
        logger.info(f"Data Store ID: {config.vector_store.data_store_id}")
        logger.info(f"Search Engine ID: {config.vector_store.search_engine_id}")
        logger.info(f"Store Type: {config.vector_store.store_type}")
        
        return True
    except Exception as e:
        logger.error(f"Failed to load RAG configuration: {e}")
        return False

def test_vector_store_initialization():
    """Test vector store initialization"""
    logger.info("\n🔍 Testing Vector Store Initialization")
    logger.info("=" * 50)
    
    try:
        from rag.vector_store import create_vector_store
        
        # Test Google Cloud vector store creation
        logger.info("Creating Google Cloud vector store...")
        vector_store = create_vector_store(
            project_id=os.environ.get("GOOGLE_CLOUD_PROJECT_ID"),
            location=os.environ.get("LOCATION", "global"),
            data_store_id=os.environ.get("DATA_STORE_ID"),
            search_engine_id=os.environ.get("SEARCH_ENGINE_ID"),
            store_type="google_cloud"
        )
        
        logger.info(f"Vector store created successfully: {type(vector_store).__name__}")
        logger.info(f"Project ID: {vector_store.project_id}")
        logger.info(f"Location: {vector_store.location}")
        logger.info(f"Data Store ID: {vector_store.data_store_id}")
        logger.info(f"Search Engine ID: {vector_store.search_engine_id}")
        
        return True
    except Exception as e:
        logger.error(f"Failed to initialize vector store: {e}")
        logger.error(f"Error type: {type(e).__name__}")
        return False

def test_context_builder():
    """Test context builder initialization"""
    logger.info("\n🏗️ Testing Context Builder")
    logger.info("=" * 50)
    
    try:
        from rag.context_builder import build_context_knowledge_base
        
        logger.info("Building context knowledge base...")
        schema_path = "config/schema/healthcare_schema.yaml"
        context_kb = build_context_knowledge_base(schema_path)
        
        logger.info(f"Context knowledge base created: {type(context_kb).__name__}")
        logger.info(f"Schema loaded: {hasattr(context_kb, 'schema')}")
        
        return True
    except Exception as e:
        logger.error(f"Failed to initialize context builder: {e}")
        logger.error(f"Error type: {type(e).__name__}")
        return False

def test_enhanced_agent():
    """Test enhanced agent with RAG"""
    logger.info("\n🤖 Testing Enhanced Agent with RAG")
    logger.info("=" * 50)
    
    try:
        from agent.enhanced_production_sql_agent import EnhancedProductionSQLAgent
        
        logger.info("Initializing enhanced agent...")
        agent = EnhancedProductionSQLAgent()
        
        logger.info("Enhanced agent initialized successfully")
        logger.info(f"Agent type: {type(agent).__name__}")
        
        # Test a simple query
        test_question = "Show all ADACO practices for 2024"
        logger.info(f"Testing with question: {test_question}")
        
        start_time = time.time()
        result = agent.execute_query(test_question)
        end_time = time.time()
        
        logger.info(f"Query executed in {end_time - start_time:.3f}s")
        logger.info(f"Success: {result.success}")
        logger.info(f"Rows returned: {result.rows_returned}")
        
        if result.success:
            logger.info("✅ Enhanced agent with RAG working correctly!")
        else:
            logger.error(f"❌ Query failed: {result.error}")
        
        return result.success
    except Exception as e:
        logger.error(f"Failed to test enhanced agent: {e}")
        logger.error(f"Error type: {type(e).__name__}")
        return False

def main():
    """Run all RAG system tests"""
    logger.info("🚀 Starting RAG System Tests")
    logger.info("=" * 60)
    
    tests = [
        ("Environment Variables", test_environment_variables),
        ("RAG Configuration", test_config_loading),
        ("Vector Store Initialization", test_vector_store_initialization),
        ("Context Builder", test_context_builder),
        ("Enhanced Agent", test_enhanced_agent)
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

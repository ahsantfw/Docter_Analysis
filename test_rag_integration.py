#!/usr/bin/env python3
"""
Complete RAG Integration Test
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

def test_complete_rag_system():
    """Test complete RAG system integration"""
    logger.info("🧠 Testing Complete RAG System Integration")
    logger.info("=" * 60)
    
    try:
        # 1. Create vector store
        logger.info("1. Creating Google Cloud vector store...")
        from rag.vector_store import create_vector_store
        
        vector_store = create_vector_store(
            project_id=os.environ.get("GOOGLE_CLOUD_PROJECT_ID"),
            location=os.environ.get("LOCATION", "global"),
            data_store_id=os.environ.get("DATA_STORE_ID"),
            search_engine_id=os.environ.get("SEARCH_ENGINE_ID"),
            store_type="google_cloud"
        )
        logger.info("   ✅ Vector store created")
        
        # 2. Create context knowledge base
        logger.info("2. Creating context knowledge base...")
        from rag.context_builder import build_context_knowledge_base
        
        schema_path = "config/schema/healthcare_schema.yaml"
        context_kb = build_context_knowledge_base(schema_path)
        logger.info("   ✅ Context knowledge base created")
        
        # 3. Create value lookup engine
        logger.info("3. Creating value lookup engine...")
        from core.value_lookup import create_value_lookup_engine
        
        value_lookup = create_value_lookup_engine()
        logger.info("   ✅ Value lookup engine created")
        
        # 4. Create context retriever
        logger.info("4. Creating context retriever...")
        from core.context_retriever import create_context_retriever
        
        context_retriever = create_context_retriever(vector_store)
        logger.info("   ✅ Context retriever created")
        
        # 5. Create context enhancer
        logger.info("5. Creating context enhancer...")
        from core.context_enhancer import create_context_enhancer
        
        context_enhancer = create_context_enhancer(
            context_retriever=context_retriever,
            value_lookup=value_lookup,
            schema_kb=context_kb
        )
        logger.info("   ✅ Context enhancer created")
        
        # 6. Test context enhancement
        logger.info("6. Testing context enhancement...")
        test_question = "Show all ADACO practices for 2024"
        
        start_time = time.time()
        enhanced_result = context_enhancer.enhance_question(test_question)
        end_time = time.time()
        
        logger.info(f"   Original question: {test_question}")
        logger.info(f"   Enhanced question: {enhanced_result.enhanced_question}")
        logger.info(f"   Enhancement time: {end_time - start_time:.3f}s")
        logger.info("   ✅ Context enhancement working")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ RAG system integration failed: {e}")
        logger.error(f"   Error type: {type(e).__name__}")
        return False

def test_rag_with_sample_questions():
    """Test RAG with sample questions"""
    logger.info("\n🔍 Testing RAG with Sample Questions")
    logger.info("=" * 60)
    
    sample_questions = [
        "Show all ADACO practices for 2024",
        "What are the QTR3 values for POPULATION HEALTH metrics?",
        "Show practices with highest AVG values",
        "What are the different ACOs in the data?",
        "Show all practices in NJPACO with their QTR1 values"
    ]
    
    try:
        # Create RAG components
        from rag.vector_store import create_vector_store
        from rag.context_builder import build_context_knowledge_base
        from core.value_lookup import create_value_lookup_engine
        from core.context_retriever import create_context_retriever
        from core.context_enhancer import create_context_enhancer
        
        vector_store = create_vector_store(
            project_id=os.environ.get("GOOGLE_CLOUD_PROJECT_ID"),
            location=os.environ.get("LOCATION", "global"),
            data_store_id=os.environ.get("DATA_STORE_ID"),
            search_engine_id=os.environ.get("SEARCH_ENGINE_ID"),
            store_type="google_cloud"
        )
        
        context_kb = build_context_knowledge_base("config/schema/healthcare_schema.yaml")
        value_lookup = create_value_lookup_engine()
        context_retriever = create_context_retriever(vector_store)
        context_enhancer = create_context_enhancer(
            context_retriever=context_retriever,
            value_lookup=value_lookup,
            schema_kb=context_kb
        )
        
        # Test each question
        for i, question in enumerate(sample_questions, 1):
            logger.info(f"\nQuestion {i}: {question}")
            
            start_time = time.time()
            enhanced_result = context_enhancer.enhance_question(question)
            end_time = time.time()
            
            logger.info(f"   Enhanced: {enhanced_result.enhanced_question}")
            logger.info(f"   Time: {end_time - start_time:.3f}s")
            logger.info("   ✅ Enhanced successfully")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ RAG testing failed: {e}")
        return False

def main():
    """Run complete RAG integration tests"""
    logger.info("🚀 Starting Complete RAG Integration Tests")
    logger.info("=" * 70)
    
    tests = [
        ("Complete RAG System", test_complete_rag_system),
        ("RAG with Sample Questions", test_rag_with_sample_questions)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*25} {test_name} {'='*25}")
        try:
            results[test_name] = test_func()
        except Exception as e:
            logger.error(f"Test '{test_name}' failed with exception: {e}")
            results[test_name] = False
    
    # Summary
    logger.info("\n📊 Test Results Summary")
    logger.info("=" * 70)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{test_name}: {status}")
        if result:
            passed += 1
    
    logger.info(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All RAG integration tests passed!")
        logger.info("🚀 RAG system is ready for production!")
        return True
    else:
        logger.error(f"❌ {total - passed} tests failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

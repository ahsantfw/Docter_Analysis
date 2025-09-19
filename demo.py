#!/usr/bin/env python3
"""
Production Demo Script for Healthcare Text-to-SQL System
Demonstrates all tables: BSA, CareTracker, Gains & Losses, SuperDoc App
"""

import os
import time
import sys
from typing import List, Dict, Any

# Add production directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agent.production_sql_agent import ProductionSQLAgent, QueryResult

# Demo questions for each table
DEMO_QUESTIONS = {
    "BSA Metrics": [
        "Show all ADACO practices for 2024",
        "What are the QTR3 values for POPULATION HEALTH metrics?",
        "Show practices with highest AVG values for 2024",
        "What are the different ACOs in the data?",
        "Show all practices in NJPACO with their QTR1 values"
    ],
    "CareTracker": [
        "Show all active patients for practice 200183986",
        "Find patients with high risk scores above 80",
        "Show care plans for chronic condition patients",
        "List patients with upcoming appointments this month",
        "Show patients by care team assignment"
    ],
    "Gains & Losses": [
        "Show revenue trends for 2024",
        "Find practices with highest profit margins",
        "Compare costs across different practices",
        "Show quarterly performance summary",
        "Identify practices with negative net gains"
    ],
    "SuperDoc App": [
        "Show most used features by practice",
        "Find users with highest satisfaction scores",
        "Show usage patterns by role",
        "Identify features with low success rates",
        "Show average session duration by practice"
    ]
}

def run_production_demo():
    """Run comprehensive production demo"""
    print("🚀 Healthcare Text-to-SQL Production Demo")
    print("=" * 60)
    print("📊 Testing all healthcare tables with real queries")
    print(f"⏱️  Started at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    try:
        # Initialize agent
        print("🔧 Initializing production SQL agent...")
        agent = ProductionSQLAgent()
        
        # Test connection
        if not agent.test_connection():
            print("❌ Database connection failed!")
            return
        
        print("✅ Agent initialized successfully")
        
        # Show schema once
        agent.display_schema()
        
        # Run demo for each table
        total_questions = sum(len(questions) for questions in DEMO_QUESTIONS.values())
        current_question = 0
        successful_queries = 0
        total_time = 0
        
        for table_name, questions in DEMO_QUESTIONS.items():
            print(f"📋 Testing {table_name} Table")
            print("-" * 40)
            
            for question in questions:
                current_question += 1
                print(f"🔍 Question {current_question}/{total_questions}: {question}")
                
                try:
                    start_time = time.time()
                    result = agent.execute_query(question)
                    end_time = time.time()
                    
                    query_time = end_time - start_time
                    total_time += query_time
                    
                    if result.success:
                        successful_queries += 1
                        print(f"   ✅ Success! Time: {query_time:.2f}s | Rows: {result.rows_returned}")
                        if result.cache_hit:
                            print("   💾 Cache hit!")
                    else:
                        print(f"   ❌ Failed: {result.error}")
                    
                    print()
                    
                except Exception as e:
                    print(f"   ❌ Error: {e}")
                    print()
        
        # Demo summary
        print("🎯 Production Demo Summary")
        print("=" * 60)
        print(f"✅ Successful queries: {successful_queries}/{total_questions}")
        print(f"⏱️  Total time: {total_time:.2f}s")
        print(f"📊 Average time per query: {total_time/total_questions:.2f}s")
        print(f"🏁 Completed at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Show cache stats
        cache_stats = agent.get_cache_stats()
        print(f"\n💾 Cache Statistics:")
        print(f"   Query cache entries: {cache_stats['query_cache']['total_entries']}")
        print(f"   Cache hit rate: {cache_stats['query_cache']['hit_rate']}%")
        
        # Show error stats
        error_stats = agent.get_error_stats()
        print(f"\n📈 Error Statistics:")
        print(f"   Total errors: {error_stats['total_errors']}")
        
        if successful_queries == total_questions:
            print("\n🎉 All queries successful! Production demo completed successfully!")
        else:
            print(f"\n⚠️  {total_questions - successful_queries} queries failed.")
        
    except Exception as e:
        print(f"❌ Demo failed to initialize: {e}")

def run_single_table_demo(table_name: str):
    """Run demo for a specific table"""
    print(f"🚀 {table_name} Table Demo")
    print("=" * 40)
    
    try:
        agent = ProductionSQLAgent()
        
        if not agent.test_connection():
            print("❌ Database connection failed!")
            return
        
        questions = DEMO_QUESTIONS.get(table_name, [])
        if not questions:
            print(f"❌ No demo questions found for {table_name}")
            return
        
        for i, question in enumerate(questions, 1):
            print(f"🔍 Question {i}/{len(questions)}: {question}")
            
            try:
                result = agent.execute_query(question)
                
                if result.success:
                    print(f"✅ Success! Time: {result.total_time:.2f}s")
                    print(f"📈 SQL: {result.sql}")
                    print(f"📊 Rows: {result.rows_returned}")
                else:
                    print(f"❌ Failed: {result.error}")
                
                print()
                
            except Exception as e:
                print(f"❌ Error: {e}")
                print()
    
    except Exception as e:
        print(f"❌ Demo failed: {e}")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Production Demo Script")
    parser.add_argument("--table", "-t", help="Run demo for specific table only")
    parser.add_argument("--list", "-l", action="store_true", help="List available tables")
    args = parser.parse_args()
    
    if args.list:
        print("Available tables:")
        for table_name in DEMO_QUESTIONS.keys():
            print(f"  - {table_name}")
        return
    
    if args.table:
        run_single_table_demo(args.table)
    else:
        run_production_demo()

if __name__ == "__main__":
    main()

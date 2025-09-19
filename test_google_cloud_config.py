#!/usr/bin/env python3
"""
Test Google Cloud Configuration
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_google_cloud_config():
    """Test Google Cloud configuration"""
    print("🔧 Testing Google Cloud Configuration")
    print("=" * 50)
    
    # Check environment variables
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT_ID")
    location = os.environ.get("LOCATION")
    data_store_id = os.environ.get("DATA_STORE_ID")
    search_engine_id = os.environ.get("SEARCH_ENGINE_ID")
    
    print(f"✅ Project ID: {project_id}")
    print(f"✅ Location: {location}")
    print(f"✅ Data Store ID: {data_store_id}")
    print(f"✅ Search Engine ID: {search_engine_id}")
    
    # Check if all required variables are set
    required_vars = [project_id, location, data_store_id, search_engine_id]
    if all(required_vars):
        print("\n🎉 All Google Cloud configuration variables are set!")
        return True
    else:
        print("\n❌ Some Google Cloud configuration variables are missing!")
        return False

if __name__ == "__main__":
    success = test_google_cloud_config()
    sys.exit(0 if success else 1)

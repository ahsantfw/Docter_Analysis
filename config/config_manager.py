"""
Configuration Manager for RAG System
Provides utilities for managing and updating RAG configuration
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path

from config.config_rag import RAGConfig, get_rag_config, update_rag_config

logger = logging.getLogger(__name__)

class ConfigManager:
    """Manages RAG configuration with file persistence and environment updates"""
    
    def __init__(self, config_file: str = "rag_config.json"):
        self.config_file = config_file
        self.config = get_rag_config()
        self._load_config_from_file()
    
    def _load_config_from_file(self) -> None:
        """Load configuration from file if it exists"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config_dict = json.load(f)
                self._update_config_from_dict(config_dict)
                logger.info(f"Loaded configuration from {self.config_file}")
            except Exception as e:
                logger.warning(f"Failed to load config from file: {e}")
    
    def _update_config_from_dict(self, config_dict: Dict[str, Any]) -> None:
        """Update configuration from dictionary"""
        try:
            # Update database config
            if 'database' in config_dict:
                for key, value in config_dict['database'].items():
                    if hasattr(self.config.database, key):
                        setattr(self.config.database, key, value)
            
            # Update LLM config
            if 'llm' in config_dict:
                for key, value in config_dict['llm'].items():
                    if hasattr(self.config.llm, key):
                        setattr(self.config.llm, key, value)
            
            # Update vector store config
            if 'vector_store' in config_dict:
                for key, value in config_dict['vector_store'].items():
                    if hasattr(self.config.vector_store, key):
                        setattr(self.config.vector_store, key, value)
            
            # Update embedding config
            if 'embedding' in config_dict:
                for key, value in config_dict['embedding'].items():
                    if hasattr(self.config.embedding, key):
                        setattr(self.config.embedding, key, value)
            
            # Update context config
            if 'context' in config_dict:
                for key, value in config_dict['context'].items():
                    if hasattr(self.config.context, key):
                        setattr(self.config.context, key, value)
            
            # Update value lookup config
            if 'value_lookup' in config_dict:
                for key, value in config_dict['value_lookup'].items():
                    if hasattr(self.config.value_lookup, key):
                        setattr(self.config.value_lookup, key, value)
            
            # Update security config
            if 'security' in config_dict:
                for key, value in config_dict['security'].items():
                    if hasattr(self.config.security, key):
                        setattr(self.config.security, key, value)
            
            # Update performance config
            if 'performance' in config_dict:
                for key, value in config_dict['performance'].items():
                    if hasattr(self.config.performance, key):
                        setattr(self.config.performance, key, value)
            
            # Update logging config
            if 'logging' in config_dict:
                for key, value in config_dict['logging'].items():
                    if hasattr(self.config.logging, key):
                        setattr(self.config.logging, key, value)
            
            # Update prompts
            if 'prompts' in config_dict:
                for key, value in config_dict['prompts'].items():
                    if hasattr(self.config.prompts, key):
                        setattr(self.config.prompts, key, value)
            
            # Update system settings
            if 'system' in config_dict:
                for key, value in config_dict['system'].items():
                    if hasattr(self.config, key):
                        setattr(self.config, key, value)
                        
        except Exception as e:
            logger.error(f"Failed to update config from dictionary: {e}")
    
    def save_config(self, file_path: Optional[str] = None) -> None:
        """Save current configuration to file"""
        try:
            save_path = file_path or self.config_file
            with open(save_path, 'w') as f:
                json.dump(self.config.to_dict(), f, indent=2)
            logger.info(f"Configuration saved to {save_path}")
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
    
    def update_from_env(self) -> None:
        """Update configuration from environment variables"""
        self.config.update_from_env()
        logger.info("Configuration updated from environment variables")
    
    def get_config(self) -> RAGConfig:
        """Get current configuration"""
        return self.config
    
    def update_config(self, **kwargs) -> None:
        """Update configuration with new values"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
            else:
                logger.warning(f"Unknown configuration key: {key}")
    
    def reset_to_defaults(self) -> None:
        """Reset configuration to defaults"""
        self.config = RAGConfig()
        logger.info("Configuration reset to defaults")
    
    def validate_config(self) -> Dict[str, Any]:
        """Validate current configuration and return validation results"""
        validation_results = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        try:
            # Validate database config
            if not self.config.database.cosmos_connection_string and not self.config.database.cosmos_primary_key:
                validation_results['errors'].append("Database connection not configured")
                validation_results['valid'] = False
            
            # Validate LLM config
            if not self.config.llm.azure_endpoint and not self.config.llm.openai_api_key:
                validation_results['errors'].append("LLM API not configured")
                validation_results['valid'] = False
            
            # Validate vector store config
            if self.config.vector_store.store_type.value == "google_cloud" and not self.config.vector_store.google_cloud_project_id:
                validation_results['errors'].append("Google Cloud project ID required for Google Cloud vector store")
                validation_results['valid'] = False
            
            # Check for warnings
            if self.config.vector_store.store_type.value == "in_memory":
                validation_results['warnings'].append("Using in-memory vector store (not suitable for production)")
            
            if not self.config.enable_context_enhancement:
                validation_results['warnings'].append("Context enhancement is disabled")
            
        except Exception as e:
            validation_results['errors'].append(f"Validation failed: {e}")
            validation_results['valid'] = False
        
        return validation_results
    
    def create_env_template(self, file_path: str = ".env.template") -> None:
        """Create environment variables template file"""
        template_content = """# RAG System Environment Variables Template
# Copy this file to .env and fill in your actual values

# Database Configuration
COSMOS_DB_CONNECTION_STRING=your-cosmos-connection-string
COSMOS_DB_DATABASE_NAME=AM-Feeds
COSMOS_DB_ACCOUNT_NAME=your-cosmos-account
COSMOS_DB_PRIMARY_KEY=your-cosmos-primary-key
COSMOS_DB_ENDPOINT=https://your-account.documents.azure.com:443/

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-azure-openai-key
AZURE_OPENAI_API_VERSION=2024-02-15-preview
LLM_MODEL=gpt-4o-mini

# Google Cloud Configuration (Optional)
GOOGLE_CLOUD_PROJECT_ID=your-gcp-project-id
GOOGLE_APPLICATION_CREDENTIALS=path/to/credentials.json

# OpenAI Configuration (Fallback)
OPENAI_API_KEY=your-openai-key

# Vector Store Configuration (Optional)
PINECONE_API_KEY=your-pinecone-key
PINECONE_ENVIRONMENT=your-pinecone-environment
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=your-qdrant-key

# System Configuration
RAG_ENVIRONMENT=production
RAG_DEBUG_MODE=false
RAG_ENABLE_CONTEXT_ENHANCEMENT=true
"""
        
        try:
            with open(file_path, 'w') as f:
                f.write(template_content)
            logger.info(f"Environment template created at {file_path}")
        except Exception as e:
            logger.error(f"Failed to create environment template: {e}")
    
    def export_config(self, file_path: str) -> None:
        """Export configuration to file"""
        self.save_config(file_path)
    
    def import_config(self, file_path: str) -> None:
        """Import configuration from file"""
        try:
            with open(file_path, 'r') as f:
                config_dict = json.load(f)
            self._update_config_from_dict(config_dict)
            logger.info(f"Configuration imported from {file_path}")
        except Exception as e:
            logger.error(f"Failed to import configuration: {e}")
    
    def get_config_summary(self) -> Dict[str, Any]:
        """Get configuration summary for display"""
        return {
            'database_configured': bool(self.config.database.cosmos_connection_string or self.config.database.cosmos_primary_key),
            'llm_configured': bool(self.config.llm.azure_endpoint or self.config.llm.openai_api_key),
            'vector_store_type': self.config.vector_store.store_type.value,
            'google_cloud_configured': bool(self.config.vector_store.google_cloud_project_id),
            'context_enhancement_enabled': self.config.enable_context_enhancement,
            'environment': self.config.environment,
            'debug_mode': self.config.enable_debug_mode
        }

def create_config_manager(config_file: str = "rag_config.json") -> ConfigManager:
    """Create configuration manager instance"""
    return ConfigManager(config_file)

def main():
    """Main function for configuration management CLI"""
    import argparse
    
    parser = argparse.ArgumentParser(description="RAG Configuration Manager")
    parser.add_argument("--config-file", default="rag_config.json", help="Configuration file path")
    parser.add_argument("--action", choices=["show", "validate", "save", "load", "reset", "create-env-template"], 
                       default="show", help="Action to perform")
    parser.add_argument("--file", help="File path for load/save operations")
    
    args = parser.parse_args()
    
    # Create config manager
    config_manager = create_config_manager(args.config_file)
    
    if args.action == "show":
        # Show configuration summary
        summary = config_manager.get_config_summary()
        print("RAG Configuration Summary:")
        print("=" * 40)
        for key, value in summary.items():
            print(f"{key}: {value}")
    
    elif args.action == "validate":
        # Validate configuration
        validation = config_manager.validate_config()
        print("Configuration Validation:")
        print("=" * 40)
        print(f"Valid: {validation['valid']}")
        
        if validation['errors']:
            print("\nErrors:")
            for error in validation['errors']:
                print(f"  - {error}")
        
        if validation['warnings']:
            print("\nWarnings:")
            for warning in validation['warnings']:
                print(f"  - {warning}")
    
    elif args.action == "save":
        # Save configuration
        file_path = args.file or args.config_file
        config_manager.save_config(file_path)
        print(f"Configuration saved to {file_path}")
    
    elif args.action == "load":
        # Load configuration
        if not args.file:
            print("Error: --file required for load action")
            return
        config_manager.import_config(args.file)
        print(f"Configuration loaded from {args.file}")
    
    elif args.action == "reset":
        # Reset configuration
        config_manager.reset_to_defaults()
        print("Configuration reset to defaults")
    
    elif args.action == "create-env-template":
        # Create environment template
        file_path = args.file or ".env.template"
        config_manager.create_env_template(file_path)
        print(f"Environment template created at {file_path}")

if __name__ == "__main__":
    main()

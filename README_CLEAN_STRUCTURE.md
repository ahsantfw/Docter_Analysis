# 🏗️ Healthcare Text-to-SQL System - Clean Structure

## 📁 **Project Structure**

```
production/
├── agent/                    # 🤖 Core SQL Agent (Main Functionality)
│   ├── production_sql_agent.py      # Main production SQL agent
│   ├── enhanced_production_sql_agent.py  # Enhanced version with RAG
│   └── __init__.py
│
├── config/                   # ⚙️ All Configuration Files
│   ├── schema/
│   │   ├── healthcare_schema.yaml   # Database schema definitions
│   │   └── __init__.py
│   ├── config_manager.py            # Configuration management
│   ├── config_rag.py               # RAG configuration
│   ├── rag_config_example.json     # RAG config example
│   └── setup_context_enhancement.py # Context setup
│
├── rag/                      # 🧠 RAG System Code
│   ├── context_builder.py          # Context building logic
│   ├── vector_store.py             # Vector store operations
│   ├── README_CONTEXT_ENHANCEMENT.md
│   └── README_CONFIG.md
│
├── core/                     # 🔧 Core Utilities
│   ├── database.py                 # Database connections
│   ├── query_validator.py          # Query validation
│   ├── cache.py                    # Caching system
│   ├── error_handler.py            # Error handling
│   └── __init__.py
│
├── demo/                     # 🎯 Demo Scripts
│   ├── demo_production.py          # Production demo
│   ├── README.md                   # Demo documentation
│   └── run_demo.sh                 # Demo runner
│
├── README.md                 # Main documentation
└── requirements.txt          # Dependencies
```

## 🏗️ **Architecture**

```
User Question → Enhanced Context (Google Cloud RAG) → SQL Generation → Cosmos DB Query → Results
     ↓                    ↓                              ↓              ↓
  "Show ADACO"    Context Enhancement            "SELECT * FROM c"   Data from
  "practices"     (Better understanding)         "WHERE c.ACO = "    Cosmos DB
                                                 "ADACO""
```

**Key Points:**
- **Data Storage**: Azure Cosmos DB (all healthcare data)
- **RAG System**: Google Cloud (context enhancement only)
- **Query Execution**: Cosmos DB (all SQL queries)
- **Value Lookup**: Cosmos DB data, not Google Cloud

## 🎯 **Quick Start**

### **1. Core Agent (Main Functionality)**
```bash
# Run the main SQL agent
python agent/production_sql_agent.py --question "Show all ADACO practices for 2024"

# Run enhanced agent with RAG
python agent/enhanced_production_sql_agent.py --question "Your question here"
```

### **2. Demo System**
```bash
# Run production demo
python demo/demo_production.py --table "BSA Metrics"

# Or use the shell script
./demo/run_demo.sh
```

## 🔧 **Key Components**

### **Agent (`agent/`)**
- **`production_sql_agent.py`**: Main SQL agent with clean output
- **`enhanced_production_sql_agent.py`**: Enhanced version with RAG capabilities

### **Config (`config/`)**
- **`schema/healthcare_schema.yaml`**: Database schema definitions
- **`config_manager.py`**: Configuration management utilities
- **`config_rag.py`**: RAG system configuration

### **RAG (`rag/`)**
- **`context_builder.py`**: Builds context for better SQL generation
- **`vector_store.py`**: Google Cloud vector store for RAG context enhancement only
- **Note**: Data remains in Cosmos DB, Google Cloud is used only for context enhancement

### **Core (`core/`)**
- **`database.py`**: Database connections and query execution
- **`query_validator.py`**: SQL query validation and sanitization
- **`cache.py`**: Caching system for performance
- **`error_handler.py`**: Error handling and logging

## 🚀 **Usage Examples**

### **Basic SQL Generation**
```bash
python agent/production_sql_agent.py --question "What are the different ACOs?"
```

### **Complex Queries**
```bash
python agent/production_sql_agent.py --question "Show top 5 practices with highest AVG values"
```

### **Demo All Tables**
```bash
python demo/demo_production.py
```

## 📊 **Current Status**
- ✅ **Core Agent**: Working with clean output
- ✅ **Database**: Cosmos DB integration
- ✅ **Query Validation**: Security and syntax validation
- ✅ **Caching**: Performance optimization
- ✅ **Error Handling**: Comprehensive error management
- 🔄 **RAG System**: Available but optional

## 🎯 **Next Steps**
1. Test the reorganized structure
2. Update any remaining import paths
3. Add more demo examples
4. Enhance RAG capabilities as needed

# Stable Classifier - Project Overview

## 🏗️ Project Architecture

The Stable Classifier is a comprehensive real estate analysis system designed to identify and classify strip centers (unanchored retail shopping centers) from property addresses using multiple data sources and sophisticated analysis algorithms.

## 📁 Project Structure & File Responsibilities

### 🔧 Core System Files

| Folder | File | Purpose | Key Components |
|--------|------|---------|---------------|
| **`core/`** | `config.py` | Centralized configuration management | API endpoints, rate limits, pricing, thresholds |
| **`core/`** | `utils.py` | Shared utility functions | Logging, retry logic, validation, error handling |
| **`core/`** | `classifier.py` | Main classification logic | `classify()`, `geocode_address()`, `score_place()` |
| **`core/`** | `sourcer.py` | Data sourcing from OpenStreetMap | `geocode_city()`, `query_overpass()`, `deduplicate()` |
| **`tools/`** | `cost_tracker.py` | API cost monitoring and budget control | Real-time cost tracking, warnings, budget limits |
| **`tools/`** | `cost_manager.py` | Cost monitoring tools | Budget management, cost estimation |
| **`tools/`** | `analyze_results.py` | Results analysis and insights | `analyze_single_file()`, `compare_files()` |
| **`tools/`** | `data_manager.py` | Data quality and processing | `validate_csv_format()`, `standardize_address()` |

### 🎮 User Interfaces

| Folder | File | Purpose | Key Features |
|--------|------|---------|-------------|
| **`interfaces/web/`** | `web_interface.py` | Streamlit web interface | Modern UI, CSV upload, cost tracking |
| **`interfaces/web/`** | `simple_web_interface.py` | Flask web interface | Lightweight, no pandas dependency |
| **`interfaces/desktop/`** | `gui_interface.py` | Desktop GUI application | Traditional desktop feel, menu system |
| **`interfaces/cli/`** | `interactive_classifier.py` | Interactive command-line interface | Session management, real-time classification |

### ⚙️ Setup & Configuration

| Folder | File | Purpose | Key Functions |
|--------|------|---------|---------------|
| **`setup/`** | `setup_wizard.py` | First-time setup guidance | API key configuration, system testing |
| **`setup/`** | `requirements.txt` | Core dependencies | requests, python-dotenv |
| **`setup/`** | `requirements_web.txt` | Web interface dependencies | Flask, streamlit support |

### 📋 Data & Documentation

| Folder | File | Purpose | Format |
|--------|------|---------|--------|
| **`data/input/`** | `addresses.csv` | Input data for batch processing | CSV with address column |
| **`data/results/`** | `results.csv` | Classification output | CSV with results and metadata |
| **`docs/`** | `README.md` | Main user guide | Usage instructions, examples |
| **`docs/`** | `PROJECT_OVERVIEW.md` | Technical architecture | System design, algorithms |
| **`docs/`** | `USER_INTERFACE_OPTIONS.md` | Interface comparison | Feature comparison, setup guides |
| **`config/`** | `.env` | API keys and configuration | Environment variables |

### 🚀 Launch Files

| Folder | File | Purpose | Function |
|--------|------|---------|----------|
| **`launchers/`** | `Start Web Interface.bat` | Launch Streamlit interface | One-click web interface |
| **`launchers/`** | `Start Simple Web Interface.bat` | Launch Flask interface | Lightweight web interface |
| **`launchers/`** | `Start Desktop GUI.bat` | Launch desktop application | Traditional GUI |
| **`launchers/`** | `Start Interactive CLI.bat` | Launch interactive CLI | Command-line interface |

## 🔄 Data Flow Architecture

```
Input Address → Validation → Geocoding → Place Details → Nearby Search → Text Search → Scoring → Classification → Output
     ↓              ↓           ↓              ↓              ↓             ↓         ↓           ↓
  CSV/CLI     Utils.py    Google API    Google API    Google API   Google API  Algorithm   CSV/JSON
```

### 🌐 API Integration Points

**Google Places API (Paid)**
- Geocoding API: Convert addresses to coordinates
- Places Details API: Get detailed place information
- Nearby Search API: Find nearby businesses (2 pages)
- Text Search API: Find named places at addresses

**OpenStreetMap APIs (Free)**
- Nominatim API: City/metro geocoding
- Overpass API: Retail property data sourcing

## 🧠 Classification Algorithm

The scoring system uses a -100 to +100 scale with multiple factors:

### 🎯 Positive Indicators (+)
- Strip center place types: +60 points
- Strip center name keywords: +10-30 points
- Multiple inline tenants: +20-70 points
- Text search matches: +40-50 points

### ❌ Negative Indicators (-)
- Anchor tenants (grocery/big-box): -60 points
- Junior anchors (soft goods): -40 points
- Exclusion place types: -50 points
- Veto signals (malls, outlets): -80-100 points

### 🏪 Tenant Analysis
- **70+ inline tenants**: Strong strip center (+70)
- **4-6 inline tenants**: Moderate evidence (+45)
- **2-3 inline tenants**: Weak evidence (+20)
- **1 or 0 tenants**: Likely not strip center (-20)

## 💰 Cost Management System

### 📊 Real-Time Tracking
- Every API call is tracked before execution
- Shows cost, free quota remaining, and daily totals
- Allows cancellation of expensive operations

### 🎛️ Budget Controls
- Configurable daily spending limits
- Automatic warnings at $1.00 per call and $5.00 daily total
- Detailed cost breakdowns by API type

### 🆓 Free Quota Optimization
- Google provides 2,800 free geocoding calls/day
- 1,000 free calls for Places APIs/day
- System maximizes free quota usage

## 🔍 Data Quality Pipeline

### 📋 Input Validation
- CSV format validation with required columns
- Address format validation using regex patterns
- API key format validation

### 🧹 Data Processing
- Address standardization for deduplication
- Fuzzy matching across multiple files
- Problematic entry detection and flagging

### 📈 Quality Metrics
- Confidence score distributions
- Error rate tracking
- Data completeness analysis

## 🎮 User Interfaces

### 🌐 Web Interfaces

**Streamlit Web Interface (Recommended)**
```bash
streamlit run interfaces/web/web_interface.py
```
- Modern, professional design
- CSV file upload and processing
- Real-time cost tracking display
- Mobile-friendly responsive design
- Interactive data tables and charts

**Flask Web Interface (Lightweight)**
```bash
python interfaces/web/simple_web_interface.py
```
- No pandas dependency
- Works on Windows ARM64
- Clean, simple interface
- Basic cost tracking

### 🖥️ Desktop GUI

**Traditional Desktop Application**
```bash
python interfaces/desktop/gui_interface.py
```
- Built with tkinter (no dependencies)
- Traditional desktop feel
- Menu system and help
- Results history and export
- Works offline

### 💬 Interactive CLI

**Command-Line Interactive Mode**
```bash
python interfaces/cli/interactive_classifier.py
```
- Real-time classification
- Session management
- History tracking
- Export capabilities
- Cost tracking

### 📝 Batch Processing

**Command Line Interface**
```bash
python core/classifier.py "123 Main St, Dallas, TX"        # Single address
python core/classifier.py --batch                          # Batch processing
python core/classifier.py --budget 5.00                   # Budget control
```

### 📊 Analysis Tools

**Data Analysis and Management**
```bash
python tools/analyze_results.py data/results/results.csv  # Data insights
python tools/data_manager.py validate data/input/addresses.csv  # Data quality
python tools/cost_manager.py --estimate 100               # Cost planning
```

### � Quick Launch

**One-Click Launchers** (Desktop shortcuts available)
```bash
# From launchers/ folder:
Start Web Interface.bat          # Full-featured web interface
Start Simple Web Interface.bat   # Lightweight web interface
Start Desktop GUI.bat            # Traditional desktop app
Start Interactive CLI.bat        # Command-line interface
```

## �🔧 Configuration Management

### ⚙️ Centralized Settings (`core/config.py`)
- API endpoints and timeouts
- Rate limiting delays
- Classification thresholds
- Retry parameters
- File paths and worker counts
- Cost tracking settings

### 🌍 Environment Variables (`config/.env`)
- `GOOGLE_PLACES_API_KEY`: Google Places API key
- `MAX_WORKERS`: Parallel processing workers
- `REQUEST_TIMEOUT`: API request timeout
- `VERBOSE_DEFAULT`: Default logging verbosity

### � Setup Process

**First-Time Setup**
```bash
python setup/setup_wizard.py
```
- Guided API key configuration
- System testing and validation
- Budget limit setup
- Usage examples

**Dependency Installation**
```bash
# Core dependencies
pip install -r setup/requirements.txt

# Web interface dependencies
pip install -r setup/requirements_web.txt
```

## �🚀 Deployment Considerations

### 📦 Dependencies
- **Python 3.7+** (3.12+ recommended for Windows ARM64)
- **Core**: `requests`, `python-dotenv`
- **Web**: `streamlit`, `flask` (optional)
- **Desktop**: `tkinter` (built-in)

### 🔒 Security
- API keys stored in environment file (not in git)
- Input validation to prevent injection
- Rate limiting to respect API limits
- Cost tracking prevents unexpected charges

### 📈 Scalability
- Parallel processing for batch operations
- Configurable worker pools
- Efficient retry mechanisms with backoff
- Cost-aware processing with budget controls

### � Platform Compatibility
- **Windows**: Full support (x64, ARM64)
- **macOS**: Full support (Intel, Apple Silicon)
- **Linux**: Full support (x64, ARM64)
- **Special**: Windows ARM64 compatibility fixes included

## �🎯 Use Cases & Workflows

### 🏢 Real Estate Research
1. Source properties in target market
2. Classify strip centers vs other retail
3. Analyze tenant mix and confidence scores
4. Generate reports for investment decisions

### 📊 Data Analysis
1. Import existing address datasets
2. Validate and clean data quality
3. Classify and analyze results
4. Export insights for further analysis

### 🔍 Property Investigation
1. Interactive single address classification
2. Real-time confidence scoring
3. Detailed reasoning and tenant analysis
4. Export session data for documentation

## 🛠️ Development Architecture

### 🏗️ Modular Design
- Separation of concerns (validation, classification, analysis)
- Reusable utility functions
- Configurable components

### 🧪 Testing Strategy
- Input validation testing
- API response validation
- Cost tracking verification
- Data quality checks

### 📚 Documentation
- Comprehensive README with examples
- Code documentation with docstrings
- Cost management guide
- Setup wizard for new users

## 🔄 Future Enhancement Opportunities

### 🌐 Additional Data Sources
- Commercial property databases (CoStar, LoopNet)
- Business license records
- Satellite imagery analysis
- Social media sentiment analysis
- Real estate listing APIs

### 🤖 Machine Learning Integration
- Train models on classified data
- Improve confidence scoring
- Pattern recognition in tenant mixes
- Geographic clustering analysis
- Market-specific optimization

### 📱 User Interface Enhancements
- Progressive Web App (PWA) for mobile
- Real-time collaboration features
- Advanced data visualization
- Custom dashboard widgets
- API endpoints for third-party integration

### 🔧 Technical Improvements
- Caching layer for API responses
- Database integration for large datasets
- Microservices architecture
- Cloud deployment options
- Advanced error recovery

### 📊 Business Intelligence
- Market trend analysis
- Competitor mapping
- Investment opportunity scoring
- Automated report generation
- Integration with CRM systems

---

This overview provides a comprehensive understanding of the Stable Classifier project architecture, data flow, and operational characteristics. The project is organized into logical modules for maintainability and scalability.

## 📚 Related Documentation

- **`docs/README.md`** - User guide and daily usage instructions
- **`docs/USER_INTERFACE_OPTIONS.md`** - Interface comparison and setup guides
- **`setup/setup_wizard.py`** - Interactive setup configuration
- **`tools/cost_manager.py`** - Cost management and budget tools

## 🎯 Quick Start

1. **Setup**: `python setup/setup_wizard.py`
2. **Launch**: Double-click desktop shortcut or use launcher files
3. **Classify**: Enter addresses in web interface or CLI
4. **Analyze**: Review results and cost tracking

The system is designed for both technical and non-technical users, with multiple interface options to suit different workflows and preferences.

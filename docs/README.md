# Stable Classifier - Improved Version

A sophisticated real estate analysis system for identifying and classifying strip centers (unanchored retail shopping centers) from property addresses.

## What's New

### Recent Improvements

**🔧 Configuration Management**
- Centralized all settings in `config.py`
- Easy to modify API endpoints, rate limits, and thresholds
- Environment variable support for customization

**🛡️ Better Error Handling**
- Automatic retry logic with exponential backoff
- Graceful handling of API failures and timeouts
- User-friendly error messages
- Input validation with detailed issue reporting

**💰 Cost Management & Budget Control**
- Real-time API cost tracking and warnings
- Configurable daily budget limits
- Free quota optimization
- Cost estimation before processing

**📊 Structured Logging**
- Replaced print statements with proper logging
- Verbose mode for detailed debugging information
- Progress tracking for long-running operations

**✅ Input Validation**
- Address format validation with regex patterns
- CSV format and data validation
- City name validation for sourcing
- API key format validation

**⚡ Performance Improvements**
- Configurable batch processing parameters
- Better progress indicators
- Optimized API request handling

**🧹 Data Quality Management**
- Address standardization and deduplication
- Problematic entry detection
- CSV data quality tools
- Interactive classification interface

**⚙️ Enhanced Configuration**
- Setup wizard for first-time users
- Centralized configuration management
- Environment variable support
- Comprehensive documentation

## Usage

### Quick Start

1. **First-time setup** (recommended):
   ```bash
   python setup_wizard.py
   ```
   This guides you through API key setup and configuration.

2. **Classify a single address**:
   ```bash
   python classifier.py "123 Main St, Dallas, TX"
   python classifier.py "2625 Scottsville Rd, Bowling Green, KY 42104, USA" --verbose
   python classifier.py "14537 W Grand Ave, Surprise, AZ 85374, USA" --json
   ```

3. **Batch classification**:
   ```bash
   python classifier.py --batch
   python classifier.py --batch --input my_addresses.csv --output my_results.csv
   python classifier.py --batch --verbose  # Show progress
   ```

4. **Interactive mode** (great for testing):
   ```bash
   python interactive_classifier.py
   python interactive_classifier.py --batch-mode  # Enter multiple addresses
   ```

### Data Sourcing

**Find retail properties in a city**:
```bash
python sourcer.py "Dallas, TX"
python sourcer.py "Chicago, IL" --output chicago_results.csv
python sourcer.py "Houston" --verbose  # Show progress
```

### Data Analysis & Management

**Analyze classification results**:
```bash
python analyze_results.py results.csv
python analyze_results.py results.csv --output analysis_report.txt
python analyze_results.py *.csv --compare  # Compare multiple files
```

### 💰 Budget Management

**Set daily budget and track costs**:
```bash
python classifier.py --budget 5.00 "123 Main St, Dallas, TX"  # $5 daily limit
python classifier.py --show-costs  # Show current cost summary
python cost_manager.py --summary  # Detailed cost breakdown
python cost_manager.py --estimate 100  # Cost for 100 addresses
```

**Cost-conscious workflows**:
```bash
# Check costs before batch processing
python cost_manager.py --estimate 50  # Estimate cost for 50 addresses
python classifier.py --batch --budget 2.00  # $2 daily limit for batch

# Monitor spending
python cost_manager.py --daily  # Today's usage
python cost_manager.py --summary  # Full cost breakdown
```

### Real-World Examples

**Example 1: Analyze existing results**
```bash
# Get insights from your classification results
python analyze_results.py results.csv --verbose

# This shows you:
# - How many properties are strip centers vs non-strip centers
# - Average confidence scores
# - Breakdown by metro area
# - Common tenant types
# - Problematic entries that need review
```

**Example 2: Clean up your data**
```bash
# Validate your CSV format
python data_manager.py validate addresses.csv

# Standardize address formats for better deduplication
python data_manager.py standardize addresses.csv --output standardized.csv

# Remove duplicates across multiple files
python data_manager.py deduplicate results1.csv results2.csv --output clean_results.csv

# Find problematic entries
python data_manager.py find-problems results.csv --output review_needed.csv
```

**Example 3: Interactive exploration**
```bash
# Start interactive mode
python interactive_classifier.py

# Then try commands like:
# > address 123 Main St, Dallas, TX
# > stats
# > history 10
# > export my_session.json
```

**Example 4: Research workflow**
```bash
# 1. Source properties in a new city
python sourcer.py "Austin, TX" --output austin_properties.csv

# 2. Classify the properties
python classifier.py --batch --input austin_properties.csv --output austin_results.csv

# 3. Analyze the results
python analyze_results.py austin_results.csv --output austin_analysis.txt

# 4. Review any problematic entries
python data_manager.py find-problems austin_results.csv --output austin_issues.csv
```

## 💰 Cost Management

### API Pricing (Google Places API)

| API | Cost per Call | Free Quota | Typical Usage per Address |
|-----|---------------|-----------|-------------------------|
| Geocoding | $0.005 | 2,800/day | 1 call |
| Places Details | $0.017 | 1,000/day | 1 call |
| Nearby Search | $0.032 | 1,000/day | 2 calls (pages) |
| Text Search | $0.032 | 1,000/day | 1 call |
| **Total per address** | **~$0.086** | **Varies** | **~5 calls** |

### Free Services
- **Overpass API**: FREE (OpenStreetMap data)
- **Nominatim API**: FREE (rate limited)

### Cost Control Features

**Automatic Warnings**:
- Warns before calls over $1.00
- Warns when daily total exceeds $5.00
- Shows remaining free quota
- Allows cancellation of expensive operations

**Budget Management**:
```bash
# Set daily budget limit
python classifier.py --budget 10.00

# Check costs before processing
python cost_manager.py --estimate 100

# Monitor spending
python cost_manager.py --summary
python cost_manager.py --daily
```

**Cost-Saving Tips**:
1. **Use free quotas first** - Google provides generous free tiers
2. **Batch processing** - More efficient than individual calls
3. **Data validation** - Avoid invalid addresses that waste API calls
4. **Deduplication** - Don't classify the same address twice

**Typical Cost Scenarios**:
- **100 addresses**: ~$8.60 (after free quotas: ~$0)
- **1,000 addresses**: ~$86.00 (after free quotas: ~$73.40)
- **5,000 addresses**: ~$430.00 (after free quotas: ~$417.40)

The system will always warn you before making charges and show exactly how much each operation costs.

All settings are managed in `config.py`. You can customize:

- API endpoints and timeouts
- Rate limiting delays
- Classification thresholds
- File paths and worker counts
- Retry parameters

Environment variables:
- `GOOGLE_PLACES_API_KEY` - Your Google Places API key
- `MAX_WORKERS` - Number of parallel workers for batch processing
- `REQUEST_TIMEOUT` - API request timeout in seconds

## File Structure

```
stable-classifier/
├── config.py              # Configuration settings
├── utils.py                # Utility functions (retry, logging, validation)
├── classifier.py           # Main classification logic
├── sourcer.py              # OSM data sourcing
├── analyze_results.py      # Data analysis and insights
├── data_manager.py         # Data quality management
├── interactive_classifier.py # Interactive command-line interface
├── setup_wizard.py         # First-time setup wizard
├── cost_tracker.py         # API cost tracking system
├── cost_manager.py         # Cost monitoring and budget tools
├── requirements.txt        # Python dependencies
├── .env                    # API keys (not in git)
├── README.md               # This file (user guide)
└── PROJECT_OVERVIEW.md     # Technical architecture overview
```

## Common Workflows

### 🏢 Property Research
```bash
# Research strip centers in a new market
python sourcer.py "Denver, CO" --output denver_raw.csv
python classifier.py --batch --input denver_raw.csv --output denver_classified.csv
python analyze_results.py denver_classified.csv --output denver_report.txt
```

### 📊 Data Quality Improvement
```bash
# Clean up messy address data
python data_manager.py validate messy_addresses.csv
python data_manager.py standardize messy_addresses.csv --output clean_addresses.csv
python data_manager.py deduplicate clean_addresses.csv --output final_addresses.csv
```

### 🔍 Quick Classification
```bash
# Classify a few addresses interactively
python interactive_classifier.py
# > address 123 Main St, Dallas, TX
# > address 456 Oak Ave, Chicago, IL
# > stats
```

### 📈 Analysis & Reporting
```bash
# Generate comprehensive analysis
python analyze_results.py results.csv --output full_report.txt
python data_manager.py find-problems results.csv --output quality_issues.csv
```

## Error Handling

The system now handles common issues gracefully:

- **API failures**: Automatic retries with exponential backoff
- **Network timeouts**: Configurable timeouts with clear error messages
- **Invalid input**: Validation before API calls with helpful feedback
- **Rate limiting**: Built-in delays to respect API limits
- **Missing data**: Graceful degradation when optional data is unavailable

## Logging

- **Normal mode**: Shows important progress and errors
- **Verbose mode** (`--verbose`): Detailed debugging information
- **Log format**: Timestamped, structured messages
- **Progress tracking**: Real-time progress for batch operations

## Next Steps

Your project is now a comprehensive, production-ready real estate analysis platform! The improvements focus on:

1. **Reliability** - Better error handling, retries, and validation
2. **Usability** - Interactive mode, setup wizard, clear logging
3. **Budget Control** - Real-time cost tracking and budget management
4. **Data Quality** - Validation, deduplication, and standardization tools
5. **Maintainability** - Centralized configuration and clean code structure
6. **Performance** - Optimized batch processing and API usage
7. **Documentation** - Comprehensive guides and architectural overview

## 📚 Additional Documentation

- **PROJECT_OVERVIEW.md** - Technical architecture and system design
- **README.md** - User guide and daily usage instructions
- **Setup Wizard** - `python setup_wizard.py` for guided configuration
- **Cost Management** - `python cost_manager.py --help` for budget tools

The core classification logic remains unchanged - it's now wrapped in a professional, feature-rich platform with comprehensive cost management and data quality tools.

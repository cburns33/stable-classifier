"""
Database Integration Guide
How to integrate the database manager with existing stable classifier code.

This file shows the minimal changes needed to add database support.
"""

# ============================================
# 1. UPDATE CLASSIFIER.PY
# ============================================

# Add to imports at top:
from database_manager import get_database

# Modify classify() function to save results:
def classify(address: str, save_to_db: bool = True) -> dict:
    """Classify an address and optionally save to database."""
    # ... existing classification logic ...
    result = {
        'is_strip_center': 'YES',
        'confidence': 85,
        'anchored': 'NO',
        'reasoning': ['Strip center indicators found'],
        'raw': {'place_name': 'Test Plaza'}
    }
    
    # NEW: Save to database
    if save_to_db:
        db = get_database()
        
        # Add or get property
        property_data = result.get('raw', {})
        property_id = db.add_property(
            address=address,
            formatted_address=property_data.get('formatted_address'),
            latitude=property_data.get('lat'),
            longitude=property_data.get('lng'),
            place_id=property_data.get('place_id'),
            metro_name=extract_metro_name(address)
        )
        
        # Add classification
        classification_id = db.add_classification(property_id, result)
        
        # Add tenants if available
        if 'nearby_places' in result.get('raw', {}):
            db.add_tenants(classification_id, result['raw']['nearby_places'])
        
        # Add to result for reference
        result['database_id'] = classification_id
    
    return result

# ============================================
# 2. UPDATE COST_TRACKER.PY
# ============================================

# Add to imports:
from database_manager import get_database

# Modify track_api_call() function:
def track_api_call(api_type: str, endpoint: str = "") -> bool:
    """Track API call and save to database."""
    cost, is_free, quota_remaining = get_api_cost(api_type)
    
    # NEW: Save to database
    db = get_database()
    db.add_api_call(
        api_type=api_type,
        endpoint=endpoint,
        cost=0.0 if is_free else cost,
        was_free=is_free,
        quota_remaining=quota_remaining,
        session_id=get_session_id()
    )
    
    # ... existing warning logic ...
    return True

# ============================================
# 3. UPDATE BATCH PROCESSING
# ============================================

# In classifier.py run_batch() function:
def run_batch(input_file: str, output_file: str, save_to_db: bool = True):
    """Run batch classification with database support."""
    db = get_database() if save_to_db else None
    
    for address in addresses:
        # Classify with database save
        result = classify(address, save_to_db=save_to_db)
        
        # ... existing CSV writing logic ...
    
    # NEW: Export from database if requested
    if save_to_db and output_file.endswith('.db_export.csv'):
        db.export_to_csv(output_file, "classifications")

# ============================================
# 4. NEW ANALYSIS TOOLS
# ============================================

# Create tools/database_analyzer.py:
def analyze_database():
    """Analyze data in the database."""
    db = get_database()
    
    # Get statistics
    stats = db.get_statistics()
    print(f"Total Properties: {stats['total_properties']}")
    print(f"Total Classifications: {stats['total_classifications']}")
    print(f"Average Confidence: {stats['average_confidence']:.1f}%")
    
    # Get strip center breakdown
    classifications = stats['classifications']
    strip_centers = classifications.get('YES', 0)
    non_strip_centers = classifications.get('NO', 0)
    uncertain = classifications.get('UNCERTAIN', 0)
    
    print(f"Strip Centers: {strip_centers}")
    print(f"Non-Strip Centers: {non_strip_centers}")
    print(f"Uncertain: {uncertain}")
    
    # Get cost analysis
    costs = db.get_api_costs()
    print(f"Total API Cost: ${costs['total_cost']:.2f}")
    print(f"Free Calls: {costs['free_calls']}")
    print(f"Paid Calls: {costs['paid_calls']}")

def search_classifications(is_strip_center=None, min_confidence=None, metro_name=None):
    """Search classifications in database."""
    db = get_database()
    results = db.search_classifications(
        is_strip_center=is_strip_center,
        min_confidence=min_confidence,
        metro_name=metro_name
    )
    
    for result in results:
        print(f"{result['address']} - {result['is_strip_center']} ({result['confidence']}%)")

# ============================================
# 5. MIGRATION SCRIPT
# ============================================

# Create tools/migrate_csv_to_db.py:
def migrate_csv_to_db(csv_file: str):
    """Migrate existing CSV data to database."""
    import pandas as pd
    
    db = get_database()
    
    # Read CSV
    df = pd.read_csv(csv_file)
    
    for _, row in df.iterrows():
        # Add property
        property_id = db.add_property(
            address=row['Address'],
            metro_name=row.get('Metro Name', '')
        )
        
        # Add classification (reconstruct from CSV data)
        result = {
            'is_strip_center': row.get('Classification', 'UNCERTAIN'),
            'confidence': row.get('Confidence', 0),
            'anchored': row.get('Anchored', 'NO'),
            'reasoning': [],  # Would need to parse from Reasoning column
            'raw': {
                'place_name': row.get('Place Name', ''),
                'nearby_count': row.get('Nearby Count', 0)
            }
        }
        
        db.add_classification(property_id, result)
    
    print(f"Migrated {len(df)} records to database")

# ============================================
# 6. BACKUP AND EXPORT
# ============================================

# Create tools/backup_database.py:
def backup_database(backup_path: str = None):
    """Create database backup."""
    import shutil
    from datetime import datetime
    
    db = get_database()
    
    if backup_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"data/stable_classifier_backup_{timestamp}.db"
    
    shutil.copy2(db.db_path, backup_path)
    print(f"Database backed up to: {backup_path}")

def export_all_data():
    """Export all database tables to CSV."""
    db = get_database()
    
    tables = ['properties', 'classifications', 'tenants', 'api_calls']
    
    for table in tables:
        output_path = f"data/export_{table}.csv"
        db.export_to_csv(output_path, table)
        print(f"Exported {table} to {output_path}")

# ============================================
# 7. USAGE EXAMPLES
# ============================================

"""
# Basic usage:
db = get_database()

# Add a property:
property_id = db.add_property("123 Main St, Dallas, TX", metro_name="Dallas")

# Search properties:
properties = db.search_properties("Dallas")
for prop in properties:
    print(f"Found: {prop['address']}")

# Get statistics:
stats = db.get_statistics()
print(f"Total properties: {stats['total_properties']}")

# Cost analysis:
costs = db.get_api_costs()
print(f"Today's cost: ${costs['total_cost']:.2f}")

# Export data:
db.export_to_csv("results_export.csv", "classifications")
"""

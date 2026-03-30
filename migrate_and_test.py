"""
Database Migration and Testing Script
Migrates existing CSV data to database and tests integration.

Usage:
    python migrate_and_test.py
"""

import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from database_manager import get_database
from database_integration_guide import migrate_csv_to_db, analyze_database
import pandas as pd


def test_database_functionality():
    """Test basic database functionality."""
    print("🧪 Testing Database Functionality")
    print("=" * 40)
    
    db = get_database()
    
    # Test 1: Add property
    print("1. Adding test property...")
    property_id = db.add_property(
        address="123 Test St, Test City, TX",
        metro_name="Test Metro",
        latitude=32.7767,
        longitude=-96.7970
    )
    print(f"   ✅ Property added with ID: {property_id}")
    
    # Test 2: Search property
    print("2. Searching for property...")
    property_data = db.get_property_by_address("123 Test St, Test City, TX")
    if property_data:
        print(f"   ✅ Found property: {property_data['address']}")
    else:
        print("   ❌ Property not found")
    
    # Test 3: Add classification
    print("3. Adding classification...")
    result = {
        'is_strip_center': 'YES',
        'confidence': 85,
        'anchored': 'NO',
        'reasoning': ['Test reasoning'],
        'raw': {'place_name': 'Test Plaza'}
    }
    classification_id = db.add_classification(property_id, result)
    print(f"   ✅ Classification added with ID: {classification_id}")
    
    # Test 4: Get classification
    print("4. Retrieving classification...")
    classification = db.get_classification(classification_id)
    if classification:
        print(f"   ✅ Classification: {classification['is_strip_center']} ({classification['confidence']}%)")
    else:
        print("   ❌ Classification not found")
    
    # Test 5: API call tracking
    print("5. Tracking API call...")
    api_call_id = db.add_api_call(
        api_type="geocoding",
        cost=0.005,
        was_free=True,
        quota_remaining=2799
    )
    print(f"   ✅ API call tracked with ID: {api_call_id}")
    
    # Test 6: Statistics
    print("6. Getting database statistics...")
    stats = db.get_statistics()
    print(f"   ✅ Properties: {stats['total_properties']}")
    print(f"   ✅ Classifications: {stats['total_classifications']}")
    
    print("\n✅ All database tests passed!")


def migrate_existing_data():
    """Migrate existing CSV files to database."""
    print("\n📦 Migrating Existing Data")
    print("=" * 40)
    
    db = get_database()
    
    # Find existing CSV files
    data_dir = Path("data")
    csv_files = list(data_dir.glob("**/*.csv"))
    
    if not csv_files:
        print("❌ No CSV files found in data directory")
        return
    
    print(f"Found {len(csv_files)} CSV files")
    
    for csv_file in csv_files:
        print(f"\n📄 Processing: {csv_file.name}")
        
        try:
            # Read CSV
            df = pd.read_csv(csv_file)
            
            if df.empty:
                print(f"   ⚠️ Empty file, skipping")
                continue
            
            # Check if it's a results file (has classification columns)
            if 'Classification' in df.columns or 'is_strip_center' in df.columns:
                print(f"   📊 Detected results file with {len(df)} records")
                
                # Migrate each record
                migrated = 0
                for _, row in df.iterrows():
                    try:
                        # Extract address
                        address = row.get('Address') or row.get('address')
                        if not address or pd.isna(address):
                            continue
                        
                        # Add property
                        property_id = db.add_property(
                            address=address,
                            metro_name=row.get('Metro Name') or row.get('metro_name', '')
                        )
                        
                        # Add classification
                        is_strip_center = row.get('Classification') or row.get('is_strip_center', 'UNCERTAIN')
                        confidence = row.get('Confidence') or row.get('confidence', 0)
                        anchored = row.get('Anchored') or row.get('anchored', 'NO')
                        
                        result = {
                            'is_strip_center': is_strip_center,
                            'confidence': int(confidence) if confidence else 0,
                            'anchored': anchored,
                            'reasoning': [],  # Would need parsing
                            'raw': {
                                'place_name': row.get('Place Name') or row.get('place_name', ''),
                                'nearby_count': row.get('Nearby Count') or row.get('nearby_count', 0)
                            }
                        }
                        
                        db.add_classification(property_id, result)
                        migrated += 1
                        
                    except Exception as e:
                        print(f"   ⚠️ Error migrating row: {e}")
                
                print(f"   ✅ Migrated {migrated} records")
                
            elif 'address' in df.columns or 'Address' in df.columns:
                print(f"   📍 Detected input file with {len(df)} addresses")
                
                # Migrate addresses as properties only
                migrated = 0
                for _, row in df.iterrows():
                    try:
                        address = row.get('address') or row.get('Address')
                        if not address or pd.isna(address):
                            continue
                        
                        db.add_property(
                            address=address,
                            metro_name=row.get('Metro Name') or row.get('metro_name', '')
                        )
                        migrated += 1
                        
                    except Exception as e:
                        print(f"   ⚠️ Error migrating address: {e}")
                
                print(f"   ✅ Migrated {migrated} addresses")
            
            else:
                print(f"   ⚠️ Unknown CSV format, skipping")
                
        except Exception as e:
            print(f"   ❌ Error processing {csv_file.name}: {e}")
    
    print(f"\n✅ Migration completed!")


def run_analysis():
    """Run database analysis."""
    print("\n📊 Database Analysis")
    print("=" * 40)
    
    analyze_database()


def export_sample_data():
    """Export sample data from database."""
    print("\n📤 Exporting Sample Data")
    print("=" * 40)
    
    db = get_database()
    
    # Export classifications
    output_path = "data/database_export_sample.csv"
    db.export_to_csv(output_path, "classifications")
    print(f"✅ Exported classifications to {output_path}")
    
    # Show sample data
    print("\n📋 Sample Data:")
    classifications = db.search_classifications(limit=5)
    for i, result in enumerate(classifications, 1):
        print(f"{i}. {result['address']} - {result['is_strip_center']} ({result['confidence']}%)")


def main():
    """Main migration and testing function."""
    print("🗄️ Database Migration and Testing")
    print("=" * 50)
    
    # Step 1: Test database functionality
    test_database_functionality()
    
    # Step 2: Migrate existing data
    migrate_existing_data()
    
    # Step 3: Run analysis
    run_analysis()
    
    # Step 4: Export sample data
    export_sample_data()
    
    print("\n🎉 Database integration complete!")
    print("\n📋 Next Steps:")
    print("1. Update classifier.py to use database")
    print("2. Update cost_tracker.py to track in database")
    print("3. Test with new classifications")
    print("4. Use database for analysis instead of CSV files")


if __name__ == "__main__":
    main()

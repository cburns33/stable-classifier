"""
Data Management Tool for Stable Classifier
Handles deduplication, standardization, and data quality checks.

Usage:
    python data_manager.py deduplicate file1.csv file2.csv --output clean_data.csv
    python data_manager.py standardize addresses.csv --output standardized.csv
    python data_manager.py validate addresses.csv
    python data_manager.py find-problems results.csv --output issues.csv
"""

import csv
import os
import sys
import argparse
import re
from typing import Dict, List, Set, Tuple, Any
from collections import defaultdict
from dataclasses import dataclass
import hashlib

# Import our modules
from config import config
from utils import setup_logging, validate_address, validate_csv_format, validate_csv_data


@dataclass
class AddressRecord:
    """Represents a single address record."""
    original_address: str
    standardized_address: str
    name: str = ""
    metro: str = ""
    confidence: float = 0.0
    result: str = ""
    row_number: int = 0
    file_source: str = ""
    issues: List[str] = None
    
    def __post_init__(self):
        if self.issues is None:
            self.issues = []


def standardize_address(address: str) -> str:
    """
    Standardize address format for better deduplication.
    
    Args:
        address: Original address string
    
    Returns:
        Standardized address string
    """
    if not address:
        return ""
    
    # Basic cleaning
    address = address.strip()
    
    # Convert to lowercase for comparison but preserve original for output
    normalized = address.lower()
    
    # Standardize common abbreviations
    abbreviations = {
        'street': 'st',
        'avenue': 'ave',
        'boulevard': 'blvd',
        'drive': 'dr',
        'lane': 'ln',
        'court': 'ct',
        'place': 'pl',
        'circle': 'cir',
        'road': 'rd',
        'highway': 'hwy',
        'parkway': 'pkwy',
        'suite': 'ste',
        'apartment': 'apt',
        'apartment': 'apt',
        'unit': '#',
        'number': '#',
    }
    
    # Replace abbreviations (word boundaries to avoid partial matches)
    for full, abbr in abbreviations.items():
        normalized = re.sub(rf'\\b{full}\\b', abbr, normalized)
    
    # Remove extra whitespace
    normalized = re.sub(r'\\s+', ' ', normalized)
    
    # Standardize punctuation
    normalized = normalized.replace(',', ', ')
    normalized = re.sub(r'\\s*,\\s*', ', ', normalized)
    normalized = normalized.replace('.', '')
    
    # Remove USA, US suffixes
    normalized = re.sub(r'\\b(usa|us)\\b$', '', normalized.strip())
    
    return normalized.strip()


def create_address_hash(address: str) -> str:
    """Create a hash for address comparison."""
    standardized = standardize_address(address)
    return hashlib.md5(standardized.encode()).hexdigest()


def load_csv_file(filepath: str, address_column: str = "address") -> List[AddressRecord]:
    """Load CSV file and convert to AddressRecord objects."""
    records = []
    
    # Validate CSV first
    is_valid, issues = validate_csv_format(filepath, [address_column])
    if not is_valid:
        raise ValueError(f"Invalid CSV format: {'; '.join(issues)}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is row 1)
            address = row.get(address_column, "").strip()
            if not address:
                continue
            
            record = AddressRecord(
                original_address=address,
                standardized_address=standardize_address(address),
                name=row.get('name', ''),
                metro=row.get('metro', ''),
                confidence=float(row.get('confidence', 0)) if row.get('confidence') else 0.0,
                result=row.get('result', ''),
                row_number=row_num,
                file_source=os.path.basename(filepath)
            )
            
            # Validate address and record issues
            is_valid, addr_issues = validate_address(address)
            if not is_valid:
                record.issues.extend(addr_issues)
            
            records.append(record)
    
    return records


def deduplicate_records(records: List[AddressRecord], fuzzy: bool = True) -> Tuple[List[AddressRecord], List[List[AddressRecord]]]:
    """
    Deduplicate address records.
    
    Args:
        records: List of address records
        fuzzy: Use fuzzy matching (based on standardized addresses)
    
    Returns:
        Tuple of (unique_records, duplicate_groups)
    """
    if fuzzy:
        # Use standardized address hash for grouping
        groups = defaultdict(list)
        for record in records:
            hash_key = create_address_hash(record.original_address)
            groups[hash_key].append(record)
        
        unique_records = []
        duplicate_groups = []
        
        for group in groups.values():
            if len(group) == 1:
                unique_records.extend(group)
            else:
                duplicate_groups.append(group)
                # Keep the first record as the "master"
                unique_records.append(group[0])
                # Mark duplicates with issues
                for duplicate in group[1:]:
                    duplicate.issues.append(f"Duplicate of row {group[0].row_number} in {group[0].file_source}")
        
        return unique_records, duplicate_groups
    else:
        # Exact matching
        seen = set()
        unique_records = []
        duplicate_groups = []
        
        for record in records:
            if record.original_address in seen:
                continue
            seen.add(record.original_address)
            unique_records.append(record)
        
        return unique_records, duplicate_groups


def find_problematic_records(records: List[AddressRecord]) -> List[AddressRecord]:
    """Find records with various issues."""
    problematic = []
    
    for record in records:
        # Records with validation issues
        if record.issues:
            problematic.append(record)
            continue
        
        # Records with very low confidence
        if record.confidence > 0 and record.confidence < 20:
            record.issues.append(f"Very low confidence ({record.confidence}%)")
            problematic.append(record)
            continue
        
        # Records with YES result but no place name
        if record.result == "YES" and not record.name:
            record.issues.append("Strip center classification without place name")
            problematic.append(record)
            continue
        
        # Records that seem too short or too long
        if len(record.original_address) < 10:
            record.issues.append("Address seems too short")
            problematic.append(record)
        elif len(record.original_address) > 200:
            record.issues.append("Address seems unusually long")
            problematic.append(record)
    
    return problematic


def save_records_to_csv(records: List[AddressRecord], filepath: str, include_issues: bool = False):
    """Save records to CSV file."""
    if not records:
        return
    
    fieldnames = ['original_address', 'standardized_address', 'name', 'metro', 'confidence', 'result', 'row_number', 'file_source']
    if include_issues:
        fieldnames.append('issues')
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for record in records:
            row = {
                'original_address': record.original_address,
                'standardized_address': record.standardized_address,
                'name': record.name,
                'metro': record.metro,
                'confidence': record.confidence,
                'result': record.result,
                'row_number': record.row_number,
                'file_source': record.file_source,
            }
            
            if include_issues:
                row['issues'] = '; '.join(record.issues) if record.issues else ''
            
            writer.writerow(row)


def deduplicate_command(args):
    """Handle deduplication command."""
    logger = setup_logging(args.verbose)
    
    all_records = []
    for filepath in args.files:
        try:
            records = load_csv_file(filepath)
            all_records.extend(records)
            logger.info(f"Loaded {len(records)} records from {filepath}")
        except Exception as e:
            logger.error(f"Error loading {filepath}: {e}")
            continue
    
    if not all_records:
        logger.error("No valid records found")
        return
    
    logger.info(f"Total records loaded: {len(all_records)}")
    
    # Deduplicate
    unique_records, duplicate_groups = deduplicate_records(all_records, fuzzy=not args.exact)
    
    logger.info(f"Found {len(unique_records)} unique records")
    logger.info(f"Found {len(duplicate_groups)} duplicate groups")
    
    # Save unique records
    if args.output:
        save_records_to_csv(unique_records, args.output)
        logger.info(f"Saved {len(unique_records)} unique records to {args.output}")
    
    # Report duplicates
    if duplicate_groups and args.verbose:
        logger.info("\\nDuplicate groups found:")
        for i, group in enumerate(duplicate_groups[:10], 1):  # Show first 10 groups
            logger.info(f"Group {i}: {len(group)} duplicates")
            for record in group:
                logger.info(f"  - {record.original_address} (row {record.row_number} in {record.file_source})")


def standardize_command(args):
    """Handle standardization command."""
    logger = setup_logging(args.verbose)
    
    try:
        records = load_csv_file(args.file)
        logger.info(f"Loaded {len(records)} records from {args.file}")
    except Exception as e:
        logger.error(f"Error loading {args.file}: {e}")
        return
    
    # Save standardized records
    if args.output:
        save_records_to_csv(records, args.output)
        logger.info(f"Saved {len(records)} standardized records to {args.output}")
    
    # Show some examples
    if args.verbose:
        logger.info("\\nStandardization examples:")
        for i, record in enumerate(records[:5], 1):
            logger.info(f"{i}. {record.original_address}")
            logger.info(f"   -> {record.standardized_address}")


def validate_command(args):
    """Handle validation command."""
    logger = setup_logging(args.verbose)
    
    # Validate CSV format
    format_valid, format_issues = validate_csv_format(args.file)
    if format_valid:
        logger.info("✅ CSV format is valid")
    else:
        logger.error("❌ CSV format issues:")
        for issue in format_issues:
            logger.error(f"  - {issue}")
    
    # Validate CSV data
    data_valid, data_issues = validate_csv_data(args.file)
    if data_valid:
        logger.info("✅ CSV data validation passed")
    else:
        logger.warning("⚠️ CSV data issues:")
        for issue in data_issues:
            logger.warning(f"  - {issue}")
    
    # Load and analyze records
    try:
        records = load_csv_file(args.file)
        logger.info(f"Loaded {len(records)} records for detailed analysis")
        
        # Find problematic records
        problematic = find_problematic_records(records)
        if problematic:
            logger.warning(f"⚠️ Found {len(problematic)} problematic records")
            
            if args.verbose:
                logger.warning("\\nProblematic records:")
                for record in problematic[:10]:  # Show first 10
                    logger.warning(f"Row {record.row_number}: {record.original_address}")
                    for issue in record.issues:
                        logger.warning(f"  - {issue}")
        else:
            logger.info("✅ No problematic records found")
            
    except Exception as e:
        logger.error(f"Error analyzing records: {e}")


def find_problems_command(args):
    """Handle find-problems command."""
    logger = setup_logging(args.verbose)
    
    try:
        records = load_csv_file(args.file)
        logger.info(f"Loaded {len(records)} records from {args.file}")
    except Exception as e:
        logger.error(f"Error loading {args.file}: {e}")
        return
    
    problematic = find_problematic_records(records)
    logger.info(f"Found {len(problematic)} problematic records ({len(problematic)/len(records)*100:.1f}%)")
    
    if problematic and args.output:
        save_records_to_csv(problematic, args.output, include_issues=True)
        logger.info(f"Saved problematic records to {args.output}")
    
    # Show summary of issues
    issue_counts = defaultdict(int)
    for record in problematic:
        for issue in record.issues:
            issue_counts[issue] += 1
    
    if issue_counts:
        logger.info("\\nIssue summary:")
        for issue, count in sorted(issue_counts.items(), key=lambda x: x[1], reverse=True):
            logger.info(f"  {count}: {issue}")


def main():
    parser = argparse.ArgumentParser(
        description="Data management tool for stable classifier."
    )
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Deduplicate command
    dedup_parser = subparsers.add_parser('deduplicate', help='Deduplicate addresses across files')
    dedup_parser.add_argument('files', nargs='+', help='CSV files to deduplicate')
    dedup_parser.add_argument('--output', '-o', help='Output file for unique records')
    dedup_parser.add_argument('--exact', action='store_true', help='Use exact matching instead of fuzzy')
    dedup_parser.add_argument('--verbose', action='store_true')
    
    # Standardize command
    std_parser = subparsers.add_parser('standardize', help='Standardize address formats')
    std_parser.add_argument('file', help='CSV file to standardize')
    std_parser.add_argument('--output', '-o', help='Output file for standardized addresses')
    std_parser.add_argument('--verbose', action='store_true')
    
    # Validate command
    val_parser = subparsers.add_parser('validate', help='Validate CSV format and data')
    val_parser.add_argument('file', help='CSV file to validate')
    val_parser.add_argument('--verbose', action='store_true')
    
    # Find problems command
    problems_parser = subparsers.add_parser('find-problems', help='Find problematic records')
    problems_parser.add_argument('file', help='CSV file to analyze')
    problems_parser.add_argument('--output', '-o', help='Output file for problematic records')
    problems_parser.add_argument('--verbose', action='store_true')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.error('Command is required')
    
    # Set up logging
    logger = setup_logging(args.verbose)
    
    try:
        if args.command == 'deduplicate':
            deduplicate_command(args)
        elif args.command == 'standardize':
            standardize_command(args)
        elif args.command == 'validate':
            validate_command(args)
        elif args.command == 'find-problems':
            find_problems_command(args)
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
    except Exception as e:
        logger.error(f"Command failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

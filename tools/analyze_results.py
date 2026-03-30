"""
Results Analysis Tool for Stable Classifier
Analyzes classification results to generate insights and statistics.

Usage:
    python analyze_results.py results.csv
    python analyze_results.py results.csv --output analysis_report.txt
    python analyze_results.py *.csv --compare
"""

import csv
import os
import sys
import argparse
import json
from collections import Counter, defaultdict
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass
import re

# Import our modules
from config import config
from utils import setup_logging


@dataclass
class AnalysisResults:
    """Container for analysis results."""
    total_addresses: int
    strip_centers: int
    non_strip_centers: int
    errors: int
    anchored_centers: int
    unanchored_centers: int
    avg_confidence: float
    confidence_distribution: Dict[str, int]
    metro_breakdown: Dict[str, Dict[str, int]]
    top_tenant_types: List[Tuple[str, int]]
    problematic_entries: List[Dict[str, Any]]
    confidence_by_result: Dict[str, List[float]]


def load_csv_file(filepath: str) -> List[Dict[str, Any]]:
    """Load and validate a CSV file."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    if not rows:
        raise ValueError(f"No data found in {filepath}")
    
    return rows


def analyze_confidence_scores(rows: List[Dict[str, Any]]) -> Tuple[float, Dict[str, int], Dict[str, List[float]]]:
    """Analyze confidence score distribution."""
    scores = []
    confidence_by_result = {"YES": [], "NO": [], "ERROR": [], "UNKNOWN": []}
    
    for row in rows:
        try:
            confidence = float(row.get('confidence', 0))
            scores.append(confidence)
            result = row.get('result', 'UNKNOWN')
            if result in confidence_by_result:
                confidence_by_result[result].append(confidence)
        except (ValueError, TypeError):
            continue
    
    # Calculate average
    avg_confidence = sum(scores) / len(scores) if scores else 0.0
    
    # Create distribution buckets
    distribution = {
        "0-20": 0, "21-40": 0, "41-60": 0, "61-80": 0, "81-100": 0
    }
    
    for score in scores:
        if score <= 20:
            distribution["0-20"] += 1
        elif score <= 40:
            distribution["21-40"] += 1
        elif score <= 60:
            distribution["41-60"] += 1
        elif score <= 80:
            distribution["61-80"] += 1
        else:
            distribution["81-100"] += 1
    
    return avg_confidence, distribution, confidence_by_result


def analyze_metro_breakdown(rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, int]]:
    """Analyze results by metro area."""
    metro_stats = defaultdict(lambda: {"YES": 0, "NO": 0, "ERROR": 0, "UNKNOWN": 0})
    
    for row in rows:
        metro = row.get('metro', 'Unknown')
        result = row.get('result', 'UNKNOWN')
        metro_stats[metro][result] += 1
    
    return dict(metro_stats)


def extract_tenant_types(tenants_str: str) -> List[str]:
    """Extract tenant types from the tenants string."""
    if not tenants_str:
        return []
    
    # Look for patterns like "[restaurant]" or "[convenience_store]"
    tenant_types = re.findall(r'\[([^\]]+)\]', tenants_str)
    return tenant_types


def analyze_tenant_types(rows: List[Dict[str, Any]]) -> List[Tuple[str, int]]:
    """Analyze most common tenant types."""
    tenant_counter = Counter()
    
    for row in rows:
        tenants_str = row.get('tenants', '')
        tenant_types = extract_tenant_types(tenants_str)
        tenant_counter.update(tenant_types)
    
    return tenant_counter.most_common(10)


def find_problematic_entries(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Find entries that might need review."""
    problematic = []
    
    for i, row in enumerate(rows, 1):
        issues = []
        
        # Check for errors
        if row.get('result') == 'ERROR':
            issues.append('Classification error')
        
        # Check for low confidence
        try:
            confidence = float(row.get('confidence', 0))
            if confidence < 30:
                issues.append(f'Low confidence ({confidence}%)')
        except (ValueError, TypeError):
            issues.append('Invalid confidence value')
        
        # Check for missing data
        if not row.get('address'):
            issues.append('Missing address')
        if not row.get('place_name') and row.get('result') == 'YES':
            issues.append('Strip center without place name')
        
        # Check for very few tenants
        tenants_str = row.get('tenants', '')
        if tenants_str:
            tenant_count = len(tenants_str.split(','))
            if tenant_count < 3 and row.get('result') == 'YES':
                issues.append(f'Few tenants ({tenant_count}) for strip center')
        
        if issues:
            problematic.append({
                'row_number': i,
                'address': row.get('address', ''),
                'name': row.get('name', ''),
                'metro': row.get('metro', ''),
                'result': row.get('result', ''),
                'confidence': row.get('confidence', ''),
                'issues': issues
            })
    
    return problematic


def analyze_single_file(filepath: str) -> AnalysisResults:
    """Analyze a single CSV file."""
    rows = load_csv_file(filepath)
    
    # Basic counts
    total_addresses = len(rows)
    strip_centers = sum(1 for row in rows if row.get('result') == 'YES')
    non_strip_centers = sum(1 for row in rows if row.get('result') == 'NO')
    errors = sum(1 for row in rows if row.get('result') == 'ERROR')
    anchored_centers = sum(1 for row in rows if row.get('anchored') == 'YES')
    unanchored_centers = sum(1 for row in rows if row.get('anchored') == 'NO')
    
    # Confidence analysis
    avg_confidence, confidence_distribution, confidence_by_result = analyze_confidence_scores(rows)
    
    # Metro breakdown
    metro_breakdown = analyze_metro_breakdown(rows)
    
    # Tenant analysis
    top_tenant_types = analyze_tenant_types(rows)
    
    # Problematic entries
    problematic_entries = find_problematic_entries(rows)
    
    return AnalysisResults(
        total_addresses=total_addresses,
        strip_centers=strip_centers,
        non_strip_centers=non_strip_centers,
        errors=errors,
        anchored_centers=anchored_centers,
        unanchored_centers=unanchored_centers,
        avg_confidence=avg_confidence,
        confidence_distribution=confidence_distribution,
        metro_breakdown=metro_breakdown,
        top_tenant_types=top_tenant_types,
        problematic_entries=problematic_entries,
        confidence_by_result=confidence_by_result
    )


def print_analysis_report(results: AnalysisResults, filename: str = ""):
    """Print a formatted analysis report."""
    print(f"\n{'='*60}")
    print(f"ANALYSIS REPORT: {filename or 'Results'}")
    print(f"{'='*60}")
    
    # Summary
    print(f"\n📊 SUMMARY")
    print(f"Total addresses analyzed: {results.total_addresses:,}")
    print(f"Strip centers (YES): {results.strip_centers:,} ({results.strip_centers/results.total_addresses*100:.1f}%)")
    print(f"Non-strip centers (NO): {results.non_strip_centers:,} ({results.non_strip_centers/results.total_addresses*100:.1f}%)")
    print(f"Errors: {results.errors:,} ({results.errors/results.total_addresses*100:.1f}%)")
    print(f"Anchored centers: {results.anchored_centers:,}")
    print(f"Unanchored centers: {results.unanchored_centers:,}")
    print(f"Average confidence: {results.avg_confidence:.1f}%")
    
    # Confidence distribution
    print(f"\n📈 CONFIDENCE DISTRIBUTION")
    for bucket, count in results.confidence_distribution.items():
        percentage = count / results.total_addresses * 100
        bar = '█' * int(percentage / 2)  # Simple text bar
        print(f"{bucket:>5}%: {count:>4} ({percentage:>5.1f}%) {bar}")
    
    # Confidence by result type
    print(f"\n🎯 CONFIDENCE BY RESULT TYPE")
    for result_type, scores in results.confidence_by_result.items():
        if scores:
            avg = sum(scores) / len(scores)
            print(f"{result_type:>8}: {len(scores):>4} entries, avg {avg:.1f}% confidence")
    
    # Metro breakdown
    if results.metro_breakdown:
        print(f"\n🏙️ METRO AREA BREAKDOWN")
        for metro, stats in sorted(results.metro_breakdown.items(), 
                                 key=lambda x: sum(x[1].values()), reverse=True):
            total = sum(stats.values())
            yes_pct = stats.get('YES', 0) / total * 100
            print(f"{metro:<25}: {total:>4} total, {yes_pct:>5.1f}% strip centers")
    
    # Top tenant types
    if results.top_tenant_types:
        print(f"\n🏪 TOP TENANT TYPES")
        for tenant_type, count in results.top_tenant_types:
            print(f"{tenant_type:<20}: {count:>4} occurrences")
    
    # Problematic entries
    if results.problematic_entries:
        print(f"\n⚠️ PROBLEMATIC ENTRIES ({len(results.problematic_entries)} found)")
        for entry in results.problematic_entries[:10]:  # Show first 10
            print(f"Row {entry['row_number']:>3}: {entry['address'][:50]}...")
            for issue in entry['issues']:
                print(f"    - {issue}")
        
        if len(results.problematic_entries) > 10:
            print(f"    ... and {len(results.problematic_entries) - 10} more")


def compare_files(filepaths: List[str]) -> None:
    """Compare analysis across multiple files."""
    print(f"\n{'='*60}")
    print(f"COMPARATIVE ANALYSIS")
    print(f"{'='*60}")
    
    all_results = {}
    for filepath in filepaths:
        try:
            filename = os.path.basename(filepath)
            all_results[filename] = analyze_single_file(filepath)
        except Exception as e:
            print(f"Error analyzing {filepath}: {e}")
    
    if not all_results:
        print("No files successfully analyzed.")
        return
    
    # Comparison table
    print(f"\n📊 FILE COMPARISON")
    print(f"{'Filename':<25} {'Total':>8} {'Strip %':>8} {'Avg Conf':>10} {'Errors':>8}")
    print("-" * 65)
    
    for filename, results in all_results.items():
        strip_pct = results.strip_centers / results.total_addresses * 100
        print(f"{filename:<25} {results.total_addresses:>8} {strip_pct:>7.1f}% {results.avg_confidence:>9.1f}% {results.errors:>8}")


def save_analysis_report(results: AnalysisResults, filepath: str, filename: str = ""):
    """Save analysis report to a text file."""
    with open(filepath, 'w', encoding='utf-8') as f:
        # Redirect print output to file
        import sys
        original_stdout = sys.stdout
        sys.stdout = f
        
        try:
            print_analysis_report(results, filename)
        finally:
            sys.stdout = original_stdout
    
    print(f"Analysis report saved to {filepath}")


def main():
    parser = argparse.ArgumentParser(
        description="Analyze classification results to generate insights."
    )
    parser.add_argument("files", nargs="+", help="CSV files to analyze")
    parser.add_argument(
        "--output", "-o", metavar="FILE",
        help="Save analysis report to file"
    )
    parser.add_argument(
        "--compare", action="store_true",
        help="Compare multiple files side-by-side"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Enable verbose logging"
    )
    args = parser.parse_args()
    
    # Set up logging
    logger = setup_logging(args.verbose)
    
    if args.compare and len(args.files) > 1:
        compare_files(args.files)
        return
    
    # Analyze single file (or first file if multiple provided)
    filepath = args.files[0]
    filename = os.path.basename(filepath)
    
    try:
        results = analyze_single_file(filepath)
        
        if args.output:
            save_analysis_report(results, args.output, filename)
        else:
            print_analysis_report(results, filename)
            
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

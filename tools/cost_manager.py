"""
Cost Management Tool for Stable Classifier
Monitor and manage API costs.

Usage:
    python cost_manager.py --summary
    python cost_manager.py --budget 5.00
    python cost_manager.py --reset-daily
"""

import argparse
from datetime import datetime

# Import our modules
from cost_tracker import cost_tracker, set_budget_limit
from utils import setup_logging


def show_summary():
    """Show cost summary."""
    cost_tracker.print_cost_breakdown()


def set_budget(daily_limit: float):
    """Set daily budget limit."""
    set_budget_limit(daily_limit)


def show_daily_usage(date: str = None):
    """Show usage for a specific date."""
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    
    daily = cost_tracker.get_daily_summary(date)
    if daily:
        print(f"\n📅 Usage for {date}:")
        print(f"Total cost: ${daily.total_cost:.3f}")
        print(f"Total calls: {daily.total_calls}")
        
        print("\nBy API type:")
        for api_type, cost in daily.costs_by_type.items():
            calls = daily.calls_by_type[api_type]
            print(f"  {api_type}: ${cost:.3f} ({calls} calls)")
    else:
        print(f"No usage data for {date}")


def show_cost_estimate(num_addresses: int):
    """Show cost estimate for processing addresses."""
    print(f"\n💰 Cost Estimate for {num_addresses:,} addresses:")
    print("=" * 50)
    
    # Each address typically triggers these API calls:
    # 1 Geocoding + 1 Place Details + 1 Nearby Search (2 pages) + 1 Text Search
    geocoding_cost = num_addresses * 0.005
    details_cost = num_addresses * 0.017
    nearby_cost = num_addresses * 0.032 * 2  # 2 pages
    textsearch_cost = num_addresses * 0.032
    
    total_paid_cost = geocoding_cost + details_cost + nearby_cost + textsearch_cost
    
    print(f"Geocoding:          ${geocoding_cost:.2f} ({num_addresses:,} calls)")
    print(f"Place Details:       ${details_cost:.2f} ({num_addresses:,} calls)")
    print(f"Nearby Search:      ${nearby_cost:.2f} ({num_addresses*2:,} calls)")
    print(f"Text Search:         ${textsearch_cost:.2f} ({num_addresses:,} calls)")
    print("-" * 50)
    print(f"Total paid cost:     ${total_paid_cost:.2f}")
    
    # Show free quota usage
    print(f"\n🆓 Free Quota Usage:")
    print(f"Geocoding:          {min(num_addresses, 2800):,}/2,800 free")
    print(f"Place Details:       {min(num_addresses, 1000):,}/1,000 free")
    print(f"Nearby Search:      {min(num_addresses*2, 1000):,}/1,000 free")
    print(f"Text Search:         {min(num_addresses, 1000):,}/1,000 free")
    
    # Calculate actual cost after free quotas
    actual_geocoding = max(0, num_addresses - 2800) * 0.005
    actual_details = max(0, num_addresses - 1000) * 0.017
    actual_nearby = max(0, num_addresses*2 - 1000) * 0.032
    actual_textsearch = max(0, num_addresses - 1000) * 0.032
    
    actual_total = actual_geocoding + actual_details + actual_nearby + actual_textsearch
    
    if actual_total < total_paid_cost:
        print(f"\n💸 Actual cost after free quotas: ${actual_total:.2f}")
        print(f"💵 Savings from free quotas: ${total_paid_cost - actual_total:.2f}")
    
    print(f"\n📊 Per address average: ${actual_total/num_addresses:.4f}")


def reset_daily():
    """Reset daily usage tracking."""
    today = datetime.now().strftime("%Y-%m-%d")
    if today in cost_tracker.daily_usage:
        del cost_tracker.daily_usage[today]
        print(f"✅ Reset usage tracking for {today}")
    else:
        print(f"No usage data found for {today}")


def main():
    parser = argparse.ArgumentParser(
        description="Cost management tool for stable classifier."
    )
    parser.add_argument(
        "--summary", action="store_true",
        help="Show cost summary"
    )
    parser.add_argument(
        "--budget", type=float, metavar="AMOUNT",
        help="Set daily budget limit (e.g., --budget 5.00)"
    )
    parser.add_argument(
        "--estimate", type=int, metavar="NUM_ADDRESSES",
        help="Show cost estimate for processing NUM_ADDRESSES"
    )
    parser.add_argument(
        "--daily", metavar="DATE",
        help="Show usage for specific date (YYYY-MM-DD, default: today)"
    )
    parser.add_argument(
        "--reset-daily", action="store_true",
        help="Reset today's usage tracking"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Enable verbose output"
    )
    args = parser.parse_args()
    
    # Set up logging
    logger = setup_logging(args.verbose)
    
    if args.summary:
        show_summary()
    elif args.budget:
        set_budget(args.budget)
    elif args.estimate:
        show_cost_estimate(args.estimate)
    elif args.daily:
        show_daily_usage(args.daily)
    elif args.reset_daily:
        reset_daily()
    else:
        # Default: show summary
        show_summary()


if __name__ == "__main__":
    main()

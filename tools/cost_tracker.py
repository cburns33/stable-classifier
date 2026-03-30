"""
API Cost Tracker for Stable Classifier
Tracks and warns about potential API costs.

Usage:
    from cost_tracker import CostTracker, track_api_call
"""

import os
import time
from typing import Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime

# Google Places API pricing (as of 2024)
GOOGLE_PLACES_PRICING = {
    "geocoding": {
        "per_request": 0.005,      # $0.005 per request
        "free_quota": 2800,        # 2,800 free requests per day
        "description": "Geocoding API"
    },
    "places_details": {
        "per_request": 0.017,      # $0.017 per request  
        "free_quota": 1000,        # 1,000 free requests per day
        "description": "Places Details API"
    },
    "places_nearby": {
        "per_request": 0.032,      # $0.032 per request
        "free_quota": 1000,        # 1,000 free requests per day
        "description": "Places Nearby Search API"
    },
    "places_textsearch": {
        "per_request": 0.032,      # $0.032 per request
        "free_quota": 1000,        # 1,000 free requests per day
        "description": "Places Text Search API"
    }
}

# Overpass API is free (donations encouraged)
OVERPASS_PRICING = {
    "per_request": 0.0,
    "free_quota": float('inf'),
    "description": "Overpass API (free service)"
}

# Nominatim API is free (rate limited)
NOMINATIM_PRICING = {
    "per_request": 0.0,
    "free_quota": float('inf'), 
    "description": "Nominatim API (free service)"
}


@dataclass
class APICall:
    """Represents a single API call."""
    api_type: str
    endpoint: str
    cost: float
    timestamp: datetime
    was_free: bool = False
    daily_quota_remaining: Optional[int] = None


@dataclass
class DailyUsage:
    """Tracks daily API usage and costs."""
    date: str
    calls_by_type: Dict[str, int] = field(default_factory=dict)
    costs_by_type: Dict[str, float] = field(default_factory=dict)
    total_cost: float = 0.0
    total_calls: int = 0


class CostTracker:
    """Tracks API costs and provides warnings."""
    
    def __init__(self, budget_warning_threshold: float = 5.0, cost_warning_threshold: float = 1.0):
        self.budget_warning_threshold = budget_warning_threshold  # Warn at $5
        self.cost_warning_threshold = cost_warning_threshold      # Warn at $1 per operation
        self.daily_usage: Dict[str, DailyUsage] = {}
        self.session_calls: list[APICall] = []
        self.budget_limit: Optional[float] = None
        
        # Load pricing info
        self.pricing = {
            "geocoding": GOOGLE_PLACES_PRICING["geocoding"],
            "places_details": GOOGLE_PLACES_PRICING["places_details"],
            "places_nearby": GOOGLE_PLACES_PRICING["places_nearby"],
            "places_textsearch": GOOGLE_PLACES_PRICING["places_textsearch"],
            "overpass": OVERPASS_PRICING,
            "nominatim": NOMINATIM_PRICING
        }
    
    def set_budget_limit(self, daily_limit: float):
        """Set a daily budget limit for warnings."""
        self.budget_limit = daily_limit
        print(f"💰 Budget limit set: ${daily_limit:.2f} per day")
    
    def get_api_cost(self, api_type: str) -> tuple[float, bool, Optional[int]]:
        """
        Get the cost for an API call.
        
        Returns:
            (cost, is_free, quota_remaining)
        """
        if api_type not in self.pricing:
            return 0.0, False, None
        
        pricing_info = self.pricing[api_type]
        cost = pricing_info["per_request"]
        free_quota = pricing_info["free_quota"]
        
        # Check if we're within free quota
        today = datetime.now().strftime("%Y-%m-%d")
        usage_today = self.daily_usage.get(today, DailyUsage(date=today))
        calls_today = usage_today.calls_by_type.get(api_type, 0)
        
        quota_remaining = max(0, free_quota - calls_today) if free_quota != float('inf') else None
        is_free = quota_remaining is not None and quota_remaining > 0
        
        return cost, is_free, quota_remaining
    
    def track_call(self, api_type: str, endpoint: str = "") -> bool:
        """
        Track an API call and return whether to proceed.
        
        Returns:
            True if the call should proceed, False if user wants to cancel
        """
        cost, is_free, quota_remaining = self.get_api_cost(api_type)
        
        # Create call record
        call = APICall(
            api_type=api_type,
            endpoint=endpoint,
            cost=0.0 if is_free else cost,
            timestamp=datetime.now(),
            was_free=is_free,
            daily_quota_remaining=quota_remaining
        )
        
        # Update daily usage
        today = datetime.now().strftime("%Y-%m-%d")
        if today not in self.daily_usage:
            self.daily_usage[today] = DailyUsage(date=today)
        
        usage_today = self.daily_usage[today]
        usage_today.calls_by_type[api_type] = usage_today.calls_by_type.get(api_type, 0) + 1
        usage_today.costs_by_type[api_type] = usage_today.costs_by_type.get(api_type, 0.0) + call.cost
        usage_today.total_cost += call.cost
        usage_today.total_calls += 1
        
        self.session_calls.append(call)
        
        # Check for warnings
        return self._check_warnings(call)
    
    def _check_warnings(self, call: APICall) -> bool:
        """Check if we should warn the user about this call."""
        if call.was_free:
            print(f"✅ {self.pricing[call.api_type]['description']} - FREE (quota remaining: {call.daily_quota_remaining})")
            return True
        
        # Check cost warning threshold
        if call.cost >= self.cost_warning_threshold:
            print(f"⚠️ COST WARNING: This {self.pricing[call.api_type]['description']} call costs ${call.cost:.3f}")
            
            # Check daily budget
            today = datetime.now().strftime("%Y-%m-%d")
            daily_total = self.daily_usage[today].total_cost
            
            if self.budget_limit and daily_total + call.cost > self.budget_limit:
                print(f"🚨 BUDGET EXCEEDED: Daily total would be ${daily_total + call.cost:.2f} (limit: ${self.budget_limit:.2f})")
                response = input("Proceed anyway? (y/N): ").strip().lower()
                return response in ['y', 'yes']
            elif daily_total + call.cost > self.budget_warning_threshold:
                print(f"💰 BUDGET WARNING: Daily total would be ${daily_total + call.cost:.2f}")
                response = input("Proceed? (Y/n): ").strip().lower()
                return response not in ['n', 'no']
            else:
                print(f"💸 Cost: ${call.cost:.3f} (daily total: ${daily_total + call.cost:.2f})")
                return True
        else:
            # Low cost, just show info
            today = datetime.now().strftime("%Y-%m-%d")
            daily_total = self.daily_usage[today].total_cost
            print(f"💸 {self.pricing[call.api_type]['description']}: ${call.cost:.3f} (daily total: ${daily_total + call.cost:.2f})")
            return True
    
    def get_session_summary(self) -> Dict[str, any]:
        """Get summary of current session usage."""
        total_cost = sum(call.cost for call in self.session_calls)
        total_calls = len(self.session_calls)
        calls_by_type = {}
        
        for call in self.session_calls:
            calls_by_type[call.api_type] = calls_by_type.get(call.api_type, 0) + 1
        
        return {
            "total_cost": total_cost,
            "total_calls": total_calls,
            "calls_by_type": calls_by_type,
            "free_calls": sum(1 for call in self.session_calls if call.was_free),
            "paid_calls": sum(1 for call in self.session_calls if not call.was_free)
        }
    
    def get_daily_summary(self, date: str = None) -> Optional[DailyUsage]:
        """Get daily usage summary."""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        return self.daily_usage.get(date)
    
    def print_cost_breakdown(self):
        """Print detailed cost breakdown."""
        print("\n" + "="*60)
        print("💰 API COST BREAKDOWN")
        print("="*60)
        
        # Session summary
        session = self.get_session_summary()
        print(f"Session: ${session['total_cost']:.3f} for {session['total_calls']} calls")
        print(f"  Free calls: {session['free_calls']}")
        print(f"  Paid calls: {session['paid_calls']}")
        
        # Daily summary
        today = datetime.now().strftime("%Y-%m-%d")
        daily = self.get_daily_summary(today)
        if daily:
            print(f"Today: ${daily.total_cost:.3f} for {daily.total_calls} calls")
            
            print("\nBy API type:")
            for api_type, cost in daily.costs_by_type.items():
                calls = daily.calls_by_type[api_type]
                desc = self.pricing[api_type]['description']
                print(f"  {desc}: ${cost:.3f} ({calls} calls)")
        
        # Pricing reference
        print("\n📋 PRICING REFERENCE:")
        for api_type, pricing in self.pricing.items():
            if pricing["per_request"] > 0:
                print(f"  {pricing['description']}: ${pricing['per_request']:.3f}/request")
                print(f"    Free quota: {pricing['free_quota']:,}/day")
            else:
                print(f"  {pricing['description']}: FREE")
        
        print("="*60)


# Global cost tracker instance
cost_tracker = CostTracker()


def track_api_call(api_type: str, endpoint: str = "") -> bool:
    """
    Decorator/function to track API calls.
    
    Args:
        api_type: Type of API call (geocoding, places_details, etc.)
        endpoint: API endpoint description
    
    Returns:
        True if call should proceed, False if cancelled
    """
    return cost_tracker.track_call(api_type, endpoint)


def cost_tracker_decorator(api_type: str):
    """Decorator for automatic cost tracking."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            if not track_api_call(api_type):
                raise Exception("API call cancelled by user")
            return func(*args, **kwargs)
        return wrapper
    return decorator


def show_cost_info():
    """Show current cost information."""
    cost_tracker.print_cost_breakdown()


def set_budget_limit(daily_limit: float):
    """Set daily budget limit."""
    cost_tracker.set_budget_limit(daily_limit)

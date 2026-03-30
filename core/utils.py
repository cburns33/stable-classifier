"""
Utility functions for the stable-classifier project.
"""

import time
import logging
import requests
import re
from typing import Callable, Any, Optional, Dict, List, Tuple
from functools import wraps
from config import config


def setup_logging(verbose: bool = False) -> logging.Logger:
    """Set up structured logging for the application."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    return logging.getLogger(__name__)


def retry_on_failure(
    max_retries: int = None,
    delay: float = None,
    backoff_factor: float = 2.0,
    exceptions: tuple = (requests.RequestException, requests.Timeout)
):
    """
    Decorator for retrying functions on failure with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        backoff_factor: Multiplier for exponential backoff
        exceptions: Exception types to catch and retry on
    """
    if max_retries is None:
        max_retries = config.api.max_retries
    if delay is None:
        delay = config.api.retry_delay
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt == max_retries:
                        logging.error(f"Failed after {max_retries} retries: {e}")
                        raise
                    
                    wait_time = delay * (backoff_factor ** attempt)
                    logging.warning(
                        f"Attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {wait_time:.1f} seconds..."
                    )
                    time.sleep(wait_time)
            
            # This should never be reached, but just in case
            if last_exception:
                raise last_exception
            
        return wrapper
    return decorator


def safe_request(
    method: str,
    url: str,
    timeout: int = None,
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, Any]] = None,
    data: Optional[Dict[str, Any]] = None
) -> requests.Response:
    """
    Make a safe HTTP request with proper error handling and timeout.
    
    Args:
        method: HTTP method ('GET', 'POST', etc.)
        url: Request URL
        timeout: Request timeout in seconds
        headers: Request headers
        params: Query parameters
        data: Request body data
    
    Returns:
        requests.Response object
    
    Raises:
        requests.RequestException: On request failure
    """
    if timeout is None:
        timeout = config.api.request_timeout
    
    # Default headers
    default_headers = {
        "User-Agent": config.user_agent
    }
    if headers:
        default_headers.update(headers)
    
    try:
        response = requests.request(
            method=method,
            url=url,
            timeout=timeout,
            headers=default_headers,
            params=params,
            data=data
        )
        response.raise_for_status()
        return response
    except requests.Timeout:
        logging.error(f"Request timeout after {timeout}s: {url}")
        raise
    except requests.ConnectionError:
        logging.error(f"Connection error: {url}")
        raise
    except requests.HTTPError as e:
        logging.error(f"HTTP error {e.response.status_code}: {url}")
        raise
    except requests.RequestException as e:
        logging.error(f"Request failed: {e}")
        raise


def validate_address(address: str) -> Tuple[bool, List[str]]:
    """
    Enhanced address validation using regex patterns.
    
    Args:
        address: Address string to validate
    
    Returns:
        Tuple of (is_valid, list_of_issues)
    """
    issues = []
    
    if not address or not isinstance(address, str):
        issues.append("Address is empty or not a string")
        return False, issues
    
    address = address.strip()
    if len(address) < 5:
        issues.append("Address too short (minimum 5 characters)")
        return False, issues
    
    # US Address pattern validation
    us_pattern = r'^\d+\s+[A-Za-z0-9\s\.]+,\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?$'
    if re.match(us_pattern, address):
        return True, []
    
    # More flexible pattern for international addresses
    flexible_pattern = r'^\d+\s+[A-Za-z0-9\s\.,#-]+[A-Za-z]'
    if re.match(flexible_pattern, address):
        return True, []
    
    # Check for basic components
    words = address.split()
    if len(words) < 2:
        issues.append("Address should have at least 2 parts")
    
    # Look for at least one number (street number or zip code)
    has_number = any(word.isdigit() for word in words)
    if not has_number:
        issues.append("Address should contain at least one number")
    
    # Look for street indicators
    street_indicators = ['st', 'street', 'ave', 'avenue', 'rd', 'road', 'blvd', 'boulevard',
                        'dr', 'drive', 'ln', 'lane', 'ct', 'court', 'pl', 'place',
                        'cir', 'circle', 'way', 'pkwy', 'parkway', 'hwy', 'highway']
    has_street_indicator = any(
        any(indicator in word.lower() for indicator in street_indicators)
        for word in words
    )
    
    if not has_street_indicator:
        issues.append("No street type indicator found (e.g., St, Ave, Rd)")
    
    return len(issues) == 0, issues


def validate_city(city: str) -> Tuple[bool, List[str]]:
    """
    Enhanced validation for city/metro names.
    
    Args:
        city: City name to validate
    
    Returns:
        Tuple of (is_valid, list_of_issues)
    """
    issues = []
    
    if not city or not isinstance(city, str):
        issues.append("City name is empty or not a string")
        return False, issues
    
    city = city.strip()
    if len(city) < 2:
        issues.append("City name too short (minimum 2 characters)")
        return False, issues
    
    # Should contain at least one letter
    if not any(c.isalpha() for c in city):
        issues.append("City name must contain at least one letter")
        return False, issues
    
    # Check for common patterns
    # City, State pattern
    city_state_pattern = r'^[A-Za-z\s\-\.]+,\s*[A-Za-z\s\-\.]+$'
    if re.match(city_state_pattern, city):
        return True, []
    
    # Just city name
    city_pattern = r'^[A-Za-z\s\-\.'']+$'
    if re.match(city_pattern, city):
        return True, []
    
    issues.append("City name contains invalid characters")
    return False, issues


def validate_api_key(api_key: str) -> Tuple[bool, List[str]]:
    """
    Validate Google Places API key format.
    
    Args:
        api_key: API key string to validate
    
    Returns:
        Tuple of (is_valid, list_of_issues)
    """
    issues = []
    
    if not api_key or not isinstance(api_key, str):
        issues.append("API key is empty or not a string")
        return False, issues
    
    api_key = api_key.strip()
    
    # Google API keys are typically 39 characters long and alphanumeric
    if len(api_key) < 20:
        issues.append("API key too short (should be at least 20 characters)")
    
    if len(api_key) > 100:
        issues.append("API key too long (should be less than 100 characters)")
    
    # Should be alphanumeric with some special characters
    valid_pattern = r'^[A-Za-z0-9_\-]+$'
    if not re.match(valid_pattern, api_key):
        issues.append("API key contains invalid characters")
    
    # Check for placeholder values
    placeholders = ['your_api_key_here', 'api_key', 'test', 'demo', 'example']
    if api_key.lower() in placeholders:
        issues.append("API key appears to be a placeholder value")
    
    return len(issues) == 0, issues


def validate_csv_format(filepath: str, required_columns: List[str] = None) -> Tuple[bool, List[str]]:
    """
    Validate CSV file format and required columns.
    
    Args:
        filepath: Path to CSV file
        required_columns: List of required column names
    
    Returns:
        Tuple of (is_valid, list_of_issues)
    """
    issues = []
    
    if not os.path.exists(filepath):
        issues.append(f"File not found: {filepath}")
        return False, issues
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            # Try to read first few lines to validate format
            reader = csv.reader(f)
            
            # Check if file is empty
            first_line = next(reader, None)
            if first_line is None:
                issues.append("CSV file is empty")
                return False, issues
            
            # Check if it has headers (assume first row are headers)
            headers = first_line
            if not headers:
                issues.append("CSV file has no headers")
                return False, issues
            
            # Check for required columns
            if required_columns:
                missing_columns = []
                headers_lower = [h.lower().strip() for h in headers]
                for required_col in required_columns:
                    if required_col.lower() not in headers_lower:
                        missing_columns.append(required_col)
                
                if missing_columns:
                    issues.append(f"Missing required columns: {', '.join(missing_columns)}")
                    issues.append(f"Found columns: {', '.join(headers)}")
            
            # Check if we have data rows
            data_row = next(reader, None)
            if data_row is None:
                issues.append("CSV file has headers but no data rows")
                return False, issues
            
            # Check if data row has same number of columns as headers
            if len(data_row) != len(headers):
                issues.append(f"Data row has {len(data_row)} columns but headers have {len(headers)} columns")
            
    except UnicodeDecodeError:
        issues.append("CSV file encoding issue - try saving as UTF-8")
    except csv.Error as e:
        issues.append(f"CSV parsing error: {e}")
    except Exception as e:
        issues.append(f"Unexpected error reading CSV: {e}")
    
    return len(issues) == 0, issues


def validate_csv_data(filepath: str, address_column: str = "address") -> Tuple[bool, List[str]]:
    """
    Validate CSV data content and check for common issues.
    
    Args:
        filepath: Path to CSV file
        address_column: Name of the address column
    
    Returns:
        Tuple of (is_valid, list_of_issues)
    """
    issues = []
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            # Find the address column
            address_col = None
            for header in reader.fieldnames or []:
                if header.lower().strip() == address_column.lower():
                    address_col = header
                    break
            
            if not address_col:
                issues.append(f"Address column '{address_column}' not found")
                issues.append(f"Available columns: {', '.join(reader.fieldnames or [])}")
                return False, issues
            
            # Validate addresses
            empty_addresses = 0
            invalid_addresses = 0
            total_rows = 0
            
            for row_num, row in enumerate(reader, start=2):  # Start at 2 since header is row 1
                total_rows += 1
                address = row.get(address_col, "").strip()
                
                if not address:
                    empty_addresses += 1
                    continue
                
                is_valid, addr_issues = validate_address(address)
                if not is_valid:
                    invalid_addresses += 1
                    if len(issues) < 10:  # Limit the number of specific issues reported
                        issues.append(f"Row {row_num}: {'; '.join(addr_issues)}")
            
            if total_rows == 0:
                issues.append("No data rows found in CSV")
            else:
                if empty_addresses > 0:
                    issues.append(f"{empty_addresses} rows have empty addresses ({empty_addresses/total_rows*100:.1f}%)")
                
                if invalid_addresses > 0:
                    issues.append(f"{invalid_addresses} rows have invalid addresses ({invalid_addresses/total_rows*100:.1f}%)")
    
    except Exception as e:
        issues.append(f"Error validating CSV data: {e}")
    
    return len(issues) == 0, issues


def format_error_message(error: Exception, context: str = "") -> str:
    """
    Format a user-friendly error message.
    
    Args:
        error: The exception that occurred
        context: Additional context about what was happening
    
    Returns:
        Formatted error message
    """
    base_msg = f"Error: {str(error)}"
    if context:
        return f"{context} - {base_msg}"
    return base_msg


def create_progress_callback(total: int, description: str = "Processing"):
    """
    Create a progress tracking callback function.
    
    Args:
        total: Total number of items to process
        description: Description of what's being processed
    
    Returns:
        Callback function that takes (current, item_info) arguments
    """
    def progress_callback(current: int, item_info: str = ""):
        percentage = (current / total) * 100
        msg = f"{description}: {current}/{total} ({percentage:.1f}%)"
        if item_info:
            msg += f" - {item_info}"
        logging.info(msg)
    
    return progress_callback

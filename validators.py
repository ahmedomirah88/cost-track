"""
Input validation functions for Cement Lab Cost Tracker
"""

import re
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


def validate_price(price: str) -> Tuple[bool, str]:
    """
    Validate chemical price input.
    
    Args:
        price: Price string to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        price_float = float(price)
        if price_float < 0:
            return False, "Price cannot be negative"
        if price_float > 999999.99:
            return False, "Price is too high (max: 999999.99)"
        return True, ""
    except ValueError:
        return False, "Price must be a valid number"


def validate_quantity(quantity: str) -> Tuple[bool, str]:
    """
    Validate chemical quantity input.
    
    Args:
        quantity: Quantity string to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        qty = float(quantity)
        if qty <= 0:
            return False, "Quantity must be positive"
        if qty > 999999.99:
            return False, "Quantity is too high"
        return True, ""
    except ValueError:
        return False, "Quantity must be a valid number"


def validate_tests_per_unit(value: str) -> Tuple[bool, str]:
    """
    Validate tests per unit input.
    
    Args:
        value: Tests per unit string to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        tpu = float(value)
        if tpu <= 0:
            return False, "Tests per unit must be positive"
        if tpu > 100000:
            return False, "Tests per unit is unreasonably high"
        return True, ""
    except ValueError:
        return False, "Tests per unit must be a valid number"


def validate_username(username: str) -> Tuple[bool, str]:
    """
    Validate username for registration.
    
    Args:
        username: Username to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not username or len(username.strip()) == 0:
        return False, "Username cannot be empty"
    
    if len(username) < 3:
        return False, "Username must be at least 3 characters"
    
    if len(username) > 50:
        return False, "Username must be at most 50 characters"
    
    # Allow alphanumeric, underscore, and hyphen
    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        return False, "Username can only contain letters, numbers, underscore, and hyphen"
    
    return True, ""


def validate_password(password: str) -> Tuple[bool, str]:
    """
    Validate password strength.
    
    Args:
        password: Password to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not password:
        return False, "Password cannot be empty"
    
    if len(password) < 6:
        return False, "Password must be at least 6 characters"
    
    if len(password) > 100:
        return False, "Password is too long"
    
    # Check for at least one uppercase letter
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    # Check for at least one lowercase letter
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    # Check for at least one digit
    if not re.search(r'\d', password):
        return False, "Password must contain at least one digit"
    
    return True, ""


def validate_test_name(name: str) -> Tuple[bool, str]:
    """
    Validate test name input.
    
    Args:
        name: Test name to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not name or len(name.strip()) == 0:
        return False, "Test name cannot be empty"
    
    if len(name) < 3:
        return False, "Test name must be at least 3 characters"
    
    if len(name) > 100:
        return False, "Test name must be at most 100 characters"
    
    return True, ""


def validate_chemical_name(name: str) -> Tuple[bool, str]:
    """
    Validate chemical name input.
    
    Args:
        name: Chemical name to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not name or len(name.strip()) == 0:
        return False, "Chemical name cannot be empty"
    
    if len(name) < 2:
        return False, "Chemical name must be at least 2 characters"
    
    if len(name) > 100:
        return False, "Chemical name must be at most 100 characters"
    
    return True, ""


def validate_inflation_rate(rate: str) -> Tuple[bool, str]:
    """
    Validate inflation rate input.
    
    Args:
        rate: Inflation rate as string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        rate_float = float(rate)
        if rate_float < -100:
            return False, "Inflation rate cannot be less than -100%"
        if rate_float > 1000:
            return False, "Inflation rate cannot exceed 1000%"
        return True, ""
    except ValueError:
        return False, "Inflation rate must be a valid number"


def validate_num_tests(num: str) -> Tuple[bool, str]:
    """
    Validate number of tests input.
    
    Args:
        num: Number of tests as string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        num_int = int(num)
        if num_int < 1:
            return False, "Number of tests must be at least 1"
        if num_int > 10000:
            return False, "Number of tests cannot exceed 10000"
        return True, ""
    except ValueError:
        return False, "Number of tests must be a valid integer"


def validate_currency_value(value: str) -> Tuple[bool, str]:
    """
    Validate currency value input (EGP).
    
    Args:
        value: Currency value as string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        val = float(value)
        if val < 0:
            return False, "Cost cannot be negative"
        if val > 999999.99:
            return False, "Cost is too high"
        return True, ""
    except ValueError:
        return False, "Cost must be a valid number"


def validate_date_format(date_str: str) -> Tuple[bool, str]:
    """
    Validate date format (YYYY-MM-DD).
    
    Args:
        date_str: Date string to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    pattern = r'^\d{4}-\d{2}-\d{2}$'
    if not re.match(pattern, date_str):
        return False, "Date must be in YYYY-MM-DD format"
    
    try:
        year, month, day = map(int, date_str.split('-'))
        if month < 1 or month > 12:
            return False, "Month must be between 1 and 12"
        if day < 1 or day > 31:
            return False, "Day must be between 1 and 31"
        return True, ""
    except ValueError:
        return False, "Invalid date values"

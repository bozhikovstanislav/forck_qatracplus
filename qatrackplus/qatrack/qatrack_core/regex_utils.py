"""
Optimized regex patterns for QATrack+ applications.

This module contains pre-compiled, optimized regular expressions used across
the application to improve performance and reduce redundancy.
"""

import re

# Optimized RGB color value pattern (0-255)
# Uses non-capturing groups and efficient ordering for better performance
RGB_255_PATTERN = r'(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)'

# RGBA color validation pattern
RGBA_COLOR_RE = re.compile(
    rf'^rgba\({RGB_255_PATTERN},{RGB_255_PATTERN},{RGB_255_PATTERN},'
    r'(?:0(?:\.\d{1,2})?|1)\)$'
)

# Variable name validation (starts with letter or underscore, followed by alphanumeric or underscore)
VARIABLE_NAME_RE = re.compile(r'^[a-zA-Z_][0-9a-zA-Z_]*$')

# Result line pattern for calculation procedures
RESULT_LINE_RE = re.compile(r'^\s*result\s*=.*', re.MULTILINE)

# Base64 validation pattern - maintains original validation logic with better structure
BASE64_RE = re.compile(r'^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$')

# Script tag extraction pattern
SCRIPT_TAG_RE = re.compile(r'(<script[^>]*>([\s\S]+?)</script>)', re.IGNORECASE)

# Django admin form field patterns
TEST_MEMBERSHIP_FIELD_RE = re.compile(r'^testlistmembership_set-\d+-test$')
CHILD_FIELD_RE = re.compile(r'^children-\d+-child$')

# Service report reference pattern (case insensitive)
SERVICE_REPORT_REF_RE = re.compile(r'(?:SR|report)\s*#?\s*(\d+)', re.IGNORECASE)

# Name cleaning pattern (removes punctuation and multiple spaces)
NAME_CLEANUP_RE = re.compile(r'[,.()\/\s]+')

# Digit removal pattern (for removing numbers from field names)
DIGIT_REMOVAL_RE = re.compile(r'\d+')

# URL pattern extraction
URL_EXTRACTION_RE = re.compile(r'(?P<url>https?://[^\s]+)')


def validate_rgba_color(color_string):
    """
    Validate RGBA color string format.
    
    Args:
        color_string (str): Color string to validate
        
    Returns:
        bool: True if valid RGBA format, False otherwise
    """
    return bool(RGBA_COLOR_RE.match(color_string))


def extract_script_content(html_string):
    """
    Extract script tag and its content from HTML string.
    
    Args:
        html_string (str): HTML string potentially containing script tags
        
    Returns:
        tuple: (full_script_tag, script_content) or (None, None) if not found
    """
    match = SCRIPT_TAG_RE.search(html_string)
    if match:
        return match.group(1), match.group(2)
    return None, None


def clean_name(name_string):
    """
    Clean name string by replacing punctuation and multiple spaces with single space.
    
    Args:
        name_string (str): Name string to clean
        
    Returns:
        str: Cleaned name string
    """
    return NAME_CLEANUP_RE.sub(' ', name_string).strip()


def remove_digits(text):
    """
    Remove all digits from text.
    
    Args:
        text (str): Text to process
        
    Returns:
        str: Text with digits removed
    """
    return DIGIT_REMOVAL_RE.sub('', text)


def extract_service_report_id(text):
    """
    Extract service report ID from text.
    
    Args:
        text (str): Text potentially containing service report reference
        
    Returns:
        str or None: Service report ID if found, None otherwise
    """
    match = SERVICE_REPORT_REF_RE.search(text)
    return match.group(1) if match else None


def is_valid_variable_name(name):
    """
    Check if string is a valid variable name.
    
    Args:
        name (str): Variable name to validate
        
    Returns:
        bool: True if valid variable name, False otherwise
    """
    return bool(VARIABLE_NAME_RE.match(name))


def is_base64(text):
    """
    Check if string is valid Base64 encoded.
    
    Args:
        text (str): String to validate
        
    Returns:
        bool: True if valid Base64, False otherwise
    """
    return bool(BASE64_RE.match(text))
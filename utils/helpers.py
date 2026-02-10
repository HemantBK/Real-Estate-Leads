import re
from typing import Optional


def extract_phone(text: str) -> Optional[str]:
    """Extract first US phone number from text."""
    if not text:
        return None
    patterns = [
        r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
        r'\d{3}[-.\s]\d{3}[-.\s]\d{4}',
        r'\d{10}',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            digits = re.sub(r'\D', '', match.group())
            if len(digits) == 10:
                return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
            elif len(digits) == 11 and digits[0] == '1':
                return f"({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    return None


def extract_email(text: str) -> Optional[str]:
    """Extract first email address from text."""
    if not text:
        return None
    match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    return match.group() if match else None


def clean_price(price_str: str) -> Optional[float]:
    """Parse price string to float. e.g. '$450,000' -> 450000.0"""
    if not price_str:
        return None
    cleaned = re.sub(r'[^\d.]', '', str(price_str))
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def truncate_text(text: str, max_length: int = 500) -> str:
    """Truncate text to max_length with ellipsis."""
    if not text or len(text) <= max_length:
        return text or ""
    return text[:max_length] + "..."

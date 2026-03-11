"""
Salary parsing utilities.
Extracts structured salary data from raw salary strings.
"""

import re
from typing import Dict, Optional, Tuple


class SalaryParser:
    """Parse salary information from raw strings."""
    
    # Currency symbols and codes
    CURRENCY_SYMBOLS = {
        "£": "GBP",
        "$": "USD",
        "€": "EUR",
        "₹": "INR"
    }
    
    # Common salary period indicators
    PERIOD_INDICATORS = {
        "per annum": "year",
        "p.a.": "year",
        "pa": "year",
        "per year": "year",
        "annually": "year",
        "per month": "month",
        "per hour": "hour",
        "p/h": "hour",
        "hourly": "hour"
    }
    
    @classmethod
    def parse(cls, salary_str: Optional[str]) -> Dict[str, Optional[float]]:
        """
        Parse salary string and extract min, max, and currency.
        
        Args:
            salary_str: Raw salary string (e.g., "£30,000 - £45,000 per annum")
        
        Returns:
            Dict with salary_min, salary_max, salary_currency, salary_raw
        """
        if not salary_str or salary_str.lower() in ["not listed", "competitive", "n/a", ""]:
            return {
                "salary_min": None,
                "salary_max": None,
                "salary_currency": "GBP",
                "salary_raw": salary_str
            }
        
        # Detect currency
        currency = cls._detect_currency(salary_str)
        
        # Normalize the string
        normalized = cls._normalize_salary_string(salary_str)
        
        # Extract numbers
        numbers = cls._extract_numbers(normalized)
        
        if not numbers:
            return {
                "salary_min": None,
                "salary_max": None,
                "salary_currency": currency,
                "salary_raw": salary_str
            }
        
        # Determine if it's a range or single value
        if len(numbers) >= 2:
            salary_min = min(numbers[0], numbers[1])
            salary_max = max(numbers[0], numbers[1])
        else:
            salary_min = numbers[0]
            salary_max = numbers[0]
        
        # Convert hourly/monthly to annual if needed
        period = cls._detect_period(salary_str)
        if period == "hour":
            # Assume 40 hours/week, 52 weeks/year
            salary_min = salary_min * 40 * 52 if salary_min else None
            salary_max = salary_max * 40 * 52 if salary_max else None
        elif period == "month":
            # 12 months
            salary_min = salary_min * 12 if salary_min else None
            salary_max = salary_max * 12 if salary_max else None
        
        return {
            "salary_min": salary_min,
            "salary_max": salary_max,
            "salary_currency": currency,
            "salary_raw": salary_str
        }
    
    @classmethod
    def _detect_currency(cls, salary_str: str) -> str:
        """Detect currency from salary string."""
        for symbol, code in cls.CURRENCY_SYMBOLS.items():
            if symbol in salary_str:
                return code
        
        # Check for currency codes (GBP, USD, EUR, etc.)
        currency_code_match = re.search(r'\b(GBP|USD|EUR|INR|AUD|CAD)\b', salary_str, re.IGNORECASE)
        if currency_code_match:
            return currency_code_match.group(1).upper()
        
        # Default to GBP (UK market)
        return "GBP"
    
    @classmethod
    def _normalize_salary_string(cls, salary_str: str) -> str:
        """Normalize salary string for parsing."""
        # Remove currency symbols
        normalized = salary_str
        for symbol in cls.CURRENCY_SYMBOLS.keys():
            normalized = normalized.replace(symbol, "")
        
        # Replace common separators
        normalized = normalized.replace(",", "")
        normalized = normalized.replace("k", "000")
        normalized = normalized.replace("K", "000")
        
        return normalized
    
    @classmethod
    def _extract_numbers(cls, salary_str: str) -> list:
        """Extract numerical values from salary string."""
        # Find all numbers (including decimals)
        numbers = re.findall(r'\d+(?:\.\d+)?', salary_str)
        return [float(n) for n in numbers]
    
    @classmethod
    def _detect_period(cls, salary_str: str) -> str:
        """Detect salary period (year, month, hour)."""
        salary_lower = salary_str.lower()
        
        for indicator, period in cls.PERIOD_INDICATORS.items():
            if indicator in salary_lower:
                return period
        
        # Default to year
        return "year"
    
    @classmethod
    def format_salary_range(cls, salary_min: Optional[float], salary_max: Optional[float], currency: str = "GBP") -> str:
        """
        Format salary range for display.
        
        Args:
            salary_min: Minimum salary
            salary_max: Maximum salary
            currency: Currency code
        
        Returns:
            Formatted string (e.g., "£30,000 - £45,000")
        """
        if salary_min is None and salary_max is None:
            return "Not listed"
        
        currency_symbol = {
            "GBP": "£",
            "USD": "$",
            "EUR": "€",
            "INR": "₹"
        }.get(currency, currency + " ")
        
        if salary_min and salary_max and salary_min != salary_max:
            return f"{currency_symbol}{salary_min:,.0f} - {currency_symbol}{salary_max:,.0f}"
        elif salary_min:
            return f"{currency_symbol}{salary_min:,.0f}"
        elif salary_max:
            return f"{currency_symbol}{salary_max:,.0f}"
        else:
            return "Not listed"

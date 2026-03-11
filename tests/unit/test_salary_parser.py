"""
Test salary parsing utility.
"""

import pytest
from src.utils.salary_parser import SalaryParser


class TestSalaryParser:
    """Test cases for salary parsing."""
    
    def test_parse_uk_salary_range(self):
        """Test parsing UK salary range."""
        result = SalaryParser.parse("£30,000 - £45,000 per annum")
        
        assert result["salary_min"] == 30000
        assert result["salary_max"] == 45000
        assert result["salary_currency"] == "GBP"
    
    def test_parse_k_notation(self):
        """Test parsing with k notation."""
        result = SalaryParser.parse("£50k - £70k per annum")
        
        assert result["salary_min"] == 50000
        assert result["salary_max"] == 70000
        assert result["salary_currency"] == "GBP"
    
    def test_parse_hourly_rate(self):
        """Test parsing hourly rate and converting to annual."""
        result = SalaryParser.parse("£15 - £20 per hour")
        
        # 40 hours/week * 52 weeks = 2080 hours/year
        assert result["salary_min"] == 15 * 40 * 52
        assert result["salary_max"] == 20 * 40 * 52
        assert result["salary_currency"] == "GBP"
    
    def test_parse_monthly_salary(self):
        """Test parsing monthly salary."""
        result = SalaryParser.parse("£3000 - £4000 per month")
        
        assert result["salary_min"] == 3000 * 12
        assert result["salary_max"] == 4000 * 12
        assert result["salary_currency"] == "GBP"
    
    def test_parse_single_value(self):
        """Test parsing single salary value."""
        result = SalaryParser.parse("£50,000")
        
        assert result["salary_min"] == 50000
        assert result["salary_max"] == 50000
        assert result["salary_currency"] == "GBP"
    
    def test_parse_usd_salary(self):
        """Test parsing USD salary."""
        result = SalaryParser.parse("$80,000 - $120,000 per year")
        
        assert result["salary_min"] == 80000
        assert result["salary_max"] == 120000
        assert result["salary_currency"] == "USD"
    
    def test_parse_not_listed(self):
        """Test parsing 'Not listed' salary."""
        result = SalaryParser.parse("Not listed")
        
        assert result["salary_min"] is None
        assert result["salary_max"] is None
        assert result["salary_currency"] == "GBP"
    
    def test_parse_competitive(self):
        """Test parsing 'Competitive' salary."""
        result = SalaryParser.parse("Competitive")
        
        assert result["salary_min"] is None
        assert result["salary_max"] is None
    
    def test_format_salary_range(self):
        """Test formatting salary range."""
        formatted = SalaryParser.format_salary_range(30000, 45000, "GBP")
        assert formatted == "£30,000 - £45,000"
    
    def test_format_single_salary(self):
        """Test formatting single salary."""
        formatted = SalaryParser.format_salary_range(50000, 50000, "GBP")
        assert formatted == "£50,000"
    
    def test_format_no_salary(self):
        """Test formatting when no salary."""
        formatted = SalaryParser.format_salary_range(None, None, "GBP")
        assert formatted == "Not listed"

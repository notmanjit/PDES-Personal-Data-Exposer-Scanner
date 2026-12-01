import pytest
from backend.app.detectors.validators import (
    luhn_checksum,
    verhoeff_checksum,
    ssn_validator,
    pan_validator,
    phone_validator,
    calculate_shannon_entropy,
    is_high_entropy_secret
)


def test_luhn_algorithm():
    # Valid credit cards
    assert luhn_checksum("4532015112830366") is True
    assert luhn_checksum("4532-0151-1283-0366") is True
    assert luhn_checksum("5424180123456789") is True
    assert luhn_checksum("378282246310005") is True  # Amex

    # Invalid credit cards
    assert luhn_checksum("4532015112830367") is False
    assert luhn_checksum("1234567812345678") is False
    assert luhn_checksum("123") is False


def test_ssn_validator():
    assert ssn_validator("123-45-6789") is True
    assert ssn_validator("219-45-6789") is True
    
    # Area 000 or 666 or 900+ is invalid
    assert ssn_validator("000-45-6789") is False
    assert ssn_validator("666-45-6789") is False
    assert ssn_validator("901-45-6789") is False
    # Group 00 is invalid
    assert ssn_validator("123-00-6789") is False
    # Serial 0000 is invalid
    assert ssn_validator("123-45-0000") is False


def test_pan_validator():
    # Indian PAN: 5 letters, 4 digits, 1 letter (4th letter status)
    assert pan_validator("ABCDE1234F") is False  # 4th char 'D' is not standard entity
    assert pan_validator("ABCPE1234F") is True   # P = Person
    assert pan_validator("ABCCE1234F") is True   # C = Company
    assert pan_validator("INVALID") is False


def test_phone_validator():
    assert phone_validator("+1-202-555-0143") is True
    assert phone_validator("+91 98765 43210") is True
    # Too short or repeated digits
    assert phone_validator("1234") is False
    assert phone_validator("0000000000") is False


def test_shannon_entropy():
    # High entropy random strings vs low entropy
    low_ent = calculate_shannon_entropy("aaaaaaaaaaaaaaaaaaaa")
    assert low_ent == 0.0

    high_ent = calculate_shannon_entropy("wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
    assert high_ent > 4.0
    assert is_high_entropy_secret("wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY") is True
    assert is_high_entropy_secret("simplepassword") is False

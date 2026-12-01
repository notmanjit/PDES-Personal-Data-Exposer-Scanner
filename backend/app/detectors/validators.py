import math
import re
from typing import Optional


def luhn_checksum(card_number: str) -> bool:
    """Validate credit card number using Luhn algorithm (mod 10). (FR-2.4)"""
    digits = [int(c) for c in card_number if c.isdigit()]
    if len(digits) < 13 or len(digits) > 19:
        return False
    
    checksum = 0
    # Process from right to left
    reverse_digits = digits[::-1]
    for i, digit in enumerate(reverse_digits):
        if i % 2 == 1:
            doubled = digit * 2
            checksum += (doubled - 9) if doubled > 9 else doubled
        else:
            checksum += digit
            
    return checksum % 10 == 0


# Verhoeff algorithm multiplication and permutation tables (FR-2.3 for Aadhaar)
_verhoeff_d = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
]

_verhoeff_p = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
]

_verhoeff_inv = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_checksum(num_str: str) -> bool:
    """Validate 12-digit Indian Aadhaar number using Verhoeff algorithm. (FR-2.3)"""
    digits = [int(c) for c in num_str if c.isdigit()]
    if len(digits) != 12:
        return False
    # Aadhaar must not start with 0 or 1
    if digits[0] in (0, 1):
        return False
        
    c = 0
    # Process from right to left
    rev = digits[::-1]
    for i, digit in enumerate(rev):
        c = _verhoeff_d[c][_verhoeff_p[i % 8][digit]]
    return c == 0


def ssn_validator(ssn_str: str) -> bool:
    """Validate US SSN: 9 digits, no area 000, 666, 900-999; no group 00; no serial 0000. (FR-2.3)"""
    cleaned = re.sub(r"[-\s]", "", ssn_str)
    if len(cleaned) != 9 or not cleaned.isdigit():
        return False
    area = int(cleaned[:3])
    group = int(cleaned[3:5])
    serial = int(cleaned[5:])
    if area == 0 or area == 666 or (900 <= area <= 999):
        return False
    if group == 0 or serial == 0:
        return False
    return True


def pan_validator(pan_str: str) -> bool:
    """Validate Indian PAN card format: 5 letters, 4 digits, 1 letter. (FR-2.3)"""
    clean = pan_str.strip().upper()
    if len(clean) != 10:
        return False
    # 4th character represents status: P (person), C (company), H (HUF), F (firm), A (AOP), T (trust), etc.
    if clean[3] not in "PCHFATBLJG":
        return False
    return bool(re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$", clean))


def phone_validator(phone_str: str) -> bool:
    """Validate that candidate contains sufficient digits to be a legitimate phone number. (FR-2.2)"""
    digits = re.sub(r"\D", "", phone_str)
    # Most international phones have 7 to 15 digits
    if len(digits) < 7 or len(digits) > 15:
        return False
    # Filter out repeated numbers like 0000000000 or 1111111111
    if len(set(digits)) <= 2:
        return False
    return True


def calculate_shannon_entropy(data: str) -> float:
    """Calculate Shannon entropy of a string to detect high-entropy secrets. (FR-2.5)"""
    if not data:
        return 0.0
    entropy = 0.0
    length = len(data)
    char_counts = {}
    for char in data:
        char_counts[char] = char_counts.get(char, 0) + 1
    for count in char_counts.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy


def is_high_entropy_secret(candidate: str, min_length: int = 16, min_entropy: float = 4.2) -> bool:
    """Returns True if string meets criteria for high-entropy credential."""
    if len(candidate) < min_length:
        return False
    # Ignore strings with too much whitespace
    if " " in candidate:
        return False

    # Ignore Subresource Integrity (SRI) hashes and package-lock integrity (FR-2.5)
    # e.g., sha384-QWTKZyjp..., sha512-..., sha256-...
    cand_lower = candidate.lower()
    if cand_lower.startswith(("sha256-", "sha384-", "sha512-", "sha1-")):
        return False

    # Ignore UUIDs / standard GUIDs
    if re.match(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', cand_lower):
        return False

    # Ignore pure hex strings that look like git commit or sha256 checksums without secret context
    if re.match(r'^[0-9a-f]{32,64}$', cand_lower):
        return False

    # Require mixture of characters or high entropy
    entropy = calculate_shannon_entropy(candidate)
    return entropy >= min_entropy


VALIDATOR_MAP = {
    "luhn": luhn_checksum,
    "verhoeff": verhoeff_checksum,
    "ssn": ssn_validator,
    "pan": pan_validator,
    "phone": phone_validator
}


def run_validator(validator_name: Optional[str], value: str) -> bool:
    """Execute validator function by name if registered."""
    if not validator_name:
        return True
    validator = VALIDATOR_MAP.get(validator_name)
    if validator:
        return validator(value)
    return True

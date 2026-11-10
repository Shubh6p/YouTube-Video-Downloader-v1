"""Safe filename sanitization for cross-platform filesystems."""

import re
import unicodedata

# Reserved Windows filenames (case-insensitive)
RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}

# Illegal filesystem characters: <>:"/\|?* and control characters
ILLEGAL_CHARS_REGEX = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f-\x9f]')


def sanitize_filename(name: str, max_len: int = 150) -> str:
    """
    Sanitize filename for safe cross-platform saving per specification 5.9:
    1. Unicode normalisation (NFKC).
    2. Strip illegal characters (<>:"/\\|?* and controls).
    3. Collapse whitespace and strip leading/trailing spaces and dots.
    4. Guard against Windows reserved names (CON, NUL, COM1, etc.).
    5. Fallback to 'video' if resulting name is empty.
    6. Truncate cleanly up to max_len.
    """
    if not name:
        return "video"

    # NFKC normalisation
    s = unicodedata.normalize("NFKC", name)

    # Remove illegal characters
    s = ILLEGAL_CHARS_REGEX.sub(" ", s)

    # Collapse multiple spaces into one
    s = re.sub(r"\s+", " ", s).strip()

    # Strip trailing dots and spaces
    s = s.strip(". ")

    # Check for reserved filenames
    upper_base = s.split(".")[0].upper()
    if upper_base in RESERVED_NAMES:
        s = f"_{s}"

    if not s:
        s = "video"

    # Truncate cleanly up to max_len
    if len(s) > max_len:
        s = s[:max_len].strip(". ")

    return s or "video"


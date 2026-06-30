import re
from datetime import datetime

# Skills normalization mapping
SKILL_MAP = {
    "reactjs": "React",
    "react.js": "React",
    "react js": "React",
    "react": "React",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "node js": "Node.js",
    "node": "Node.js",
    "python3": "Python",
    "python": "Python",
    "py": "Python",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "aws": "AWS",
    "amazon web services": "AWS",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "django framework": "Django",
    "django": "Django",
    "css3": "CSS",
    "css": "CSS",
    "html5": "HTML",
    "html": "HTML",
    "excel": "Excel",
    "ms excel": "Excel",
    "sql": "SQL",
    "tableau": "Tableau",
}

# Country normalization mapping
COUNTRY_MAP = {
    "united states": "US",
    "us": "US",
    "usa": "US",
    "united states of america": "US",
    "india": "IN",
    "in": "IN",
    "ind": "IN",
    "united kingdom": "GB",
    "uk": "GB",
    "gb": "GB",
    "great britain": "GB",
    "canada": "CA",
    "ca": "CA",
    "germany": "DE",
    "de": "DE",
}

MONTH_MAP = {
    "jan": "01", "january": "01",
    "feb": "02", "february": "02",
    "mar": "03", "march": "03",
    "apr": "04", "april": "04",
    "may": "05",
    "jun": "06", "june": "06",
    "jul": "07", "july": "07",
    "aug": "08", "august": "08",
    "sep": "09", "september": "09",
    "oct": "10", "october": "10",
    "nov": "11", "november": "11",
    "dec": "12", "december": "12"
}

def normalize_phone(phone: str) -> str:
    """Normalize phone to E.164 format (e.g., +15551234567)."""
    if not phone:
        return ""
    
    phone_clean = phone.strip()
    has_plus = phone_clean.startswith("+")
    
    # Strip non-digits
    digits = "".join(c for c in phone_clean if c.isdigit())
    
    if not digits:
        return ""
        
    if has_plus:
        return f"+{digits}"
    elif len(digits) == 10:
        # Default to US prefix +1
        return f"+1{digits}"
    else:
        # Just prepend + if it looks like a full number
        return f"+{digits}"

def normalize_date(date_str: str) -> str:
    """Normalize various date formats to YYYY-MM."""
    if not date_str:
        return ""
    
    date_clean = date_str.strip().lower()
    
    if date_clean in ("present", "current", "now"):
        # We can represent present as the current date or empty string, let's keep "Present" or standard
        return "Present"

    # Match YYYY-MM-DD or YYYY-MM
    match_ymd = re.match(r"^(\d{4})[-\/](\d{1,2})(?:[-\/](\d{1,2}))?$", date_clean)
    if match_ymd:
        year = match_ymd.group(1)
        month = f"{int(match_ymd.group(2)):02d}"
        return f"{year}-{month}"
    
    # Match YYYY
    match_year = re.match(r"^(\d{4})$", date_clean)
    if match_year:
        return f"{match_year.group(1)}-01"
    
    # Match "Month YYYY" or "Mon YYYY" or "Month, YYYY"
    # e.g., "June 2023", "Jun 2023", "June, 2023"
    match_month_year = re.match(r"^([a-z]+)\s*,?\s*(\d{4})$", date_clean)
    if match_month_year:
        month_str = match_month_year.group(1)
        year = match_month_year.group(2)
        month_num = MONTH_MAP.get(month_str)
        if month_num:
            return f"{year}-{month_num}"
            
    # Try generic parsing fallback
    for fmt in ("%Y-%m-%d", "%Y-%m", "%m/%Y", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(date_str.strip(), fmt)
            return dt.strftime("%Y-%m")
        except ValueError:
            pass

    return date_str.strip()  # Return as-is if unparseable

def normalize_skill(skill: str) -> str:
    """Normalize skill name using canonical dictionary mapping."""
    if not skill:
        return ""
    
    skill_clean = skill.strip().lower()
    if skill_clean in SKILL_MAP:
        return SKILL_MAP[skill_clean]
    
    # Title case as a fallback
    return skill.strip()

def normalize_country(country: str) -> str:
    """Normalize country to ISO-3166 alpha-2 format."""
    if not country:
        return ""
        
    country_clean = country.strip().lower()
    if country_clean in COUNTRY_MAP:
        return COUNTRY_MAP[country_clean]
        
    # Check if already in ISO format
    if len(country.strip()) == 2 and country.strip().isalpha():
        return country.strip().upper()
        
    return country.strip()

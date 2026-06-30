import csv
from typing import List, Dict
from src.parsers.base import BaseParser
from src.models import Candidate, Experience, ProvenanceItem
from src.normalizer import normalize_phone

class CSVParser(BaseParser):
    def __init__(self, base_confidence: float = 0.8):
        super().__init__(source_name="Recruiter CSV Export", base_confidence=base_confidence)

    def _normalize_headers(self, headers: List[str]) -> Dict[str, str]:
        """Maps CSV headers to standard internal field names."""
        mapping = {}
        header_map = {
            "name": ["name", "fullname", "full_name", "candidate_name"],
            "email": ["email", "email_address", "email address", "mail"],
            "phone": ["phone", "phone_number", "phone number", "mobile", "contact"],
            "company": ["current_company", "current company", "company", "organization", "org", "employer"],
            "title": ["title", "job_title", "job title", "role", "position"]
        }
        
        for i, header in enumerate(headers):
            clean_header = header.strip().lower().replace("_", "").replace("-", "")
            for field_name, synonyms in header_map.items():
                if clean_header in [syn.replace(" ", "").replace("_", "").replace("-", "") for syn in synonyms]:
                    mapping[field_name] = header
                    break
        return mapping

    def parse(self, file_path: str) -> List[Candidate]:
        candidates: List[Candidate] = []
        
        try:
            with open(file_path, mode="r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames:
                    return candidates
                    
                header_mapping = self._normalize_headers(reader.fieldnames)
                
                for row in reader:
                    c = Candidate()
                    
                    # 1. Parse Name
                    name_col = header_mapping.get("name")
                    if name_col and row.get(name_col):
                        c.full_name = row[name_col].strip()
                        c.provenance.append(ProvenanceItem(field="full_name", source=file_path, method="csv-row"))
                        
                    # 2. Parse Email
                    email_col = header_mapping.get("email")
                    if email_col and row.get(email_col):
                        email_val = row[email_col].strip()
                        if email_val:
                            c.emails = [email_val]
                            c.provenance.append(ProvenanceItem(field="emails", source=file_path, method="csv-row"))
                            
                    # 3. Parse Phone
                    phone_col = header_mapping.get("phone")
                    if phone_col and row.get(phone_col):
                        phone_val = normalize_phone(row[phone_col])
                        if phone_val:
                            c.phones = [phone_val]
                            c.provenance.append(ProvenanceItem(field="phones", source=file_path, method="csv-row"))
                            
                    # 4. Parse Job/Experience
                    comp_col = header_mapping.get("company")
                    title_col = header_mapping.get("title")
                    
                    company_val = row.get(comp_col, "").strip() if comp_col else ""
                    title_val = row.get(title_col, "").strip() if title_col else ""
                    
                    if company_val or title_val:
                        exp = Experience(
                            company=company_val or "Unknown Company",
                            title=title_val or "Employee",
                            summary="Current role from recruiter CSV export"
                        )
                        c.experience = [exp]
                        c.provenance.append(ProvenanceItem(field="experience", source=file_path, method="csv-row"))
                        
                        if title_val:
                            c.headline = title_val
                            c.provenance.append(ProvenanceItem(field="headline", source=file_path, method="csv-row"))
                            
                    # Only add if candidate has some identifiable information
                    if c.full_name or c.emails or c.phones:
                        candidates.append(c)
                        
        except Exception as e:
            # Robustness: log and degrade gracefully on missing/malformed files
            print(f"Error parsing CSV file {file_path}: {e}")
            
        return candidates

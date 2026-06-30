import json
from typing import List, Dict, Any
from src.parsers.base import BaseParser
from src.models import Candidate, Experience, Skill, ProvenanceItem
from src.normalizer import normalize_phone, normalize_skill

class JSONParser(BaseParser):
    def __init__(self, base_confidence: float = 0.9):
        super().__init__(source_name="ATS JSON Blob", base_confidence=base_confidence)

    def _get_nested_val(self, data: Dict[str, Any], keys: List[str]) -> Any:
        """Helper to check multiple potential keys in a JSON dictionary."""
        for key in keys:
            if key in data and data[key] is not None:
                return data[key]
        return None

    def _parse_single_candidate(self, data: Dict[str, Any], file_path: str) -> Candidate:
        c = Candidate()
        
        # 1. Parse Name (combine first_name and last_name, or look for full name)
        first = self._get_nested_val(data, ["first_name", "firstName", "first"])
        last = self._get_nested_val(data, ["last_name", "lastName", "last"])
        full = self._get_nested_val(data, ["name", "full_name", "fullName"])
        
        if full:
            c.full_name = str(full).strip()
            c.provenance.append(ProvenanceItem(field="full_name", source=file_path, method="json-exact"))
        elif first or last:
            parts = [p for p in (first, last) if p]
            c.full_name = " ".join(parts).strip()
            c.provenance.append(ProvenanceItem(field="full_name", source=file_path, method="json-combine"))

        # 2. Parse Emails
        email = self._get_nested_val(data, ["contact_email", "email", "email_address", "emails"])
        if email:
            if isinstance(email, list):
                c.emails = [str(e).strip() for e in email if e]
            else:
                c.emails = [str(email).strip()]
            c.provenance.append(ProvenanceItem(field="emails", source=file_path, method="json-exact"))

        # 3. Parse Phones
        phone = self._get_nested_val(data, ["mobile", "phone", "phone_number", "phones"])
        if phone:
            phones_list = phone if isinstance(phone, list) else [phone]
            c.phones = [normalize_phone(str(p)) for p in phones_list if p]
            c.provenance.append(ProvenanceItem(field="phones", source=file_path, method="json-exact"))

        # 4. Experience Years
        exp_years = self._get_nested_val(data, ["experience_years", "years_experience", "yearsExperience", "expYears"])
        if exp_years is not None:
            try:
                c.years_experience = float(exp_years)
                c.provenance.append(ProvenanceItem(field="years_experience", source=file_path, method="json-exact"))
            except ValueError:
                pass

        # 5. Experience
        company = self._get_nested_val(data, ["org", "company", "current_company"])
        position = self._get_nested_val(data, ["position", "title", "role"])
        if company or position:
            exp = Experience(
                company=str(company).strip() if company else "Unknown Company",
                title=str(position).strip() if position else "Employee",
                summary="Role from ATS JSON export"
            )
            c.experience = [exp]
            c.provenance.append(ProvenanceItem(field="experience", source=file_path, method="json-exact"))
            if position:
                c.headline = str(position).strip()
                c.provenance.append(ProvenanceItem(field="headline", source=file_path, method="json-exact"))

        # 6. Skills
        skills = self._get_nested_val(data, ["skills_list", "skills", "skills_array"])
        if skills:
            skills_list = skills if isinstance(skills, list) else [skills]
            for s in skills_list:
                s_str = str(s).strip()
                if s_str:
                    c.skills.append(Skill(
                        name=normalize_skill(s_str),
                        confidence=self.base_confidence,
                        sources=[file_path]
                    ))
            c.provenance.append(ProvenanceItem(field="skills", source=file_path, method="json-exact"))

        return c

    def parse(self, file_path: str) -> List[Candidate]:
        candidates: List[Candidate] = []
        try:
            with open(file_path, mode="r", encoding="utf-8") as f:
                data = json.load(f)
                
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        c = self._parse_single_candidate(item, file_path)
                        if c.full_name or c.emails or c.phones:
                            candidates.append(c)
            elif isinstance(data, dict):
                c = self._parse_single_candidate(data, file_path)
                if c.full_name or c.emails or c.phones:
                    candidates.append(c)
        except Exception as e:
            print(f"Error parsing JSON file {file_path}: {e}")
            
        return candidates

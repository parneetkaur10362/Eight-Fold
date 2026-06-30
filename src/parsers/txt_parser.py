import re
from typing import List
from src.parsers.base import BaseParser
from src.models import Candidate, Experience, Education, Skill, ProvenanceItem
from src.normalizer import normalize_phone, normalize_skill, normalize_date

class TXTParser(BaseParser):
    def __init__(self, base_confidence: float = 0.5):
        super().__init__(source_name="Recruiter Notes", base_confidence=base_confidence)

    def _extract_emails(self, text: str) -> List[str]:
        return re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)

    def _extract_phones(self, text: str) -> List[str]:
        raw_phones = re.findall(r"\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", text)
        return [normalize_phone(p) for p in raw_phones if p]

    def _extract_name(self, text: str) -> str:
        # Try "Candidate: Name" — only match names on the same line
        match = re.search(r"Candidate:\s*([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+)+)", text)
        if match:
            return match.group(1).strip()
            
        # Try "chatted with Name"
        match = re.search(r"(?:chatted with|chat with|interviewed)\s+([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+)+)", text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
            
        # Try "Name notes:"
        match = re.search(r"^([A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+)+)\s+notes:", text, re.IGNORECASE | re.MULTILINE)
        if match:
            return match.group(1).strip()

        # Look for first line containing names like "Alice Smith" or "Bob Jones"
        first_line = text.split("\n")[0]
        match = re.search(r"\b([A-Z][a-z]+[ \t]+[A-Z][a-z]+)\b", first_line)
        if match:
            return match.group(1).strip()
            
        return ""

    def _extract_skills(self, text: str, file_path: str) -> List[Skill]:
        from src.normalizer import SKILL_MAP
        found_skills = []
        # Case insensitive word search
        text_lower = text.lower()
        for skill_key, skill_canonical in SKILL_MAP.items():
            # Check for skill as a whole word
            pattern = r"\b" + re.escape(skill_key) + r"\b"
            if re.search(pattern, text_lower):
                found_skills.append(Skill(
                    name=skill_canonical,
                    confidence=self.base_confidence,
                    sources=[file_path]
                ))
        # Deduplicate skills
        seen = set()
        dedup_skills = []
        for s in found_skills:
            if s.name not in seen:
                seen.add(s.name)
                dedup_skills.append(s)
        return dedup_skills

    def _extract_experience(self, text: str) -> List[Experience]:
        experiences = []
        
        # Look for date ranges e.g. "from 2024-03 to 2026-05"
        range_match = re.search(r"from\s+(\d{4}-\d{2})\s+to\s+(present|current|now|\d{4}-\d{2})", text, re.IGNORECASE)
        start_date = normalize_date(range_match.group(1)) if range_match else None
        end_date = normalize_date(range_match.group(2)) if range_match else None
        
        # Look for company name
        company = None
        comp_match = re.search(r"(?:worked at|at)\s+([A-Z][a-zA-Z0-9]+(?:\s+(?:Corp|Corp\.|Corporation|Inc|Inc\.|Technologies|Tech|Systems))?)", text)
        if comp_match:
            company = comp_match.group(1).strip()

        # Look for job title
        title = None
        # "is a Data Analyst" or "as a Software Engineer"
        title_match = re.search(r"(?:is\s+a(?:n)?|as\s+a(?:n)?)\s+([A-Z][a-zA-Z0-9\s]+?)(?:\.|,|$|\s+who|\s+starting|\s+from|\s+at\s)", text)
        if not title_match:
            # e.g., "Lead Software Engineer at InnoSoft"
            title_match = re.search(r"\b([A-Z][a-zA-Z\s]+?)\s+at\s+[A-Z][a-zA-Z0-9]+", text)
        if title_match:
            title = title_match.group(1).strip()
            # Clean up title trailing words
            title = re.split(r"\s+for\s+|\s+who\s+|\s+starting\s+", title)[0]

        if company or title:
            experiences.append(Experience(
                company=company or "Unknown Company",
                title=title or "Employee",
                start=start_date,
                end=end_date,
                summary="Extracted from recruiter notes"
            ))
            
        # Fallback: check years of experience
        years_match = re.search(r"(\d+)\s+years\s+of\s+experience", text, re.IGNORECASE)
        # We don't return candidate overall years of experience inside Experience object, but we extract it separately
        
        return experiences

    def _extract_years_experience(self, text: str) -> float:
        years_match = re.search(r"(\d+)\s+years\s+of\s+experience", text, re.IGNORECASE)
        if years_match:
            return float(years_match.group(1))
        return 0.0

    def _extract_education(self, text: str) -> List[Education]:
        educations = []
        
        # Pattern 1: "Graduated from Stanford with a BS in Computer Science in 2023"
        # Or "Graduated from [Institution] with a [Degree] in [Field] in [Year]"
        pattern1 = r"(?:Graduated from|degree from)\s+([A-Z][a-zA-Z\s]+?)\s+with\s+a(?:n)?\s+(BS|MS|PhD|Bachelor|Master|B\.S\.|M\.S\.)\s+in\s+([A-Za-z\s]+?)\s+in\s+(\d{4})"
        match1 = re.search(pattern1, text, re.IGNORECASE)
        if match1:
            educations.append(Education(
                institution=match1.group(1).strip(),
                degree=match1.group(2).strip(),
                field=match1.group(3).strip(),
                end_year=int(match1.group(4))
            ))
            return educations
            
        # Pattern 2: "MS in Software Engineering from Stanford (graduated 2018)"
        pattern2 = r"\b(BS|MS|PhD|Bachelor|Master|B\.S\.|M\.S\.)\s+in\s+([A-Za-z\s]+?)\s+from\s+([A-Z][a-zA-Z\s]+?)(?:\s*\(graduated\s*(\d{4})\)|\s+in\s+(\d{4})|\b)"
        match2 = re.search(pattern2, text, re.IGNORECASE)
        if match2:
            year_str = match2.group(4) or match2.group(5)
            educations.append(Education(
                institution=match2.group(3).strip(),
                degree=match2.group(1).strip(),
                field=match2.group(2).strip(),
                end_year=int(year_str) if year_str else None
            ))
            return educations

        return educations

    def parse(self, file_path: str) -> List[Candidate]:
        candidates: List[Candidate] = []
        try:
            with open(file_path, mode="r", encoding="utf-8") as f:
                content = f.read()
                
            # Split by markdown separator or double newline candidate blocks
            sections = re.split(r"---|\n\s*\n\s*\n", content)
            
            for section in sections:
                if not section.strip():
                    continue
                
                c = Candidate()
                
                # Extract fields
                name = self._extract_name(section)
                if name:
                    c.full_name = name
                    c.provenance.append(ProvenanceItem(field="full_name", source=file_path, method="txt-regex"))
                    
                emails = self._extract_emails(section)
                if emails:
                    c.emails = emails
                    c.provenance.append(ProvenanceItem(field="emails", source=file_path, method="txt-regex"))
                    
                phones = self._extract_phones(section)
                if phones:
                    c.phones = phones
                    c.provenance.append(ProvenanceItem(field="phones", source=file_path, method="txt-regex"))
                    
                skills = self._extract_skills(section, file_path)
                if skills:
                    c.skills = skills
                    c.provenance.append(ProvenanceItem(field="skills", source=file_path, method="txt-regex"))
                    
                experience = self._extract_experience(section)
                if experience:
                    c.experience = experience
                    c.provenance.append(ProvenanceItem(field="experience", source=file_path, method="txt-regex"))
                    
                years_exp = self._extract_years_experience(section)
                if years_exp > 0:
                    c.years_experience = years_exp
                    c.provenance.append(ProvenanceItem(field="years_experience", source=file_path, method="txt-regex"))
                    
                education = self._extract_education(section)
                if education:
                    c.education = education
                    c.provenance.append(ProvenanceItem(field="education", source=file_path, method="txt-regex"))

                # Use name or email to validate we have a candidate
                if c.full_name or c.emails or c.phones:
                    candidates.append(c)
                    
        except Exception as e:
            print(f"Error parsing TXT file {file_path}: {e}")
            
        return candidates

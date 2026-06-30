import json
from typing import List
from src.parsers.base import BaseParser
from src.models import Candidate, Links, Skill, ProvenanceItem
from src.normalizer import normalize_skill

class GitHubParser(BaseParser):
    def __init__(self, base_confidence: float = 0.7):
        super().__init__(source_name="GitHub Profile URL", base_confidence=base_confidence)

    def parse(self, file_path: str) -> List[Candidate]:
        candidates: List[Candidate] = []
        try:
            with open(file_path, mode="r", encoding="utf-8") as f:
                data = json.load(f)
                
            if not isinstance(data, dict):
                return candidates
                
            c = Candidate()
            
            # 1. Parse Name
            name = data.get("name")
            if name:
                c.full_name = str(name).strip()
                c.provenance.append(ProvenanceItem(field="full_name", source=file_path, method="github-api"))
            
            # 2. Parse Links
            github_url = data.get("html_url")
            blog_url = data.get("blog")
            if github_url or blog_url:
                c.links = Links(
                    github=github_url.strip() if github_url else None,
                    portfolio=blog_url.strip() if blog_url else None
                )
                c.provenance.append(ProvenanceItem(field="links", source=file_path, method="github-api"))
                
            # 3. Parse Bio as Headline
            bio = data.get("bio")
            if bio:
                c.headline = bio.strip()
                c.provenance.append(ProvenanceItem(field="headline", source=file_path, method="github-api"))
                
            # 4. Parse Skills from languages and repos
            skills_set = set()
            languages = data.get("languages", [])
            for lang in languages:
                if lang:
                    skills_set.add(normalize_skill(str(lang)))
                    
            repos = data.get("repos", [])
            for repo in repos:
                lang = repo.get("language")
                if lang:
                    skills_set.add(normalize_skill(str(lang)))
                    
            for skill_name in skills_set:
                c.skills.append(Skill(
                    name=skill_name,
                    confidence=self.base_confidence,
                    sources=[file_path]
                ))
            if skills_set:
                c.provenance.append(ProvenanceItem(field="skills", source=file_path, method="github-api"))
                
            if c.full_name or c.links.github or c.skills:
                candidates.append(c)
                
        except Exception as e:
            print(f"Error parsing GitHub profile file {file_path}: {e}")
            
        return candidates

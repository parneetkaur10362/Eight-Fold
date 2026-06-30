import uuid
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional

@dataclass
class Location:
    city: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None  # ISO-3166 alpha-2

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}

@dataclass
class Links:
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None
    other: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = {}
        if self.linkedin: d["linkedin"] = self.linkedin
        if self.github: d["github"] = self.github
        if self.portfolio: d["portfolio"] = self.portfolio
        if self.other: d["other"] = self.other
        return d

@dataclass
class Skill:
    name: str
    confidence: float
    sources: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class Experience:
    company: str
    title: str
    start: Optional[str] = None  # YYYY-MM
    end: Optional[str] = None    # YYYY-MM
    summary: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}

@dataclass
class Education:
    institution: str
    degree: Optional[str] = None
    field: Optional[str] = None
    end_year: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}

@dataclass
class ProvenanceItem:
    field: str
    source: str
    method: str  # e.g., "exact", "regex", "rule-based"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class Candidate:
    candidate_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    full_name: str = ""
    emails: List[str] = field(default_factory=list)
    phones: List[str] = field(default_factory=list)
    location: Location = field(default_factory=Location)
    links: Links = field(default_factory=Links)
    headline: Optional[str] = None
    years_experience: Optional[float] = None
    skills: List[Skill] = field(default_factory=list)
    experience: List[Experience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    provenance: List[ProvenanceItem] = field(default_factory=list)
    overall_confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "full_name": self.full_name,
            "emails": self.emails,
            "phones": self.phones,
            "location": self.location.to_dict(),
            "links": self.links.to_dict(),
            "headline": self.headline,
            "years_experience": self.years_experience,
            "skills": [s.to_dict() for s in self.skills],
            "experience": [e.to_dict() for e in self.experience],
            "education": [ed.to_dict() for ed in self.education],
            "provenance": [p.to_dict() for p in self.provenance],
            "overall_confidence": self.overall_confidence
        }

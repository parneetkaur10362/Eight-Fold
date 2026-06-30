"""
Merger module: combines candidate records from multiple sources,
resolves conflicts by confidence, deduplicates, and tracks provenance.
"""
from typing import List, Dict, Optional, Tuple
from src.models import Candidate, Skill, Experience, Education, Links, Location, ProvenanceItem

# Source-type confidence weights (higher = more trustworthy)
SOURCE_CONFIDENCE = {
    "ATS JSON Blob": 0.9,
    "Recruiter CSV Export": 0.8,
    "GitHub Profile URL": 0.7,
    "Recruiter Notes": 0.5,
}


def _candidate_key(c: Candidate) -> str:
    """
    Generate a match key for deduplication.
    We normalise the full_name to lowercase. If no name exists we fall back
    to the first email address.
    """
    if c.full_name:
        return c.full_name.strip().lower()
    if c.emails:
        return c.emails[0].strip().lower()
    if c.phones:
        return c.phones[0]
    return ""


def _merge_string_field(
    existing: str,
    new: str,
    existing_conf: float,
    new_conf: float,
) -> Tuple[str, float]:
    """Pick the non-empty value with higher confidence."""
    if not new:
        return existing, existing_conf
    if not existing:
        return new, new_conf
    if new_conf >= existing_conf:
        return new, new_conf
    return existing, existing_conf


def _merge_list_unique(existing: List[str], new: List[str]) -> List[str]:
    """Merge two string lists, preserving order and removing duplicates (case-insensitive)."""
    seen = set()
    merged = []
    for item in existing + new:
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            merged.append(item.strip())
    return merged


def _merge_skills(existing: List[Skill], new: List[Skill]) -> List[Skill]:
    """Merge skill lists; for duplicates keep the one with higher confidence and combine sources."""
    skill_map: Dict[str, Skill] = {}
    for s in existing:
        key = s.name.lower()
        if key not in skill_map or s.confidence > skill_map[key].confidence:
            skill_map[key] = Skill(name=s.name, confidence=s.confidence, sources=list(s.sources))
        else:
            # Combine sources
            skill_map[key].sources = list(set(skill_map[key].sources + s.sources))

    for s in new:
        key = s.name.lower()
        if key not in skill_map or s.confidence > skill_map[key].confidence:
            skill_map[key] = Skill(name=s.name, confidence=s.confidence, sources=list(s.sources))
        else:
            skill_map[key].sources = list(set(skill_map[key].sources + s.sources))

    return list(skill_map.values())


def _merge_experience(existing: List[Experience], new: List[Experience]) -> List[Experience]:
    """Merge experience lists, deduplicate by (company_lower, title_lower)."""
    seen: Dict[str, Experience] = {}
    for exp in existing + new:
        key = f"{exp.company.strip().lower()}|{exp.title.strip().lower()}"
        if key not in seen:
            seen[key] = exp
        else:
            # Keep the one with more detail (has dates)
            old = seen[key]
            if (exp.start and not old.start) or (exp.end and not old.end):
                seen[key] = Experience(
                    company=exp.company or old.company,
                    title=exp.title or old.title,
                    start=exp.start or old.start,
                    end=exp.end or old.end,
                    summary=exp.summary or old.summary,
                )
    return list(seen.values())


def _merge_education(existing: List[Education], new: List[Education]) -> List[Education]:
    """Merge education lists, deduplicate by (institution_lower, degree_lower)."""
    seen: Dict[str, Education] = {}
    for edu in existing + new:
        inst = (edu.institution or "").strip().lower()
        deg = (edu.degree or "").strip().lower()
        key = f"{inst}|{deg}"
        if key not in seen:
            seen[key] = edu
        else:
            old = seen[key]
            seen[key] = Education(
                institution=edu.institution or old.institution,
                degree=edu.degree or old.degree,
                field=edu.field or old.field,
                end_year=edu.end_year or old.end_year,
            )
    return list(seen.values())


def _merge_links(existing: Links, new: Links) -> Links:
    """Merge links, preferring non-None values."""
    return Links(
        linkedin=new.linkedin or existing.linkedin,
        github=new.github or existing.github,
        portfolio=new.portfolio or existing.portfolio,
        other=list(set(existing.other + new.other)),
    )


def _source_confidence(c: Candidate) -> float:
    """Derive confidence for a partial candidate from its provenance sources."""
    if not c.provenance:
        return 0.5
    # Check the source file extensions / names to infer source type
    for p in c.provenance:
        src = p.source.lower()
        if src.endswith(".csv"):
            return SOURCE_CONFIDENCE.get("Recruiter CSV Export", 0.8)
        if src.endswith(".json") and "github" in src:
            return SOURCE_CONFIDENCE.get("GitHub Profile URL", 0.7)
        if src.endswith(".json"):
            return SOURCE_CONFIDENCE.get("ATS JSON Blob", 0.9)
        if src.endswith(".txt"):
            return SOURCE_CONFIDENCE.get("Recruiter Notes", 0.5)
    return 0.5


def merge_candidates(all_candidates: List[Candidate]) -> List[Candidate]:
    """
    Group partial candidate records by match key, then merge each group
    into a single canonical Candidate with provenance and confidence.
    """
    groups: Dict[str, List[Candidate]] = {}
    for c in all_candidates:
        key = _candidate_key(c)
        if not key:
            continue
        groups.setdefault(key, []).append(c)

    merged: List[Candidate] = []
    for key, group in groups.items():
        # Sort by confidence descending so the most trusted source seeds the record
        group.sort(key=_source_confidence, reverse=True)

        base = Candidate()
        base.candidate_id = group[0].candidate_id  # stable ID from first seen
        conf_scores: List[float] = []

        for c in group:
            c_conf = _source_confidence(c)
            conf_scores.append(c_conf)

            # Name
            base.full_name, _ = _merge_string_field(
                base.full_name, c.full_name, 0.0, c_conf
            )

            # Emails & Phones — union
            base.emails = _merge_list_unique(base.emails, c.emails)
            base.phones = _merge_list_unique(base.phones, c.phones)

            # Headline
            base.headline, _ = _merge_string_field(
                base.headline or "", c.headline or "", 0.0, c_conf
            )
            if not base.headline:
                base.headline = None

            # Years experience — pick higher-confidence source
            if c.years_experience is not None:
                if base.years_experience is None or c_conf >= _source_confidence(group[0]):
                    base.years_experience = c.years_experience

            # Links
            base.links = _merge_links(base.links, c.links)

            # Skills
            base.skills = _merge_skills(base.skills, c.skills)

            # Experience
            base.experience = _merge_experience(base.experience, c.experience)

            # Education
            base.education = _merge_education(base.education, c.education)

            # Provenance — accumulate all
            base.provenance.extend(c.provenance)

        # Overall confidence = weighted average of source confidences
        if conf_scores:
            base.overall_confidence = round(sum(conf_scores) / len(conf_scores), 3)
        else:
            base.overall_confidence = 0.0

        merged.append(base)

    return merged

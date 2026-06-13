import re
from typing import Any, Dict, List, Optional

import structlog

logger = structlog.get_logger()

COMMON_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Ruby", "Go", "Rust", "Kotlin",
    "React", "Angular", "Vue.js", "Node.js", "Django", "Flask", "FastAPI", "Spring", "Express",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "DynamoDB", "SQLite",
    "AWS", "Azure", "GCP", "Kubernetes", "Docker", "Terraform", "Ansible", "Jenkins",
    "TensorFlow", "PyTorch", "Scikit-learn", "Keras", "Machine Learning", "Deep Learning", "NLP",
    "Pandas", "NumPy", "Spark", "Hadoop", "Kafka", "Airflow", "Tableau", "Power BI",
    "Git", "GitHub", "GitLab", "JIRA", "Linux", "Bash", "REST", "GraphQL", "Microservices",
    "Agile", "Scrum", "CI/CD", "DevOps", "TDD", "BDD", "API", "SQL", "NoSQL",
]

EDUCATION_KEYWORDS = {
    "phd": ["ph.d", "phd", "doctorate", "doctoral"],
    "masters": ["master's", "masters", "m.s.", "mba", "m.eng"],
    "bachelors": ["bachelor's", "bachelors", "b.s.", "b.a.", "b.tech", "undergraduate", "degree"],
    "associate": ["associate"],
    "diploma": ["diploma", "certificate"],
}

EXPERIENCE_PATTERNS = [
    r'(\d+)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)',
    r'(\d+)\s*[-–]\s*(\d+)\s*(?:years?|yrs?)',
    r'minimum\s+(?:of\s+)?(\d+)\s*(?:years?|yrs?)',
    r'at\s+least\s+(\d+)\s*(?:years?|yrs?)',
]


class JobAnalyzerService:
    def extract_required_skills(self, text: str) -> List[str]:
        found_skills = set()
        text_lower = text.lower()

        for skill in COMMON_SKILLS:
            if re.search(r'\b' + re.escape(skill.lower()) + r'\b', text_lower):
                found_skills.add(skill)

        requirements_section = self._extract_section(text, ["required", "requirements", "qualifications", "must have", "you must"])
        if requirements_section:
            items = re.split(r'[•\n\r]', requirements_section)
            for item in items:
                item = item.strip()
                if 2 < len(item) < 80:
                    for skill in COMMON_SKILLS:
                        if skill.lower() in item.lower():
                            found_skills.add(skill)

        return list(found_skills)

    def extract_preferred_skills(self, text: str) -> List[str]:
        preferred_section = self._extract_section(text, ["preferred", "nice to have", "bonus", "plus", "desired", "advantageous"])
        if not preferred_section:
            return []

        found_skills = set()
        for skill in COMMON_SKILLS:
            if re.search(r'\b' + re.escape(skill.lower()) + r'\b', preferred_section.lower()):
                found_skills.add(skill)

        return list(found_skills)

    def extract_required_experience(self, text: str) -> Optional[float]:
        for pattern in EXPERIENCE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = [g for g in match.groups() if g]
                if groups:
                    try:
                        years = float(groups[0])
                        if 0 < years < 50:
                            return years
                    except ValueError:
                        continue
        return None

    def extract_required_education(self, text: str) -> Optional[str]:
        text_lower = text.lower()
        for level, keywords in EDUCATION_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    education_map = {
                        "phd": "PhD",
                        "masters": "Master's Degree",
                        "bachelors": "Bachelor's Degree",
                        "associate": "Associate's Degree",
                        "diploma": "Diploma/Certificate",
                    }
                    return education_map.get(level, level)
        return None

    def extract_keywords(self, text: str, top_n: int = 30) -> List[str]:
        from sklearn.feature_extraction.text import TfidfVectorizer
        try:
            vectorizer = TfidfVectorizer(
                max_features=top_n,
                stop_words="english",
                ngram_range=(1, 2),
                min_df=1,
            )
            tfidf_matrix = vectorizer.fit_transform([text])
            feature_names = vectorizer.get_feature_names_out()
            scores = tfidf_matrix.toarray()[0]
            keyword_scores = sorted(zip(feature_names, scores), key=lambda x: x[1], reverse=True)
            keywords = [kw for kw, score in keyword_scores if score > 0]

            additional_keywords = re.findall(r'\b[A-Z][a-zA-Z]{2,}\b', text)
            keyword_set = set(keywords)
            for kw in additional_keywords:
                if kw not in keyword_set and kw.lower() not in {"the", "and", "for", "are", "with"}:
                    keywords.append(kw)

            return keywords[:top_n]
        except Exception as e:
            logger.warning("Keyword extraction failed", error=str(e))
            words = re.findall(r'\b[a-zA-Z]{3,}\b', text)
            stop_words = {"the", "and", "for", "are", "with", "this", "that", "will", "have"}
            return list(set(w for w in words if w not in stop_words))[:top_n]

    def _extract_section(self, text: str, section_names: List[str]) -> Optional[str]:
        lines = text.split('\n')
        section_start = -1
        section_end = len(lines)

        all_headers = ["responsibilities", "requirements", "qualifications", "preferred", "benefits",
                       "about", "role", "overview", "skills", "experience", "education", "duties",
                       "what you", "who you", "nice to have", "bonus", "compensation", "perks"]

        for i, line in enumerate(lines):
            line_lower = line.strip().lower()
            if any(name in line_lower for name in section_names) and len(line.strip()) < 80:
                section_start = i
                break

        if section_start == -1:
            return None

        for i in range(section_start + 1, len(lines)):
            line_lower = lines[i].strip().lower()
            if any(header in line_lower for header in all_headers if not any(n in line_lower for n in section_names)):
                if len(lines[i].strip()) < 60 and lines[i].strip():
                    section_end = i
                    break

        return '\n'.join(lines[section_start:section_end])

    def analyze_job_description(self, title: str, description: str, requirements: Optional[str] = None) -> Dict[str, Any]:
        full_text = f"{title}\n{description}"
        if requirements:
            full_text += f"\n{requirements}"

        required_skills = self.extract_required_skills(full_text)
        preferred_skills = self.extract_preferred_skills(full_text)
        required_experience = self.extract_required_experience(full_text)
        required_education = self.extract_required_education(full_text)
        keywords = self.extract_keywords(full_text)

        preferred_only = [s for s in preferred_skills if s not in required_skills]

        experience_level = "mid"
        if required_experience:
            if required_experience <= 1:
                experience_level = "entry"
            elif required_experience <= 3:
                experience_level = "junior"
            elif required_experience <= 5:
                experience_level = "mid"
            elif required_experience <= 8:
                experience_level = "senior"
            else:
                experience_level = "lead"

        return {
            "required_skills": required_skills,
            "preferred_skills": preferred_only,
            "required_experience_years": required_experience,
            "required_education_level": required_education,
            "keywords": keywords,
            "experience_level_suggested": experience_level,
        }


job_analyzer = JobAnalyzerService()

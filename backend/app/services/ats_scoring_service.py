import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import structlog

logger = structlog.get_logger()

EDUCATION_HIERARCHY = {
    "phd": 5,
    "masters": 4,
    "bachelors": 3,
    "associate": 2,
    "diploma": 1,
    "high_school": 0,
}

EDUCATION_KEYWORDS_MAP = {
    "phd": ["ph.d", "phd", "doctor of philosophy", "doctorate", "d.phil"],
    "masters": ["m.s.", "ms", "m.sc", "msc", "master of science", "m.b.a", "mba", "master of business", "m.eng", "master of engineering", "master's", "masters", "m.a."],
    "bachelors": ["b.s.", "bs", "b.sc", "bsc", "bachelor of science", "b.a.", "ba", "bachelor of arts", "b.eng", "bachelor of engineering", "bachelor's", "bachelors", "b.tech", "btech", "undergraduate"],
    "associate": ["associate's", "associates", "a.s.", "a.a."],
    "diploma": ["diploma", "certificate"],
    "high_school": ["high school", "secondary school", "ged"],
}


class ATSScoringEngine:
    def __init__(self):
        self._sentence_model = None
        self._tfidf = None

    @property
    def sentence_model(self):
        if self._sentence_model is None:
            try:
                self._sentence_model = SentenceTransformer("all-MiniLM-L6-v2")
                logger.info("Sentence transformer model loaded")
            except Exception as e:
                logger.error("Failed to load sentence transformer", error=str(e))
                self._sentence_model = None
        return self._sentence_model

    def _normalize_skill(self, skill: str) -> str:
        return skill.lower().strip().replace(".", "").replace("-", " ")

    def _calculate_skill_match(
        self,
        resume_skills: List[str],
        required_skills: List[str],
        preferred_skills: Optional[List[str]] = None,
    ) -> Tuple[float, List[str], List[str]]:
        if not required_skills:
            return 0.8, [], []

        resume_skills_normalized = {self._normalize_skill(s) for s in resume_skills}
        required_normalized = [self._normalize_skill(s) for s in required_skills]
        preferred_normalized = [self._normalize_skill(s) for s in (preferred_skills or [])]

        matched_required = []
        missing_required = []

        for skill in required_normalized:
            found = False
            for resume_skill in resume_skills_normalized:
                if skill in resume_skill or resume_skill in skill or self._skills_similar(skill, resume_skill):
                    found = True
                    matched_required.append(skill)
                    break
            if not found:
                missing_required.append(skill)

        matched_preferred = []
        for skill in preferred_normalized:
            for resume_skill in resume_skills_normalized:
                if skill in resume_skill or resume_skill in skill:
                    matched_preferred.append(skill)
                    break

        required_score = len(matched_required) / len(required_normalized) if required_normalized else 1.0
        preferred_score = len(matched_preferred) / len(preferred_normalized) if preferred_normalized else 1.0

        if preferred_normalized:
            skill_score = (required_score * 0.8) + (preferred_score * 0.2)
        else:
            skill_score = required_score

        return min(1.0, skill_score), matched_required, missing_required

    def _skills_similar(self, skill1: str, skill2: str) -> bool:
        abbreviations = {
            "js": "javascript", "ts": "typescript", "py": "python",
            "ml": "machine learning", "ai": "artificial intelligence",
            "dl": "deep learning", "nlp": "natural language processing",
            "db": "database", "k8s": "kubernetes", "tf": "tensorflow",
        }
        s1 = abbreviations.get(skill1, skill1)
        s2 = abbreviations.get(skill2, skill2)
        if s1 == s2:
            return True
        if len(s1) > 3 and len(s2) > 3:
            if s1[:4] == s2[:4]:
                return True
        return False

    def _calculate_experience_match(
        self,
        resume_experience_years: Optional[float],
        required_experience_years: Optional[float],
        experience_level: Optional[str],
    ) -> float:
        if not required_experience_years and not experience_level:
            return 0.7

        exp_level_years = {
            "entry": 1, "junior": 2, "mid": 4, "senior": 7,
            "lead": 8, "principal": 10, "staff": 10, "director": 12,
        }

        required_years = required_experience_years
        if not required_years and experience_level:
            for level, years in exp_level_years.items():
                if level in (experience_level or "").lower():
                    required_years = float(years)
                    break

        if not required_years:
            return 0.7

        if not resume_experience_years:
            resume_experience_years = 0.0

        if resume_experience_years >= required_years:
            over_qualified = (resume_experience_years - required_years) / required_years if required_years > 0 else 0
            if over_qualified > 2:
                return 0.85
            return 1.0
        else:
            ratio = resume_experience_years / required_years
            return max(0.0, min(ratio, 1.0))

    def _get_education_level(self, educations: List[Dict[str, Any]]) -> int:
        max_level = -1
        for edu in educations:
            degree = (edu.get("degree") or "").lower()
            for level, keywords in EDUCATION_KEYWORDS_MAP.items():
                if any(kw in degree for kw in keywords):
                    level_value = EDUCATION_HIERARCHY.get(level, 0)
                    max_level = max(max_level, level_value)
                    break
        return max_level

    def _get_required_education_level(self, required_education: Optional[str]) -> int:
        if not required_education:
            return 0
        req_lower = required_education.lower()
        for level, keywords in EDUCATION_KEYWORDS_MAP.items():
            if any(kw in req_lower for kw in keywords):
                return EDUCATION_HIERARCHY.get(level, 0)
        return 0

    def _calculate_education_match(
        self,
        resume_educations: List[Dict[str, Any]],
        required_education_level: Optional[str],
    ) -> float:
        if not required_education_level:
            return 0.8

        candidate_level = self._get_education_level(resume_educations)
        required_level = self._get_required_education_level(required_education_level)

        if candidate_level == -1:
            return 0.3

        if candidate_level >= required_level:
            return 1.0
        else:
            diff = required_level - candidate_level
            return max(0.0, 1.0 - (diff * 0.25))

    def _calculate_keyword_match(
        self,
        resume_text: str,
        job_keywords: List[str],
        job_description: str,
    ) -> Tuple[float, List[str], List[str]]:
        if not job_keywords and not job_description:
            return 0.7, [], []

        if not job_keywords:
            job_keywords = self._extract_keywords_from_text(job_description)

        if not job_keywords:
            return 0.7, [], []

        resume_lower = resume_text.lower()
        matched = []
        missing = []

        for keyword in job_keywords:
            keyword_lower = keyword.lower().strip()
            if keyword_lower in resume_lower:
                matched.append(keyword)
            else:
                missing.append(keyword)

        score = len(matched) / len(job_keywords) if job_keywords else 0.7
        return score, matched, missing

    def _extract_keywords_from_text(self, text: str, top_n: int = 30) -> List[str]:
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
            return [kw for kw, score in keyword_scores if score > 0]
        except Exception as e:
            logger.warning("TF-IDF keyword extraction failed", error=str(e))
            words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
            stop_words = {"the", "and", "for", "are", "with", "this", "that", "will", "have", "from"}
            return list(set(w for w in words if w not in stop_words))[:top_n]

    def _calculate_semantic_similarity(self, resume_text: str, job_description: str) -> float:
        if not self.sentence_model:
            return 0.5

        try:
            resume_chunks = [resume_text[:1000]]
            job_chunks = [job_description[:1000]]

            resume_embeddings = self.sentence_model.encode(resume_chunks, convert_to_numpy=True)
            job_embeddings = self.sentence_model.encode(job_chunks, convert_to_numpy=True)

            similarity = cosine_similarity(resume_embeddings, job_embeddings)[0][0]
            return float(max(0.0, min(1.0, similarity)))
        except Exception as e:
            logger.warning("Semantic similarity calculation failed", error=str(e))
            return 0.5

    def _calculate_tfidf_similarity(self, resume_text: str, job_description: str) -> float:
        try:
            vectorizer = TfidfVectorizer(stop_words="english", max_features=500)
            tfidf_matrix = vectorizer.fit_transform([resume_text, job_description])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(max(0.0, min(1.0, similarity)))
        except Exception as e:
            logger.warning("TF-IDF similarity calculation failed", error=str(e))
            return 0.5

    def generate_improvement_suggestions(
        self,
        missing_skills: List[str],
        missing_keywords: List[str],
        experience_score: float,
        education_score: float,
        ats_score: float,
    ) -> List[str]:
        suggestions = []

        if missing_skills:
            top_missing = missing_skills[:5]
            suggestions.append(f"Add these missing required skills to your resume: {', '.join(top_missing)}")
            if len(missing_skills) > 3:
                suggestions.append("Consider taking online courses or certifications to fill technical skill gaps")

        if missing_keywords:
            top_keywords = missing_keywords[:4]
            suggestions.append(f"Incorporate these job-specific keywords naturally in your experience descriptions: {', '.join(top_keywords)}")

        if experience_score < 0.6:
            suggestions.append("Quantify your achievements with measurable results (e.g., 'increased performance by 40%')")
            suggestions.append("Add more detail to your work experience descriptions highlighting relevant responsibilities")

        if education_score < 0.5:
            suggestions.append("Consider listing relevant courses, bootcamps, or professional development programs")

        if ats_score < 50:
            suggestions.append("Tailor your resume specifically to this job description using matching terminology")
            suggestions.append("Restructure your resume to front-load key qualifications and relevant experience")
            suggestions.append("Use standard resume section headings (Experience, Education, Skills) for better ATS parsing")
        elif ats_score < 70:
            suggestions.append("Strengthen your professional summary to align with the job requirements")
            suggestions.append("Add industry-specific certifications or credentials to boost your profile")
        elif ats_score < 85:
            suggestions.append("Add a portfolio or GitHub link demonstrating relevant projects")
            suggestions.append("Highlight leadership experiences or mentorship roles if applicable")

        suggestions.append("Ensure your resume is in a clean, ATS-friendly format without tables or graphics in critical sections")

        return suggestions[:8]

    def calculate_ats_score(
        self,
        resume_data: Dict[str, Any],
        job_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        resume_skills = [s.get("name", "") if isinstance(s, dict) else str(s) for s in resume_data.get("skills", [])]
        required_skills = job_data.get("required_skills") or []
        preferred_skills = job_data.get("preferred_skills") or []

        skill_score, matched_skills, missing_skills = self._calculate_skill_match(
            resume_skills, required_skills, preferred_skills
        )

        experience_score = self._calculate_experience_match(
            resume_data.get("total_experience_years"),
            job_data.get("required_experience_years"),
            job_data.get("experience_level"),
        )

        educations = resume_data.get("educations", [])
        education_score = self._calculate_education_match(
            educations,
            job_data.get("required_education_level"),
        )

        resume_text = resume_data.get("raw_text", "") or ""
        job_description = (job_data.get("description", "") or "") + " " + (job_data.get("requirements", "") or "")
        job_keywords = job_data.get("keywords") or []

        keyword_score, matched_keywords, missing_keywords = self._calculate_keyword_match(
            resume_text, job_keywords, job_description
        )

        semantic_score = self._calculate_semantic_similarity(resume_text, job_description)

        SKILL_WEIGHT = 0.40
        EXPERIENCE_WEIGHT = 0.25
        EDUCATION_WEIGHT = 0.15
        KEYWORD_WEIGHT = 0.20

        weighted_score = (
            skill_score * SKILL_WEIGHT +
            experience_score * EXPERIENCE_WEIGHT +
            education_score * EDUCATION_WEIGHT +
            keyword_score * KEYWORD_WEIGHT
        )

        semantic_boost = semantic_score * 0.1
        final_score = min(100.0, (weighted_score * 100) + (semantic_boost * 10))

        suggestions = self.generate_improvement_suggestions(
            missing_skills, missing_keywords, experience_score, education_score, final_score
        )

        return {
            "ats_score": round(final_score, 2),
            "skill_match_score": round(skill_score * 100, 2),
            "experience_match_score": round(experience_score * 100, 2),
            "education_match_score": round(education_score * 100, 2),
            "keyword_match_score": round(keyword_score * 100, 2),
            "semantic_similarity_score": round(semantic_score * 100, 2),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "matched_keywords": matched_keywords,
            "missing_keywords": missing_keywords,
            "improvement_suggestions": suggestions,
        }

    def rank_candidates(self, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        sorted_candidates = sorted(
            candidates,
            key=lambda x: (
                x.get("ats_score", 0),
                x.get("skill_match_score", 0),
                x.get("experience_match_score", 0),
            ),
            reverse=True,
        )

        for rank, candidate in enumerate(sorted_candidates, start=1):
            candidate["rank"] = rank

        return sorted_candidates


ats_engine = ATSScoringEngine()

from typing import Any, Dict, List, Optional

import structlog

logger = structlog.get_logger()


class AIFeedbackService:
    def _generate_strengths(
        self,
        score_data: Dict[str, Any],
        resume_data: Dict[str, Any],
        job_data: Dict[str, Any],
    ) -> List[str]:
        strengths = []

        skill_score = score_data.get("skill_match_score", 0)
        if skill_score >= 80:
            matched = score_data.get("matched_skills", [])[:4]
            if matched:
                strengths.append(f"Strong technical skill alignment with {len(score_data.get('matched_skills', []))} matched skills including {', '.join(matched)}")
        elif skill_score >= 60:
            strengths.append(f"Good foundational skills match ({skill_score:.0f}%) with the job requirements")

        exp_score = score_data.get("experience_match_score", 0)
        exp_years = resume_data.get("total_experience_years", 0) or 0
        if exp_score >= 90:
            strengths.append(f"Excellent experience level with {exp_years:.1f} years meeting or exceeding requirements")
        elif exp_score >= 70:
            strengths.append(f"Solid experience background of {exp_years:.1f} years relevant to the role")

        educations = resume_data.get("educations", [])
        if educations:
            edu = educations[0]
            degree = edu.get("degree", "")
            institution = edu.get("institution", "")
            if degree:
                strengths.append(f"Relevant educational background: {degree}" + (f" from {institution}" if institution else ""))

        certifications = resume_data.get("certifications", [])
        if certifications:
            cert_names = [c.get("name", "") for c in certifications[:3] if c.get("name")]
            if cert_names:
                strengths.append(f"Professional certifications enhance credibility: {', '.join(cert_names)}")

        projects = resume_data.get("projects", [])
        if projects:
            strengths.append(f"Practical project experience demonstrates hands-on capabilities ({len(projects)} projects listed)")

        keyword_score = score_data.get("keyword_match_score", 0)
        if keyword_score >= 75:
            strengths.append("Resume language aligns well with job description terminology")

        ats_score = score_data.get("ats_score", 0)
        if ats_score >= 80:
            strengths.append("Overall profile is a strong match for this position")

        if resume_data.get("linkedin_url"):
            strengths.append("Professional LinkedIn profile demonstrates active professional presence")

        if resume_data.get("github_url"):
            strengths.append("GitHub profile demonstrates commitment to open-source and technical projects")

        return strengths[:6] if strengths else ["Resume submitted successfully and is under review"]

    def _generate_weaknesses(
        self,
        score_data: Dict[str, Any],
        resume_data: Dict[str, Any],
        job_data: Dict[str, Any],
    ) -> List[str]:
        weaknesses = []

        missing_skills = score_data.get("missing_skills", [])
        skill_score = score_data.get("skill_match_score", 0)
        if missing_skills and skill_score < 80:
            top_missing = missing_skills[:4]
            weaknesses.append(f"Missing {len(missing_skills)} required technical skills: {', '.join(top_missing)}")

        exp_score = score_data.get("experience_match_score", 0)
        required_exp = job_data.get("required_experience_years")
        candidate_exp = resume_data.get("total_experience_years", 0) or 0
        if exp_score < 60 and required_exp:
            gap = required_exp - candidate_exp
            if gap > 0:
                weaknesses.append(f"Experience gap of approximately {gap:.1f} years below the required {required_exp:.0f} years")

        edu_score = score_data.get("education_match_score", 0)
        if edu_score < 60:
            required_edu = job_data.get("required_education_level")
            if required_edu:
                weaknesses.append(f"Education level may not meet the requirement for {required_edu}")

        if not resume_data.get("summary"):
            weaknesses.append("Missing professional summary section which helps recruiters quickly assess fit")

        experiences = resume_data.get("experiences", [])
        if experiences:
            descriptions_count = sum(1 for e in experiences if e.get("description") and len(e["description"]) > 50)
            if descriptions_count < len(experiences) * 0.5:
                weaknesses.append("Work experience descriptions lack detail about responsibilities and achievements")

        missing_keywords = score_data.get("missing_keywords", [])
        if missing_keywords and len(missing_keywords) > 5:
            weaknesses.append(f"Resume lacks {len(missing_keywords)} industry-specific keywords found in the job description")

        if not resume_data.get("certifications"):
            required_certs = [s for s in (job_data.get("required_skills") or []) if "certified" in s.lower() or "certification" in s.lower()]
            if required_certs:
                weaknesses.append("No certifications listed despite role requiring professional credentials")

        return weaknesses[:5] if weaknesses else []

    def _generate_recommendations(
        self,
        score_data: Dict[str, Any],
        resume_data: Dict[str, Any],
        job_data: Dict[str, Any],
    ) -> List[str]:
        recommendations = []

        missing_skills = score_data.get("missing_skills", [])
        if missing_skills:
            top_skills = missing_skills[:3]
            recommendations.append(f"Prioritize acquiring these skills through online learning: {', '.join(top_skills)}. Consider Coursera, Udemy, or official documentation")

        experiences = resume_data.get("experiences", [])
        has_metrics = any(
            any(c.isdigit() for c in (exp.get("description") or ""))
            for exp in experiences
        )
        if not has_metrics:
            recommendations.append("Quantify achievements in your experience section (e.g., 'Reduced API response time by 40%', 'Managed team of 5 engineers', 'Increased revenue by $500K')")

        if not resume_data.get("summary"):
            job_title = job_data.get("title", "the role")
            recommendations.append(f"Write a compelling 3-4 sentence professional summary highlighting your fit for {job_title}")

        ats_score = score_data.get("ats_score", 0)
        if ats_score < 70:
            recommendations.append("Mirror the exact language from the job description in your resume — use the same terminology for skills and experiences")

        if not resume_data.get("linkedin_url"):
            recommendations.append("Add your LinkedIn profile URL to your resume and ensure it's optimized with the same keywords")

        if not resume_data.get("github_url") and any(
            skill.lower() in ["python", "javascript", "java", "react", "node.js"]
            for skill in (resume_data.get("skills") or []) if isinstance(skill, str) or (isinstance(skill, dict) and skill.get("name"))
        ):
            recommendations.append("Add a GitHub profile showcasing relevant coding projects and contributions")

        educations = resume_data.get("educations", [])
        edu_score = score_data.get("education_match_score", 0)
        if edu_score < 0.7 and not any(c.get("name") for c in resume_data.get("certifications", [])):
            recommendations.append("Pursue relevant certifications to compensate for education level requirements (AWS, Google Cloud, or industry-specific certs)")

        recommendations.append("Tailor this resume specifically for each application by customizing the summary and emphasizing the most relevant experience")
        recommendations.append("Request a friend or mentor to proofread for clarity, grammar, and professional tone")

        return recommendations[:6]

    def generate_applicant_feedback(
        self,
        score_data: Dict[str, Any],
        resume_data: Dict[str, Any],
        job_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        ats_score = score_data.get("ats_score", 0)

        if ats_score >= 85:
            summary = f"Excellent match! Your profile scores {ats_score:.0f}% against this job description. You are a strong candidate and we highly recommend applying. Your technical skills and experience closely align with what the employer is seeking."
        elif ats_score >= 70:
            summary = f"Good match! Your profile scores {ats_score:.0f}% against this job description. You have solid qualifications for this role with some areas that could be strengthened. We recommend applying while addressing the identified gaps."
        elif ats_score >= 55:
            summary = f"Moderate match. Your profile scores {ats_score:.0f}% against this job description. While you meet some requirements, there are meaningful gaps in your profile. Consider strengthening the identified areas before applying."
        elif ats_score >= 40:
            summary = f"Partial match. Your profile scores {ats_score:.0f}% against this job description. Significant gaps exist between your current profile and job requirements. Focus on the recommendations below to improve your candidacy."
        else:
            summary = f"Low match. Your profile scores {ats_score:.0f}% against this job description. Consider whether this role aligns with your current experience level, or invest time in developing the required skills before applying."

        return {
            "strengths": self._generate_strengths(score_data, resume_data, job_data),
            "weaknesses": self._generate_weaknesses(score_data, resume_data, job_data),
            "recommendations": self._generate_recommendations(score_data, resume_data, job_data),
            "overall_summary": summary,
        }

    def generate_recruiter_insights(
        self,
        score_data: Dict[str, Any],
        resume_data: Dict[str, Any],
        job_data: Dict[str, Any],
        candidate_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        name = candidate_name or resume_data.get("full_name") or "This candidate"
        ats_score = score_data.get("ats_score", 0)

        if ats_score >= 80:
            verdict = "STRONG MATCH - Recommend for interview"
            action = "Proceed immediately to technical interview"
        elif ats_score >= 65:
            verdict = "GOOD MATCH - Worth reviewing"
            action = "Schedule initial screening call to verify skills"
        elif ats_score >= 50:
            verdict = "MODERATE MATCH - Consider for pipeline"
            action = "Review manually and assess culture fit before proceeding"
        elif ats_score >= 35:
            verdict = "WEAK MATCH - Unlikely candidate"
            action = "Only proceed if candidate pool is limited"
        else:
            verdict = "POOR MATCH - Not recommended"
            action = "Archive and send polite rejection notice"

        matched_skills = score_data.get("matched_skills", [])
        missing_skills = score_data.get("missing_skills", [])
        exp_years = resume_data.get("total_experience_years", 0) or 0

        strengths = [
            f"ATS Score: {ats_score:.1f}/100",
            f"Skills matched: {len(matched_skills)}/{len(matched_skills) + len(missing_skills)} required skills",
            f"Total experience: {exp_years:.1f} years",
        ]

        educations = resume_data.get("educations", [])
        if educations:
            edu = educations[0]
            strengths.append(f"Education: {edu.get('degree', 'Not specified')} - {edu.get('institution', '')}")

        weaknesses = []
        if missing_skills:
            weaknesses.append(f"Missing critical skills: {', '.join(missing_skills[:5])}")
        if score_data.get("experience_match_score", 100) < 70:
            weaknesses.append("Experience level below job requirements")
        if score_data.get("education_match_score", 100) < 60:
            weaknesses.append("Education qualification may not meet requirements")

        recommendations = [
            verdict,
            action,
        ]
        if ats_score >= 65 and missing_skills:
            recommendations.append(f"During interview, probe knowledge of: {', '.join(missing_skills[:3])}")
        if ats_score >= 50:
            recommendations.append("Verify resume claims with work samples or portfolio review")

        return {
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendations": recommendations,
            "overall_summary": f"Recruiter Assessment for {name}: {verdict}. {action}.",
        }


ai_feedback_service = AIFeedbackService()

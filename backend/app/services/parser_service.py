import hashlib
import io
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pdfplumber
import spacy
from docx import Document as DocxDocument

import structlog

logger = structlog.get_logger()

SKILL_PATTERNS = [
    # Programming Languages
    r'\b(Python|Java|JavaScript|TypeScript|C\+\+|C#|Ruby|Go|Rust|Kotlin|Swift|Scala|PHP|R|MATLAB|Perl)\b',
    # Web Frameworks
    r'\b(React|Angular|Vue\.?js|Node\.?js|Django|Flask|FastAPI|Spring|Rails|Express|Next\.?js|Nuxt\.?js|Svelte)\b',
    # Databases
    r'\b(PostgreSQL|MySQL|MongoDB|Redis|SQLite|Oracle|Cassandra|DynamoDB|Elasticsearch|Neo4j|MariaDB)\b',
    # Cloud Platforms
    r'\b(AWS|Azure|GCP|Google Cloud|Kubernetes|Docker|Terraform|Ansible|Jenkins|GitLab CI|GitHub Actions)\b',
    # AI/ML
    r'\b(TensorFlow|PyTorch|Scikit-learn|Keras|OpenCV|NLTK|SpaCy|Hugging Face|LangChain|MLflow|Airflow)\b',
    # Data
    r'\b(Pandas|NumPy|Spark|Hadoop|Kafka|Airflow|dbt|Tableau|Power BI|Looker|Databricks)\b',
    # Tools
    r'\b(Git|GitHub|GitLab|Bitbucket|JIRA|Confluence|Slack|Linux|Unix|Bash|PowerShell)\b',
    # Soft Skills & Methodologies
    r'\b(Agile|Scrum|Kanban|DevOps|CI/CD|TDD|BDD|REST|GraphQL|gRPC|Microservices|SOA)\b',
]

EDUCATION_KEYWORDS = {
    "phd": ["ph.d", "phd", "doctor of philosophy", "doctorate"],
    "masters": ["m.s.", "ms", "m.sc", "msc", "master of science", "m.b.a", "mba", "master of business", "m.eng", "master of engineering", "master's", "masters"],
    "bachelors": ["b.s.", "bs", "b.sc", "bsc", "bachelor of science", "b.a.", "ba", "bachelor of arts", "b.eng", "bachelor of engineering", "bachelor's", "bachelors", "b.tech", "btech"],
    "associate": ["associate's", "associates", "a.s.", "a.a."],
    "diploma": ["diploma", "certificate", "certification"],
    "high_school": ["high school", "secondary school", "ged", "hsc", "ssc"],
}

MONTH_MAP = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    "january": 1, "february": 2, "march": 3, "april": 4,
    "june": 6, "july": 7, "august": 8, "september": 9,
    "october": 10, "november": 11, "december": 12,
}


class ResumeParserService:
    def __init__(self):
        self._nlp = None

    @property
    def nlp(self):
        if self._nlp is None:
            try:
                self._nlp = spacy.load("en_core_web_sm")
            except OSError:
                logger.warning("SpaCy model not found, using blank model")
                self._nlp = spacy.blank("en")
        return self._nlp

    def compute_file_hash(self, file_content: bytes) -> str:
        return hashlib.sha256(file_content).hexdigest()

    async def extract_text_from_pdf(self, file_content: bytes) -> str:
        text_parts = []
        try:
            with pdfplumber.open(io.BytesIO(file_content)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
        except Exception as e:
            logger.error("Failed to extract text from PDF", error=str(e))
            raise
        return "\n".join(text_parts)

    async def extract_text_from_docx(self, file_content: bytes) -> str:
        text_parts = []
        try:
            doc = DocxDocument(io.BytesIO(file_content))
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_parts.append(cell.text)
        except Exception as e:
            logger.error("Failed to extract text from DOCX", error=str(e))
            raise
        return "\n".join(text_parts)

    def extract_email(self, text: str) -> Optional[str]:
        pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        matches = re.findall(pattern, text)
        return matches[0] if matches else None

    def extract_phone(self, text: str) -> Optional[str]:
        patterns = [
            r'\+?1?\s*\(?[0-9]{3}\)?[\s.\-]?[0-9]{3}[\s.\-]?[0-9]{4}',
            r'\+?[0-9]{1,3}[\s.\-]?[0-9]{4,14}',
            r'\b[0-9]{10}\b',
        ]
        for pattern in patterns:
            matches = re.findall(pattern, text)
            if matches:
                phone = re.sub(r'\D', '', matches[0])
                if 7 <= len(phone) <= 15:
                    return matches[0].strip()
        return None

    def extract_name(self, text: str) -> Optional[str]:
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        if not lines:
            return None

        first_line = lines[0]
        if len(first_line.split()) <= 5 and len(first_line) < 60:
            if not re.search(r'[@|]', first_line) and not first_line.lower().startswith('resume'):
                return first_line

        doc = self.nlp(text[:500])
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                return ent.text

        return None

    def extract_linkedin(self, text: str) -> Optional[str]:
        pattern = r'(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-]+'
        matches = re.findall(pattern, text, re.IGNORECASE)
        return matches[0] if matches else None

    def extract_github(self, text: str) -> Optional[str]:
        pattern = r'(?:https?://)?(?:www\.)?github\.com/[\w\-]+'
        matches = re.findall(pattern, text, re.IGNORECASE)
        return matches[0] if matches else None

    def extract_website(self, text: str) -> Optional[str]:
        pattern = r'https?://(?:www\.)?(?!linkedin|github)[a-zA-Z0-9-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?'
        matches = re.findall(pattern, text, re.IGNORECASE)
        return matches[0] if matches else None

    def extract_location(self, text: str) -> Optional[str]:
        us_state_pattern = r'\b(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)\b'
        city_state_pattern = r'\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)?,\s*(?:[A-Z]{2}|[A-Za-z\s]+)\b'

        doc = self.nlp(text[:1000])
        for ent in doc.ents:
            if ent.label_ in ["GPE", "LOC"]:
                return ent.text

        matches = re.findall(city_state_pattern, text)
        if matches:
            return matches[0]

        return None

    def extract_skills(self, text: str) -> List[Dict[str, Any]]:
        found_skills = set()
        for pattern in SKILL_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                found_skills.add(match.strip())

        skills_section = self._extract_section(text, ["skills", "technical skills", "core competencies", "technologies"])
        if skills_section:
            skill_items = re.split(r'[,|•\n\t]+', skills_section)
            for item in skill_items:
                item = item.strip()
                if 2 < len(item) < 50 and not any(char.isdigit() for char in item[:2]):
                    found_skills.add(item)

        skills = []
        for skill in found_skills:
            if 2 <= len(skill) <= 50:
                category = self._categorize_skill(skill)
                skills.append({
                    "name": skill,
                    "category": category,
                    "proficiency_level": None,
                    "years_of_experience": None,
                })
        return skills

    def _categorize_skill(self, skill: str) -> str:
        skill_lower = skill.lower()
        categories = {
            "Programming Languages": ["python", "java", "javascript", "typescript", "c++", "c#", "ruby", "go", "rust", "kotlin", "swift", "scala", "php", "r"],
            "Web Frameworks": ["react", "angular", "vue", "node.js", "django", "flask", "fastapi", "spring", "express", "next.js"],
            "Databases": ["postgresql", "mysql", "mongodb", "redis", "sqlite", "oracle", "cassandra", "dynamodb", "elasticsearch"],
            "Cloud": ["aws", "azure", "gcp", "google cloud", "kubernetes", "docker", "terraform"],
            "AI/ML": ["tensorflow", "pytorch", "scikit-learn", "keras", "opencv", "hugging face"],
            "Data": ["pandas", "numpy", "spark", "hadoop", "kafka", "tableau", "power bi"],
            "DevOps": ["git", "jenkins", "ci/cd", "ansible", "devops", "linux"],
        }
        for category, keywords in categories.items():
            if any(kw in skill_lower for kw in keywords):
                return category
        return "Other"

    def _extract_section(self, text: str, section_names: List[str]) -> Optional[str]:
        lines = text.split('\n')
        section_start = -1
        section_end = len(lines)

        section_headers = ["experience", "work history", "employment", "education", "skills",
                          "technical skills", "projects", "certifications", "summary", "objective",
                          "profile", "contact", "references", "achievements", "awards"]

        for i, line in enumerate(lines):
            line_lower = line.strip().lower()
            if any(name in line_lower for name in section_names):
                if len(line.strip()) < 60:
                    section_start = i
                    break

        if section_start == -1:
            return None

        for i in range(section_start + 1, len(lines)):
            line_lower = lines[i].strip().lower()
            if any(header in line_lower for header in section_headers if header not in section_names):
                if len(lines[i].strip()) < 60 and lines[i].strip():
                    section_end = i
                    break

        return '\n'.join(lines[section_start:section_end])

    def _parse_date(self, date_str: str) -> Optional[date]:
        if not date_str:
            return None

        date_str = date_str.strip().lower()

        if "present" in date_str or "current" in date_str or "now" in date_str:
            return None

        year_pattern = r'\b(19|20)\d{2}\b'
        year_match = re.search(year_pattern, date_str)

        month_num = None
        for month_name, month_num_val in MONTH_MAP.items():
            if month_name in date_str:
                month_num = month_num_val
                break

        if year_match:
            year = int(year_match.group())
            month = month_num or 1
            try:
                return date(year, month, 1)
            except ValueError:
                return None
        return None

    def extract_experience(self, text: str) -> List[Dict[str, Any]]:
        experiences = []
        exp_section = self._extract_section(text, ["experience", "work history", "employment history", "professional experience", "work experience"])

        if not exp_section:
            return experiences

        date_pattern = r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}|(?:19|20)\d{2}'
        date_range_pattern = r'((?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}|\d{4})\s*(?:–|-|to)\s*((?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}|\d{4}|[Pp]resent|[Cc]urrent|[Nn]ow)'

        lines = exp_section.split('\n')
        current_exp: Dict[str, Any] = {}
        description_lines = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            date_range = re.search(date_range_pattern, line, re.IGNORECASE)
            if date_range and current_exp:
                if description_lines:
                    current_exp["description"] = '\n'.join(description_lines)
                    description_lines = []
                experiences.append(current_exp)
                current_exp = {}

            if date_range:
                start_str = date_range.group(1)
                end_str = date_range.group(2)
                start_date = self._parse_date(start_str)
                is_current = "present" in end_str.lower() or "current" in end_str.lower() or "now" in end_str.lower()
                end_date = None if is_current else self._parse_date(end_str)

                duration = None
                if start_date:
                    end = date.today() if is_current else end_date
                    if end and start_date:
                        duration = max(0, (end.year - start_date.year) * 12 + (end.month - start_date.month))

                current_exp.update({
                    "start_date": start_date.isoformat() if start_date else None,
                    "end_date": end_date.isoformat() if end_date else None,
                    "is_current": is_current,
                    "duration_months": duration,
                })

                remaining = re.sub(date_range_pattern, '', line, flags=re.IGNORECASE).strip()
                if remaining and not current_exp.get("title") and not current_exp.get("company"):
                    parts = [p.strip() for p in re.split(r'[|,–@]', remaining) if p.strip()]
                    if parts:
                        current_exp["title"] = parts[0]
                    if len(parts) > 1:
                        current_exp["company"] = parts[1]
            elif current_exp and not current_exp.get("title"):
                parts = [p.strip() for p in re.split(r'[|,–@]', line) if p.strip()]
                if parts and len(parts[0]) < 100:
                    current_exp["title"] = parts[0]
                    if len(parts) > 1:
                        current_exp["company"] = parts[1]
            elif current_exp and not current_exp.get("company"):
                if len(line) < 100:
                    current_exp["company"] = line
            elif current_exp:
                description_lines.append(line)

        if current_exp:
            if description_lines:
                current_exp["description"] = '\n'.join(description_lines)
            if current_exp.get("title") or current_exp.get("company"):
                experiences.append(current_exp)

        cleaned = []
        for exp in experiences:
            if exp.get("title") or exp.get("company"):
                if not exp.get("title"):
                    exp["title"] = "Unknown Role"
                if not exp.get("company"):
                    exp["company"] = "Unknown Company"
                cleaned.append(exp)

        return cleaned

    def extract_education(self, text: str) -> List[Dict[str, Any]]:
        educations = []
        edu_section = self._extract_section(text, ["education", "academic background", "academic qualifications", "educational background"])

        if not edu_section:
            return educations

        degree_pattern = r'(?:' + '|'.join([
            r'Ph\.?D', r'Doctor(?:ate)?', r'M\.?S\.?', r'M\.?Sc\.?', r'M\.?B\.?A\.?',
            r'M\.?Eng\.?', r'Master(?:\'?s)?', r'B\.?S\.?', r'B\.?Sc\.?', r'B\.?A\.?',
            r'B\.?Tech\.?', r'B\.?Eng\.?', r'Bachelor(?:\'?s)?', r'Associate(?:\'?s)?',
            r'Diploma', r'Certificate'
        ]) + r')(?:\s+(?:of|in|of\s+Science\s+in|of\s+Arts\s+in))?\s+[\w\s]+'

        year_pattern = r'\b(19|20)\d{2}\b'

        current_edu: Dict[str, Any] = {}
        lines = edu_section.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            degree_match = re.search(degree_pattern, line, re.IGNORECASE)
            years = re.findall(year_pattern, line)

            if degree_match:
                if current_edu:
                    educations.append(current_edu)
                current_edu = {
                    "degree": degree_match.group().strip(),
                    "institution": "",
                    "field_of_study": None,
                    "start_date": None,
                    "end_date": None,
                    "gpa": None,
                }
                if years:
                    if len(years) >= 2:
                        current_edu["start_date"] = f"{years[0]}-01-01"
                        current_edu["end_date"] = f"{years[1]}-06-01"
                    elif len(years) == 1:
                        current_edu["end_date"] = f"{years[0]}-06-01"

                remaining = re.sub(degree_pattern, '', line, flags=re.IGNORECASE).strip()
                remaining = re.sub(year_pattern, '', remaining).strip()
                if remaining and len(remaining) > 3:
                    field_match = re.search(r'(?:in|of)\s+([\w\s]+)', remaining, re.IGNORECASE)
                    if field_match:
                        current_edu["field_of_study"] = field_match.group(1).strip()
            elif current_edu and not current_edu.get("institution"):
                if len(line) < 150:
                    current_edu["institution"] = line
                    if not current_edu.get("end_date") and years:
                        current_edu["end_date"] = f"{years[0]}-06-01"
            elif current_edu:
                gpa_match = re.search(r'GPA[:\s]+(\d+\.?\d*)', line, re.IGNORECASE)
                if gpa_match:
                    current_edu["gpa"] = float(gpa_match.group(1))

        if current_edu and current_edu.get("institution"):
            educations.append(current_edu)

        return educations

    def extract_certifications(self, text: str) -> List[Dict[str, Any]]:
        certifications = []
        cert_section = self._extract_section(text, ["certifications", "certificates", "licenses", "credentials", "professional certifications"])

        if cert_section:
            lines = cert_section.split('\n')
            for line in lines:
                line = line.strip()
                if not line or len(line) < 5:
                    continue

                year_match = re.search(r'\b(19|20)\d{2}\b', line)
                cert_name = re.sub(r'\b(19|20)\d{2}\b', '', line).strip()
                cert_name = re.sub(r'^[•\-*]\s*', '', cert_name).strip()

                if cert_name and len(cert_name) > 3:
                    cert = {"name": cert_name, "issuing_organization": None, "issue_date": None, "expiry_date": None, "credential_id": None, "credential_url": None}
                    if year_match:
                        cert["issue_date"] = f"{year_match.group()}-01-01"
                    certifications.append(cert)

        known_certs = [
            r'AWS\s+(?:Certified|Solutions\s+Architect|Developer|DevOps|SysOps)[^\n]*',
            r'Google\s+Cloud\s+(?:Professional|Associate)[^\n]*',
            r'Azure\s+(?:Fundamentals|Administrator|Developer|Solutions\s+Architect)[^\n]*',
            r'Certified\s+(?:Kubernetes|Scrum|Data|Security)[^\n]*',
            r'PMP|CISSP|CISM|CISA|CEH|OSCP|CompTIA\s+\w+',
            r'Oracle\s+Certified[^\n]*',
            r'Cisco\s+(?:CCNA|CCNP|CCIE)[^\n]*',
        ]

        for pattern in known_certs:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                match = match.strip()
                if not any(c["name"].lower() == match.lower() for c in certifications):
                    certifications.append({"name": match, "issuing_organization": None, "issue_date": None, "expiry_date": None, "credential_id": None, "credential_url": None})

        return certifications

    def extract_projects(self, text: str) -> List[Dict[str, Any]]:
        projects = []
        project_section = self._extract_section(text, ["projects", "personal projects", "side projects", "portfolio", "open source"])

        if not project_section:
            return projects

        lines = project_section.split('\n')
        current_project: Dict[str, Any] = {}
        description_lines = []
        tech_pattern = r'(?:Technologies|Tech Stack|Tools|Built with|Stack)[:\s]+([^\n]+)'
        url_pattern = r'https?://[^\s]+'

        for line in lines:
            line = line.strip()
            if not line:
                if current_project and description_lines:
                    current_project["description"] = ' '.join(description_lines)
                    description_lines = []
                continue

            if re.match(r'^[A-Z][^.!?]*(?:app|system|platform|tool|bot|api|website|portal|dashboard)?$', line, re.IGNORECASE) and len(line) < 80:
                if current_project:
                    if description_lines:
                        current_project["description"] = ' '.join(description_lines)
                    projects.append(current_project)
                    description_lines = []
                current_project = {"name": line, "description": None, "technologies": [], "url": None, "github_url": None}
            elif current_project:
                tech_match = re.search(tech_pattern, line, re.IGNORECASE)
                if tech_match:
                    techs = [t.strip() for t in re.split(r'[,|]', tech_match.group(1))]
                    current_project["technologies"] = techs
                else:
                    url_matches = re.findall(url_pattern, line)
                    for url in url_matches:
                        if "github" in url:
                            current_project["github_url"] = url
                        else:
                            current_project["url"] = url
                    clean_line = re.sub(url_pattern, '', line).strip()
                    if clean_line:
                        description_lines.append(clean_line)

        if current_project:
            if description_lines:
                current_project["description"] = ' '.join(description_lines)
            projects.append(current_project)

        return projects

    def extract_summary(self, text: str) -> Optional[str]:
        section = self._extract_section(text, ["summary", "professional summary", "objective", "profile", "about", "overview"])
        if section:
            lines = [l.strip() for l in section.split('\n') if l.strip()]
            if lines:
                return ' '.join(lines[1:4]) if len(lines) > 1 else lines[0]
        return None

    def calculate_total_experience(self, experiences: List[Dict[str, Any]]) -> float:
        total_months = 0
        for exp in experiences:
            months = exp.get("duration_months")
            if months and isinstance(months, (int, float)) and months > 0:
                total_months += months
        return round(total_months / 12, 1)

    async def parse_resume(self, file_content: bytes, file_type: str) -> Dict[str, Any]:
        if file_type.lower() in ["pdf"]:
            text = await self.extract_text_from_pdf(file_content)
        elif file_type.lower() in ["docx", "doc"]:
            text = await self.extract_text_from_docx(file_content)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

        logger.info("Extracted text from resume", length=len(text))

        skills = self.extract_skills(text)
        experiences = self.extract_experience(text)
        educations = self.extract_education(text)
        certifications = self.extract_certifications(text)
        projects = self.extract_projects(text)

        return {
            "full_name": self.extract_name(text),
            "email": self.extract_email(text),
            "phone": self.extract_phone(text),
            "location": self.extract_location(text),
            "linkedin_url": self.extract_linkedin(text),
            "github_url": self.extract_github(text),
            "website_url": self.extract_website(text),
            "summary": self.extract_summary(text),
            "skills": skills,
            "experiences": experiences,
            "educations": educations,
            "certifications": certifications,
            "projects": projects,
            "total_experience_years": self.calculate_total_experience(experiences),
            "raw_text": text,
        }


resume_parser = ResumeParserService()

# Architecture

## System Overview

RecruitIQ is a microservices-adjacent monolith using a clean layered architecture.

```
┌──────────────────────────────────────────────────────────┐
│                     Client Browser                        │
└─────────────────────────┬────────────────────────────────┘
                          │ HTTPS
┌─────────────────────────▼────────────────────────────────┐
│              Next.js Frontend (Port 3000)                 │
│  App Router · React 18 · Tailwind · Zustand · Recharts   │
└─────────────────────────┬────────────────────────────────┘
                          │ HTTP/JSON (JWT Bearer)
┌─────────────────────────▼────────────────────────────────┐
│              FastAPI Backend (Port 8000)                  │
│                                                           │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │  Auth Layer │  │  API Router  │  │ Prometheus /    │  │
│  │  JWT + RBAC │  │  v1 Endpoints│  │ metrics         │  │
│  └─────────────┘  └──────┬───────┘  └─────────────────┘  │
│                          │                               │
│  ┌───────────────────────▼──────────────────────────┐   │
│  │                  Service Layer                     │   │
│  │  UserService · ResumeService · JobService         │   │
│  │  ATSScoringEngine · ParserService · FeedbackSvc   │   │
│  └───────────────────────┬──────────────────────────┘   │
│                          │                               │
│  ┌───────────────────────▼──────────────────────────┐   │
│  │              Data / AI Layer                       │   │
│  │  SQLAlchemy ORM  │  SpaCy  │  SentenceTransformers│   │
│  │  Alembic         │  TF-IDF │  Scikit-learn         │   │
│  └──────┬────────────────────────────────┬───────────┘   │
└─────────┼────────────────────────────────┼───────────────┘
          │                                │
┌─────────▼────────┐            ┌──────────▼─────────┐
│   PostgreSQL 16  │            │      Redis 7        │
│  (primary store) │            │  (cache + sessions) │
└──────────────────┘            └────────────────────┘
```

## Data Flow

### Resume Upload & Parse Flow
```
1. User uploads PDF/DOCX via POST /resumes/upload
2. ResumeService validates file type, size, detects duplicates via SHA-256 hash
3. File saved to local disk (or S3 if configured)
4. Resume record created in DB with status=UPLOADED
5. Background task triggers parse_resume()
6. ParserService extracts: name, email, phone, location, skills, experience, education, certs, projects
7. Parsed data saved to resume_skills, experiences, educations, certifications, projects tables
8. Resume status updated to PARSED (or FAILED)
```

### ATS Scoring Flow
```
1. POST /scoring/score with {resume_id, job_id}
2. Load Resume (with relations) + JobDescription from DB
3. ATSScoringEngine.calculate_ats_score():
   a. Skill Match (40%): normalize skill names, check required/preferred skills
   b. Experience Match (25%): compare candidate years vs required years
   c. Education Match (15%): hierarchy comparison (PhD > Masters > Bachelors...)
   d. Keyword Match (20%): TF-IDF keyword extraction + text search
   e. Semantic Similarity bonus: SentenceTransformer embeddings + cosine similarity
4. Weighted score = (skill*0.4) + (exp*0.25) + (edu*0.15) + (kw*0.20) + semantic_boost
5. Generate improvement suggestions
6. Save CandidateScore to DB (upsert)
7. Return score breakdown
```

### Application & Ranking Flow
```
1. Applicant POST /jobs/applications → creates Application record
2. Auto-scoring triggered (score_candidate() in background)
3. Recruiter GET /jobs/{id}/rankings → rank_candidates_for_job()
4. All CandidateScores for job sorted by (ats_score, skill_match, experience_match)
5. rank field updated on each CandidateScore
6. RankedCandidate response returned with names, emails, scores
```

## Database Schema

```
users                  resumes
├── id (UUID PK)       ├── id (UUID PK)
├── email              ├── user_id → users.id
├── hashed_password    ├── file_name, file_path, file_hash
├── full_name          ├── status (uploaded|parsing|parsed|failed)
├── role               ├── full_name, email, phone, location
└── is_active, ...     ├── total_experience_years
                       └── raw_text, parsed_data (JSONB)

resume_skills          experiences            educations
├── resume_id →        ├── resume_id →        ├── resume_id →
├── name               ├── company, title     ├── institution
├── category           ├── start_date         ├── degree
└── proficiency        └── duration_months    └── field_of_study

certifications         projects               job_descriptions
├── resume_id →        ├── resume_id →        ├── id (UUID PK)
├── name               ├── name               ├── created_by_id → users
├── issuing_org        ├── description        ├── title, description
└── issue_date         └── technologies       ├── required_skills (JSON)
                                              └── keywords (JSON)

candidate_scores       applications           feedback_reports
├── resume_id →        ├── applicant_id →     ├── application_id →
├── job_id →           ├── job_id →           ├── resume_id →
├── ats_score          ├── resume_id →        ├── strengths (JSON)
├── skill_match_score  ├── status             ├── weaknesses (JSON)
├── matched_skills     └── cover_letter       └── recommendations (JSON)
└── missing_skills
```

## AI/NLP Pipeline

### Resume Parser (SpaCy + Regex)
- Named Entity Recognition for PERSON, GPE (location), ORG
- Regex patterns for email, phone, LinkedIn, GitHub URLs
- Section-based extraction (splits text on section headers)
- Date parsing for experience/education timelines
- Skill detection via pattern matching against curated skill lists (100+ skills across 7 categories)

### Job Description Analyzer
- TF-IDF extraction of top 30 keywords
- Required vs. preferred skill distinction
- Experience year extraction from natural language
- Education level detection

### ATS Scoring
- Skill normalization (abbreviation expansion: js→javascript, k8s→kubernetes)
- Education hierarchy scoring (PhD=5, Masters=4, Bachelors=3, etc.)
- Experience match with over-qualification penalty
- SentenceTransformer semantic similarity (all-MiniLM-L6-v2, 384-dim embeddings)

## Security Architecture

```
Request → Rate Limiter (Redis) → Auth Middleware (JWT) → RBAC Check → Handler
                                       ↕
                              Token Refresh Flow
                              (access 30min, refresh 7d)
```

- Passwords: bcrypt with cost factor 12
- JWT: HS256 signed with SECRET_KEY (minimum 32 chars)
- File uploads: extension validation + MIME type check + size limit (10MB) + SHA-256 dedup
- SQL: All queries via SQLAlchemy ORM (parameterized)
- Headers: X-Content-Type-Options, X-Frame-Options DENY, HSTS, X-XSS-Protection

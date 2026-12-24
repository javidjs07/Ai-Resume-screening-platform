# RecruitIQ — AI Resume Screening & ATS Scoring Platform

**Project page:** https://javidjs07.github.io/Ai-Resume-screening-platform/

**Keywords:** resume screening, ats score, candidate ranking, nlp, spacy, sentence transformers, fastapi, tf-idf, recruitment


An enterprise-grade AI-powered resume screening and applicant tracking system with automated ATS scoring, candidate ranking, and intelligent feedback generation.

## 🚀 Quick Start

```bash
git clone <repo-url>
cd resume-screening-platform
docker compose up --build
```

Access the platform:
| Service    | URL                          |
|------------|------------------------------|
| Frontend   | http://localhost:3000        |
| Backend API | http://localhost:8000/api/v1/docs |
| Grafana    | http://localhost:3001        |
| Prometheus | http://localhost:9090        |

Default admin credentials:
- **Email:** `admin@resumeplatform.com`
- **Password:** `Admin@123456`

---

## 🧠 Features

### AI & NLP Engine
- Resume parsing with SpaCy NLP (name, email, phone, skills, experience, education, certifications, projects)
- Job description analysis with automatic skill/keyword extraction
- Semantic similarity scoring with SentenceTransformers (all-MiniLM-L6-v2)
- TF-IDF keyword matching and cosine similarity ranking

### ATS Scoring Engine
| Component | Weight |
|-----------|--------|
| Skill Match | 40% |
| Experience Match | 25% |
| Education Match | 15% |
| Keyword Match | 20% |

Plus semantic similarity boost up to +10 points.

### Roles & Access
| Role | Capabilities |
|------|-------------|
| **Admin** | Full platform access, user management, all dashboards |
| **Recruiter** | Post jobs, view candidates, rank applicants, generate reports |
| **Applicant** | Upload resumes, apply to jobs, view ATS scores and feedback |

### Core Modules
- JWT authentication with refresh tokens
- Resume upload (PDF/DOCX), batch upload, duplicate detection via SHA-256 hash
- Background resume parsing with status tracking
- Candidate ranking with rank persistence
- AI-generated feedback: strengths, weaknesses, recommendations
- Recruiter dashboard with hiring funnel, score distribution, top skills
- Applicant dashboard with score tracking and improvement suggestions
- Prometheus metrics + Grafana dashboards

---

## 🏗️ Architecture

```
resume-screening-platform/
├── backend/           # FastAPI + Python 3.12
│   ├── app/
│   │   ├── api/v1/   # REST API endpoints
│   │   ├── core/     # Config, security, dependencies
│   │   ├── db/       # SQLAlchemy sessions, base, init
│   │   ├── models/   # SQLAlchemy ORM models
│   │   ├── schemas/  # Pydantic v2 schemas
│   │   └── services/ # Business logic
│   ├── alembic/      # Database migrations
│   └── tests/        # pytest unit + integration tests
├── frontend/         # Next.js 14 + TypeScript + Tailwind
│   └── src/
│       ├── app/      # Next.js App Router pages
│       ├── components/
│       ├── lib/      # API client, utilities
│       └── store/    # Zustand state management
├── database/         # SQL seeds and ER diagrams
├── monitoring/       # Prometheus + Grafana configs
└── docker-compose.yml
```

---

## 🔧 Tech Stack

**Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic v2  
**Frontend:** Next.js 14, React 18, TypeScript, Tailwind CSS, Zustand, Recharts  
**AI/NLP:** SpaCy, SentenceTransformers, Scikit-learn, TF-IDF  
**Database:** PostgreSQL 16  
**Cache:** Redis 7  
**Containerization:** Docker + Docker Compose  
**Monitoring:** Prometheus + Grafana  
**CI/CD:** GitHub Actions  

---

## 🔌 API Reference

Base URL: `http://localhost:8000/api/v1`

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register new user |
| POST | `/auth/login` | Login, get JWT tokens |
| POST | `/auth/refresh` | Refresh access token |
| GET  | `/auth/me` | Get current user profile |
| POST | `/auth/change-password` | Change password |
| POST | `/auth/forgot-password` | Request password reset |
| POST | `/auth/reset-password` | Reset password with token |

### Resumes
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/resumes/upload` | Upload single resume |
| POST | `/resumes/upload/batch` | Batch upload (max 20) |
| GET  | `/resumes/` | List resumes |
| GET  | `/resumes/{id}` | Get resume with parsed data |
| POST | `/resumes/{id}/parse` | Trigger (re)parsing |
| DELETE | `/resumes/{id}` | Delete resume |

### Jobs
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/jobs/` | Create job (recruiter+) |
| GET  | `/jobs/` | List jobs |
| GET  | `/jobs/{id}` | Get job detail |
| PUT  | `/jobs/{id}` | Update job |
| DELETE | `/jobs/{id}` | Delete job |
| GET  | `/jobs/{id}/rankings` | Get ranked candidates |
| POST | `/jobs/applications` | Apply to job |
| GET  | `/jobs/applications/my` | My applications |

### Scoring
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/scoring/score` | Score resume against job |
| POST | `/scoring/score/bulk` | Bulk score multiple resumes |
| GET  | `/scoring/score/{resume_id}/{job_id}` | Get existing score |
| GET  | `/scoring/rank/{job_id}` | Rank all candidates for job |
| POST | `/scoring/feedback/{resume_id}/{job_id}` | Generate AI feedback |

### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET  | `/dashboard/recruiter` | Recruiter metrics + charts |
| GET  | `/dashboard/applicant` | Applicant scores + suggestions |
| GET  | `/dashboard/admin/overview` | Full admin overview |

Full interactive docs: http://localhost:8000/api/v1/docs

---

## ⚙️ Configuration

Key environment variables (`backend/.env`):

```env
SECRET_KEY=your-secret-key-min-32-chars
POSTGRES_SERVER=db
POSTGRES_PASSWORD=postgres
REDIS_HOST=redis
USE_S3=false                # Set true to enable S3 storage
AWS_S3_BUCKET=your-bucket   # Required if USE_S3=true
FIRST_SUPERUSER_EMAIL=admin@resumeplatform.com
FIRST_SUPERUSER_PASSWORD=Admin@123456
```

---

## 🧪 Running Tests

```bash
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_sm
pytest tests/ -v --cov=app
```

---

## 📊 Monitoring

- **Grafana:** http://localhost:3001 (admin / admin123)
  - API request rates, latency percentiles (p50/p95/p99), error rates
- **Prometheus:** http://localhost:9090
  - Raw metrics scraping from backend `/metrics` endpoint

---

## 🔒 Security

- JWT access tokens (30 min) + refresh tokens (7 days)
- Bcrypt password hashing
- Rate limiting via Redis
- SQL injection protection via SQLAlchemy ORM
- XSS protection headers (X-Content-Type-Options, X-Frame-Options)
- HSTS headers
- File upload validation (type, size, hash deduplication)
- Role-based access control on every endpoint

---

## 🔧 Troubleshooting

### Fresh start (wipe database volumes)
If you hit database errors on restart (enum conflicts, migration issues), wipe volumes and rebuild:
```bash
docker compose down -v
docker compose up --build
```

### Backend won't start
Check logs: `docker compose logs backend`

### Port conflicts
If ports 3000/8000 are in use, edit `docker-compose.yml` and change the host ports.

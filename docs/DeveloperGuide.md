# Developer Guide

## Local Development (Without Docker)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download SpaCy model
python -m spacy download en_core_web_sm

# Copy env file and configure for local postgres/redis
cp .env.example .env
# Edit .env: set POSTGRES_SERVER=localhost, REDIS_HOST=localhost

# Run migrations
alembic upgrade head

# Initialize database (creates admin user)
python -m app.db.init_db

# Start development server
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install --legacy-peer-deps

# Copy env
cp .env.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8000

# Start development server
npm run dev
```

### Required external services

You need PostgreSQL and Redis running locally. Easiest with Docker:
```bash
docker run -d --name dev-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=resume_screening -p 5432:5432 postgres:16-alpine
docker run -d --name dev-redis -p 6379:6379 redis:7-alpine
```

---

## Project Structure Deep-Dive

### Backend Layers

```
app/
├── api/v1/endpoints/   # HTTP handlers — thin, delegate to services
│   ├── auth.py         # Login, register, token refresh
│   ├── resumes.py      # Upload, list, parse, delete
│   ├── jobs.py         # CRUD, applications, rankings
│   ├── scoring.py      # Score, bulk-score, rank, feedback
│   └── dashboard.py    # Metrics aggregation
│
├── core/
│   ├── config.py       # Pydantic Settings (reads from .env)
│   ├── security.py     # JWT creation/verification, bcrypt
│   ├── dependencies.py # FastAPI Depends() injection
│   └── exceptions.py   # Custom AppException hierarchy
│
├── models/             # SQLAlchemy 2.0 ORM (mapped_column style)
│   ├── user.py         # User, UserRole enum
│   ├── resume.py       # Resume, ResumeSkill, Experience, Education, etc.
│   └── job.py          # JobDescription, CandidateScore, Application, FeedbackReport
│
├── schemas/            # Pydantic v2 schemas (request/response)
│   ├── user.py         # UserCreate, UserResponse, Token, etc.
│   ├── resume.py       # ResumeResponse, ParsedResumeData, etc.
│   └── job.py          # JobCreate, CandidateScoreResponse, DashboardMetrics, etc.
│
└── services/           # Business logic layer
    ├── parser_service.py      # Resume text extraction + NLP
    ├── ats_scoring_service.py # Scoring engine
    ├── job_analyzer_service.py # JD analysis
    ├── feedback_service.py    # AI feedback generation
    ├── resume_service.py      # Resume CRUD + file handling
    ├── job_service.py         # Job/application/scoring orchestration
    ├── user_service.py        # User CRUD + auth logic
    └── storage_service.py     # Local/S3 file storage abstraction
```

### Frontend Structure

```
src/
├── app/                        # Next.js App Router
│   ├── layout.tsx              # Root layout (fonts, providers, toast)
│   ├── page.tsx                # Root redirect based on auth/role
│   ├── globals.css             # Tailwind + CSS variables (dark/light)
│   ├── auth/
│   │   ├── login/page.tsx      # Login form
│   │   └── register/page.tsx   # Registration form
│   ├── dashboard/
│   │   ├── layout.tsx          # Sidebar + header navigation
│   │   ├── recruiter/page.tsx  # Recruiter metrics dashboard
│   │   └── applicant/page.tsx  # Applicant scores dashboard
│   ├── resumes/
│   │   ├── layout.tsx          # Wraps dashboard layout
│   │   ├── page.tsx            # Resume list + dropzone upload
│   │   └── [id]/page.tsx       # Resume detail (skills, exp, edu)
│   └── jobs/
│       ├── layout.tsx
│       ├── page.tsx            # Job listings
│       ├── create/page.tsx     # Create job form
│       └── [id]/
│           ├── page.tsx        # Job detail + apply
│           └── candidates/page.tsx  # Ranked candidates
│
├── lib/
│   ├── api.ts                  # Axios client + all API functions + TypeScript types
│   └── utils.ts                # cn(), formatDate, formatBytes, etc.
│
├── store/
│   └── authStore.ts            # Zustand auth state (persisted)
│
└── components/
    └── providers/
        └── ThemeProvider.tsx   # next-themes wrapper
```

---

## Adding a New Feature

### 1. Add a new model
```python
# app/models/my_model.py
class MyModel(Base):
    __tablename__ = "my_models"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # ... fields
```

### 2. Create Alembic migration
```bash
alembic revision --autogenerate -m "add my_model table"
alembic upgrade head
```

### 3. Add Pydantic schemas
```python
# app/schemas/my_schema.py
class MyModelCreate(BaseModel):
    name: str

class MyModelResponse(BaseModel):
    id: UUID
    name: str
    model_config = {"from_attributes": True}
```

### 4. Create service
```python
# app/services/my_service.py
class MyService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: MyModelCreate) -> MyModel:
        obj = MyModel(**data.model_dump())
        self.db.add(obj)
        await self.db.commit()
        return obj
```

### 5. Add API endpoint
```python
# app/api/v1/endpoints/my_endpoint.py
router = APIRouter()

@router.post("/", response_model=MyModelResponse)
async def create_item(data: MyModelCreate, db: AsyncSession = Depends(get_db)):
    service = MyService(db)
    return await service.create(data)
```

### 6. Register in router
```python
# app/api/v1/router.py
api_router.include_router(my_endpoint.router, prefix="/my-items", tags=["My Items"])
```

---

## Running Tests

```bash
cd backend

# All tests with coverage
pytest tests/ -v --cov=app --cov-report=html

# Specific test file
pytest tests/unit/test_ats_scoring.py -v

# Specific test function
pytest tests/unit/test_ats_scoring.py::test_skill_match_perfect -v

# View HTML coverage report
open htmlcov/index.html
```

---

## Code Style

Backend follows:
- PEP 8 (enforced via ruff)
- Type hints everywhere
- Async/await for all DB operations
- Pydantic v2 for all request/response validation
- SQLAlchemy 2.0 declarative style with `Mapped[]` type annotations

Frontend follows:
- TypeScript strict mode
- Functional components only
- Tailwind utility classes (no custom CSS where avoidable)
- Zustand for global state, local state for component-level

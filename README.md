# Idea Sense 💡

> **Innovation Discovery, Confidential Idea Matching & Innovator Connection Platform**  
> *“Where ideas find their counterparts.”*  
> *Discover related innovations. Keep your idea private. Connect when both sides agree.*

---

## 📌 Executive Summary & Purpose

**Idea Sense** provides a secure, privacy-first platform where individual innovators, students, researchers, early-stage founders, and unregistered creators can privately document their ideas and check them against:
1. **Public Innovation Intelligence**: Registered startups (e.g., DPIIT-recognized), public research, patents, and web innovations.
2. **Private Community Intelligence**: Ideas privately recorded by other platform members without exposing confidential details.

### The Matching Philosophy
Idea Sense operates on a strict **Discover, Protect, and Connect** paradigm:
- **Discover**: Internal semantic matching detects conceptual overlap.
- **Protect**: Full idea text, sensitive attachments, and creator identities remain hidden. Only an anonymized summary and a calibrated similarity band (*Low*, *Moderate*, *High*) are generated.
- **Connect**: Connections require explicit mutual consent before any contact details or expanded idea specifications are revealed.

---

## 🛠️ Official Technology Stack

| Layer | Selected Technologies | Responsibilities & Purpose |
| :--- | :--- | :--- |
| **Frontend** | **React (TypeScript)**, **Tailwind CSS**, **TanStack Query**, **React Router**, Lucide Icons | Clean, light-themed SaaS UI; responsive dashboard; private idea management; anonymized match exploration; two-way consent handshake; public discovery browser. |
| **Backend API** | **Django 6.1 / 5.2 LTS**, **Django REST Framework (DRF)**, `djangorestframework-simplejwt`, `django-cors-headers`, `pydantic` | Modular Django apps (`accounts`, `profiles`, `ideas`, `public_intelligence`, `matching`, `connections`, `consent`, `audit`); robust authentication; role/permission classes; structured Pydantic schemas. |
| **Database & Vectors** | **Supabase (PostgreSQL 15+)** with **`pgvector`** extension (`pgvector-python`) | Transactional relational storage + vector indexing (HNSW/IVFFlat) on `idea_embeddings` and `public_entities`. |
| **AI / LLM Layer** | **Provider Abstraction Service**: `GeminiProvider` (`google-genai`) & `NvidiaProvider` (NVIDIA NIM / OpenAI-compatible HTTP) | Pluggable embedding generation, entity extraction, policy-controlled anonymized summaries, reranking, and match explanation synthesis. |
| **Ingestion & Workers** | **Celery** + **Redis**, `httpx`, `beautifulsoup4`, `openpyxl` | Streaming startup ingestion (DPIIT), global innovations seed, polite crawler (`robots.txt` enforcement, timeouts, payload sanitization). |
| **Object Storage** | **Supabase Storage** (Private bucket) / S3-compatible | Encrypted storage for optional attachments, diagrams, or documents with time-limited signed URLs. |
| **Observability & Safety**| Structured JSON logging, environment configs, Sentry (PII and idea text scrubbed) | Zero-leak audit logging, privacy monitoring, rate limiting, and prompt-injection defense. |

---

## 🗺️ 5-Part Transparent Implementation Roadmap

```mermaid
flowchart LR
    P1["Part 1: Core Foundation & Private Idea Management"] --> P2["Part 2: Public Innovation Pipeline (DPIIT + Global)"]
    P2 --> P3["Part 3: Semantic Matching Engine (pgvector + Embeddings)"]
    P3 --> P4["Part 4: Confidential Disclosure & Connection Flow"]
    P4 --> P5["Part 5: Hardening, Trust & Safety, Pilot Readiness"]
```

### 🔹 Part 1: Core Foundation & Private Idea Management
*Goal: Establish secure Django DRF backend, Supabase PostgreSQL schema, JWT authentication, private idea CRUD with versioning, and React (TypeScript) UI.*
- [x] Initialized directory structure (`backend/`, `frontend/`, `workers/`, `data/`, `docs/`).
- [x] Backend setup:
  - Django + DRF configuration with CORS and environment management (`python-dotenv`).
  - Database support for Supabase PostgreSQL with `pgvector` enabled (with SQLite test fallback).
  - User authentication with `djangorestframework-simplejwt` and custom registration views.
  - Django apps scaffolded and registered: `accounts`, `profiles`, `ideas`, `public_intelligence`, `matching`, `connections`, `consent`, `audit`.
  - Service abstraction stubs: `embeddings`, `retrieval`, `reranking`, `disclosure`, `ai_providers/gemini`, `ai_providers/nvidia`.
- [x] Models and migrations:
  - `User`, `Profile` (display name, broad location, skills, areas of interest).
  - `Idea` (title, problem statement, proposed solution, target audience, domain, stage, visibility, draft status).
  - `IdeaVersion` (immutable snapshot on each create/update).
  - `AuditEvent` (tamper-evident audit log for actions).
- [x] Frontend setup:
  - React (TypeScript) + Vite + Tailwind CSS (clean, light-themed SaaS design).
  - React Router configured (`/`, `/matches`, `/discovery`, `/connections`, `/auth`).
  - TanStack Query provider and API client service configured (`VITE_API_BASE_URL`).
  - Feature screens: Auth, Private Ideas CRUD, Confidential Matches view, Public Discovery, Consent & Connections.
- [x] Part 1 verification: Unit tests, migration dry-runs, and `npm run build` passing with zero errors.

### 🔹 Part 2: Public Innovation Intelligence Pipeline
*Goal: Ingest, enrich, and index public startup data (DPIIT) alongside global innovations with AI provider abstraction.*
- [x] Public entity schema (`apps.public_intelligence`):
  - `PublicEntity` model with fields: `entity_name`, `entity_type`, `domain`, `industry`, `sector`, `stage`, `city`, `state`, `country`, `description`, `source_name`, `source_url`, `source_date`, `last_checked`.
- [x] DPIIT Ingestion Pipeline (`workers/ingestion/dpiit_importer.py`):
  - Streaming openpyxl/CSV reader capable of handling 245,000+ records without memory bloat.
  - Automatic detection of Excel zip magic-bytes (`PK\x03\x04`) even when named `.csv`.
  - Normalization of columns, filtering approved startups, and duplicate prevention.
  - Management command: `python manage.py import_dpiit --file "DPIIT info .csv" --limit 500`.
- [x] Global Innovations Ingestion (`workers/ingestion/global_importer.py`):
  - Seed dataset and importer for prominent international innovations (US, Europe, Asia across Fusion, AI Foundation Models, DAC, Humanoid Robotics, BioTech, SpaceTech).
  - Management command: `python manage.py import_global`.
- [x] AI Provider Abstraction Layer (`backend/services/ai_providers/`):
  - `BaseAIProvider` interface with `CompanyEnrichment` Pydantic models.
  - `GeminiProvider` adapter using Google Gemini API (`gemini-2.5-flash`, `text-embedding-004`).
  - `NvidiaProvider` adapter using NVIDIA NIM endpoints (`meta/llama-3.1-70b-instruct`, `nv-embedqa-e5-v5`).
  - Robust prompt-injection defense (`sanitize_untrusted_text`) stripping adversarial override patterns from scraped text.
- [x] Polite Web Crawler (`workers/ingestion/crawler.py`):
  - Strict `robots.txt` compliance, timeouts (5s), response size guard (1 MB limit), and `text/html` verification.
- [x] Public Search API & UI:
  - `GET /api/public/` with query, country filter (All, India, Global), and domain filtering.
  - Interactive `DiscoveryPage.tsx` with live search, country filter tabs, sector pills, and source citations.
- [x] Part 2 verification: 6/6 backend tests passed, frontend build verified (0 errors).

### 🔹 Part 3: Semantic Matching & Vector Retrieval Engine
*Goal: Implement vector indexing with pgvector, hybrid search, reranking, and calibrated similarity bands.*
- [x] Vector database setup:
  - `pgvector` integration in Django ORM via `PortableVectorField` (native `vector(768)` on Supabase PostgreSQL, `TEXT` fallback on SQLite).
  - `IdeaEmbedding`, `PublicEntityEmbedding`, and `MatchRecord` models with indexed queries.
- [x] Embedding generation:
  - Multi-provider support (`GeminiProvider` & `NvidiaProvider`) with deterministic local 768-dim n-gram fallback (`services/embeddings/service.py`).
  - Management command (`python manage.py generate_embeddings`) and worker tasks (`workers/embedding_jobs/tasks.py`).
- [x] Hybrid matching pipeline (`services/retrieval/hybrid.py`):
  - Lexical overlap + dense semantic cosine retrieval (`pgvector` `CosineDistance` on Postgres).
  - Candidate retrieval across public entities and eligible private ideas (excluding drafts and owner's own ideas).
- [x] Reranking and score calibration (`services/reranking/reranker.py`):
  - Calibrated similarity bands (*Low*, *Moderate*, *High*).
  - Multi-dimensional overlap assessment (Problem alignment vs. Solution alignment).
  - Safe thematic match explanation generation without leaking private implementation specifics.
- [x] Matching API & Frontend:
  - `POST /api/matching/ideas/<id>/search/` and `GET /api/matching/ideas/<id>/matches/` with `AuditEvent` logging.
  - Evaluation & privacy isolation tests (`backend/tests/test_matching.py`).

### 🔹 Part 4: Confidential Disclosure Engine & Mutual-Consent Workflow
*Goal: Implement privacy-preserving match presentation and two-way handshake connection requests.*
- [x] Deterministic Disclosure Policy Engine (`backend/services/disclosure/policy.py`):
  - Strips emails, URLs, phone numbers, social handles, exact titles, and owner usernames (`redact_identifying_tokens`).
  - Generates policy-approved Anonymized Summaries (`build_policy_approved_summary`) and field-scoped consent payloads (`build_consented_disclosure_payload`).
- [x] Match presentation endpoints:
  - Public matches: Full citations, source URLs, verified public details.
  - Private matches: Restricted payload containing only similarity band, category/domain, and policy-approved anonymized summary.
- [x] Connection Request State Machine (`apps.connections`):
  - `ConnectionRequest` lifecycle (`PENDING` -> `ACCEPTED` / `DECLINED` / `IGNORED` / `WITHDRAWN`).
  - Redacted introductory messaging on request creation.
- [x] Mutual Consent Tracking (`apps.consent`):
  - `ConsentRecord` storing granular sharing permissions (`share_display_name`, `share_email`, `share_broad_location`, `share_idea_title`, `share_problem_statement`, `share_proposed_solution`) and revocations.
- [x] Controlled post-connection collaboration room (`CollaborationMessage`, strictly gated on `ACCEPTED` status).
- [x] React UI: Connection request & consent scope modal in `MatchesPage.tsx` and interactive Inbox + Collaboration Room in `ConnectionsPage.tsx`.

### 🔹 Part 5: Hardening, Trust & Safety, Pilot Readiness
*Goal: Secure the platform, prevent abuse, test rigorously, and prepare for production pilot.*
- [x] Security & Privacy Audit:
  - Structured JSON logging with automatic PII, token, API key, and private idea scrubbing (`backend/config/logging.py`).
  - Strict cross-user isolation tests verified (`test_cross_user_idea_isolation`).
  - Secure time-limited signed URL & filetype/size guard service for optional attachments (`backend/services/storage/attachments.py`).
- [x] Trust & Safety Controls:
  - Scoped rate limiting on `match_search` (`30/hour`), `connection_request` (`20/day`), and `public_search` (`120/hour`).
  - Abuse reporting (`POST /api/audit/reports/`) and user blocking (`POST /api/audit/blocks/`, enforced on connection requests).
  - Non-legal discovery disclaimers embedded across matching views and application footer.
- [x] Live End-to-End Frontend Integration:
  - Connected `AuthPage.tsx`, `IdeasPage.tsx`, `DiscoveryPage.tsx`, `MatchesPage.tsx`, and `ConnectionsPage.tsx` to live Django REST endpoints.
- [x] Containerization & Deployment:
  - Created `docker-compose.yml` (PostgreSQL `pgvector:pg16`, Redis, Django/Gunicorn backend, Nginx React frontend), `backend/Dockerfile`, `frontend/Dockerfile`, and `backend/requirements.txt`.
- [x] End-to-end verification: Full Django test suite and Vite production build passing with zero errors.

---

## 📊 Live Progress Tracker

| Milestone | Scope | Status | Notes |
| :--- | :--- | :---: | :--- |
| **0. Blueprint & Stack** | Technical design review, official stack selection, roadmap alignment | **Done** ✅ | Django + DRF, React TS + Tailwind, Supabase pgvector, Gemini/NVIDIA |
| **Part 1** | Foundation: Auth, Profiles, Private Ideas, Versioning, React TS Scaffold | **Done** ✅ | Verified Django models, migrations, unit tests, and Vite build |
| **Part 2** | Public Intelligence: DPIIT Ingestion, Global Entities, AI Adapters, Search | **Done** ✅ | 510 records ingested, search API + UI with citations, 6/6 tests passing |
| **Part 3** | Semantic Matching: Supabase pgvector, Embeddings, Reranking & Bands | **Done** ✅ | Hybrid retrieval, calibrated bands, 10/10 backend tests passing |
| **Part 4** | Confidential Disclosure: Anonymized Summaries, Consent & Connection Handshake | **Done** ✅ | Deterministic disclosure, consent scopes, collaboration room, 12/12 tests |
| **Part 5** | Hardening & Pilot: Security Audit, Rate Limits, Abuse Controls, Docker | **Done** ✅ | Scrubbed logging, throttles, block/report APIs, Dockerfiles, 16/16 tests |

### Status Summary
- **Have Done**:
  - **All 5 Parts Complete**:
    - **Part 1**: Core Foundation (Django + DRF + SimpleJWT, React TS + Tailwind, Idea CRUD + immutable `IdeaVersion` snapshots).
    - **Part 2**: Public Innovation Intelligence (510 records seeded from `DPIIT info .csv` & Global Innovations, `GeminiProvider` & `NvidiaProvider`, `PoliteCrawler`, prompt-injection sanitization).
    - **Part 3**: Semantic Matching & Vector Retrieval (`PortableVectorField` with `pgvector`, 768-dim embeddings, hybrid search, calibrated similarity bands).
    - **Part 4**: Confidential Disclosure & Mutual-Consent Workflow (deterministic redaction, `ConnectionRequest` state machine, granular `ConsentRecord`, gated `CollaborationMessage` room).
    - **Part 5**: Hardening, Trust & Safety & Pilot Readiness (scrubbed JSON logging, DRF scoped rate limits, `AbuseReport` & `UserBlock`, signed attachment guards, Docker Compose stack, live frontend wiring).
- **What We Are Going to Do (Next Step)**:
  - **Pilot Launch Operations**:
    1. Set `USE_SQLITE_FOR_TESTS=False` in `.env` with your live Supabase database credentials (with `vector` extension enabled) and run `python manage.py migrate`.
    2. Import the full DPIIT dataset (`python manage.py import_dpiit --all`) and backfill embeddings (`python manage.py generate_embeddings`).
    3. Deploy via `docker-compose up --build` or managed cloud hosting.
- **Have to Do**:
  - Live Supabase migration & pilot onboarding.

# JobGuard AI — AI-Based Detection of Fraudulent Job Postings and Recruitment Scams

[![CI Pipeline](https://github.com/OWNER/jobguard-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/jobguard-ai/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

JobGuard AI is a production-ready, research-oriented, full-stack AI platform for detecting fraudulent job advertisements, fake recruiters, phishing links, suspicious employment documents, and recruitment scams using Machine Learning, Natural Language Processing, Deep Learning, and Explainable AI.

> **Responsible AI Notice:** JobGuard AI generates probabilistic risk assessments (0–100) and explainable indicators to support human decision-making. Predictions must never be treated as definitive legal proof of fraud.

---

## Key Capabilities

- **Multi-Role Platform (RBAC):** Dedicated workflows and dashboards for **Job Seekers**, **Recruiters**, **Fraud Analysts**, and **Administrators**.
- **Hybrid AI Detection Engine:** Combines NLP feature engineering (TF-IDF, NER, urgency & manipulation cues), traditional ML (Logistic Regression, Random Forest, SVM, XGBoost), transformer deep learning (BERT / DistilBERT), recruiter metadata verification, and safe URL/phishing analysis.
- **Explainable AI (XAI):** SHAP and LIME explanations, suspicious sentence highlighting, uncertainty metrics, counterfactual suggestions, and downloadable reports.
- **Multi-Channel & Document Inspection:** Supports job descriptions, PDF/image offer letters (OCR + metadata inspection), recruitment emails, WhatsApp/SMS texts, and URL safety scoring without executing untrusted content.
- **Research & Reproducibility:** Stratified evaluation on EMSCAD and compatible open datasets with leakage prevention, PR-AUC/ROC-AUC benchmarking, ablation studies, and error analysis.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18+, TypeScript, Vite, Tailwind CSS, Recharts |
| **Backend** | Python 3.11+, Django 5, Django REST Framework, Celery, Redis |
| **Database** | PostgreSQL 16 (production/Docker), SQLite (local development) |
| **AI / NLP / XAI** | Scikit-learn, Pandas, NumPy, NLTK, spaCy, XGBoost, HuggingFace Transformers (BERT / DistilBERT), SHAP, LIME |
| **Testing & QA** | Pytest, Playwright, ESLint, Vitest |
| **DevOps** | Docker, Docker Compose, GitHub Actions |

---

## Repository Structure

```text
jobguard-ai/
├── frontend/               # React + TypeScript + Vite + Tailwind CSS application
├── backend/                # Django + DRF + Celery REST API backend
├── ml_models/              # Training, inference, calibration, and model registry code
├── datasets/               # Dataset download scripts, schemas, and metadata (no restricted raw data)
├── preprocessing/          # NLP preprocessing, tokenization, lemmatization, feature pipelines
├── experiments/            # Reproducible evaluation configs, ablation runners, benchmark results
├── notebooks/              # Exploratory data analysis and research notebooks
├── tests/                  # Integration, security, E2E (Playwright), and model validation tests
├── scripts/                # Utility scripts (DB seeding, backlog sync, verification helpers)
├── docs/                   # SRS, Architecture, DB Schema, API Specs, Roadmap, 200-Task Backlog
├── reports/                # Generated research evaluation reports and analytics templates
├── deployment/             # Production Dockerfiles, Nginx configs, environment templates
├── .github/workflows/      # CI/CD workflows (lint, unit tests, E2E, Docker build)
├── docker-compose.yml      # Local & containerized multi-service orchestration
├── .env.example            # Environment variable template (never commit real secrets)
├── CONTRIBUTING.md         # Contribution and PR workflow standards
├── SECURITY.md             # Vulnerability disclosure and secure coding policy
├── CHANGELOG.md            # Release and milestone history
└── LICENSE                 # MIT License
```

---

## Documentation Index

1. [Software Requirements Specification (SRS)](docs/SRS.md)
2. [System Architecture & Hybrid AI Design](docs/ARCHITECTURE.md)
3. [Database Schema](docs/DATABASE_SCHEMA.md)
4. [REST API Specification](docs/API_SPECIFICATION.md)
5. [Development Roadmap](docs/ROADMAP.md)
6. [200-Task Backlog & Acceptance Criteria](docs/BACKLOG_200_TASKS.md)
7. [Implementation Progress Tracker](docs/PROGRESS_TRACKER.md)

---

## Quick Start (Local Development)

### Prerequisites
- Python 3.11+
- Node.js 20+
- Redis (optional for synchronous dev; required for Celery async tasks)
- Docker & Docker Compose (optional for full-stack container run)

### Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### Running Tests
```bash
# Backend
cd backend && pytest

# Frontend
cd frontend && npm run lint && npm run build
```

---

## External Services & Optional Credentials

Core ML/NLP detection, SQLite/PostgreSQL persistence, and REST APIs work locally with zero paid API keys. Optional integrations (configured via `.env`) include:
- **SMTP Email Provider** (SendGrid / AWS SES / Mailgun) for email verification and password reset delivery (console backend used in local dev).
- **Threat Intelligence APIs** (e.g., VirusTotal / Google Safe Browsing) for optional external URL reputation enrichment.
- **WHOIS / DNS Lookup Providers** when running behind restricted corporate networks.
- **Object Storage (S3 / MinIO)** for production document retention.

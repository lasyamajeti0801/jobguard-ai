# Software Requirements Specification (SRS)
## Project: JobGuard AI — AI-Based Detection of Fraudulent Job Postings and Recruitment Scams

**Version:** 1.0  
**Status:** Approved Baseline  

---

## 1. Introduction

### 1.1 Purpose
JobGuard AI is a full-stack, research-oriented AI platform designed to evaluate job postings, recruiter identities, employment documents, recruitment messages (email, SMS, WhatsApp), and embedded URLs for indicators of recruitment fraud. It combines Natural Language Processing (NLP), traditional Machine Learning (ML), Deep Learning (BERT/DistilBERT), metadata verification, and Explainable AI (XAI) to produce calibrated 0–100 risk scores alongside transparent human-readable evidence.

### 1.2 Scope & Ethical Boundaries
- The system assists **Job Seekers**, **Recruiters**, **Fraud Analysts**, and **Administrators**.
- **Probabilistic Decision Support:** Fraud risk scores and labels (Low Risk through Very High Risk) are **never** presented as definitive proof of fraud or legal guilt. All predictions include model confidence, uncertainty estimates, and human-review workflows.
- **Safety Constraint:** Untrusted URLs are **never** fetched, executed, or rendered in the user's browser or active backend workers. URL checks rely exclusively on lexical parsing, structural features, domain similarity, passive DNS/WHOIS metadata (when enabled), and optional threat-intel hash/lookup APIs.
- **Research Integrity:** All benchmark metrics are computed exclusively from reproducible experiments on real datasets (such as the Employment Scam Aegean Dataset — EMSCAD). No synthetic performance metrics or fabricated citations are permitted.

---

## 2. User Roles & Permissions (RBAC)

| Role | Code | Core Capabilities |
| :--- | :--- | :--- |
| **Job Seeker** | `JOB_SEEKER` | Submit job postings, URLs, documents, emails/messages for analysis; view XAI reports; save postings; submit fraud allegations; manage alerts and personal security settings. |
| **Recruiter** | `RECRUITER` | Manage recruiter & company profile; submit verification documents; post/manage jobs and check quality scores; respond to fraud allegations; request corrections/appeals. |
| **Fraud Analyst** | `FRAUD_ANALYST` | Review flagged postings, documents, recruiters, and user fraud reports; annotate ground-truth labels; inspect SHAP/LIME explanations, false positives/negatives, and analytics. |
| **Administrator** | `ADMIN` | Full user/recruiter management, role assignment, model registry & threshold configuration, dataset management, audit log inspection, data retention controls, and system settings. |

---

## 3. Functional Requirements by Module (Modules 1–20)

### Module 1: Authentication and Authorization
- **FR-1.1:** Registration with email, password complexity enforcement, and explicit role selection (`JOB_SEEKER` or `RECRUITER`; elevated roles provisioned by Admin).
- **FR-1.2:** Secure login issuing short-lived JWT access tokens and rotating refresh tokens.
- **FR-1.3:** Tokenized email verification and time-limited password reset flows.
- **FR-1.4:** Fine-grained DRF permission classes enforcing RBAC across all endpoints.
- **FR-1.5:** Active session management (list active sessions, revoke single/all sessions).
- **FR-1.6:** Login activity history recording timestamp, IP address, user-agent, and outcome.
- **FR-1.7:** Account security settings (password change, optional MFA/TOTP readiness, session timeout preference) and profile management.

### Module 2: Job Posting Analysis
- **FR-2.1:** Manual submission of job title, company name/profile, description, requirements, benefits, salary range, employment type, location, and contact details.
- **FR-2.2:** Automated checks for title-description mismatch, unrealistic salary anomalies, employment-type inconsistency, and location/remote contradictions.
- **FR-2.3:** Suspicious keyword detection, contact information extraction (personal emails, messaging handles, phone patterns), and job description completeness scoring (0–100).
- **FR-2.4:** Asynchronous bulk job posting analysis via CSV/JSON upload processed by Celery workers with progress tracking.

### Module 3: Natural Language Processing (NLP)
- **FR-3.1:** Configurable text cleaning, tokenization, stop-word removal, and lemmatization (NLTK & spaCy).
- **FR-3.2:** TF-IDF vectorization (unigrams/bigrams, persisted vocabulary).
- **FR-3.3:** Named Entity Recognition (ORG, MONEY, GPE, PERSON, EMAIL/URL entities).
- **FR-3.4:** Sentiment polarity, urgency detection (e.g., "immediate join", "limited slots"), manipulative language cues, and suspicious recruitment phrase matching.

### Module 4: Machine Learning
- **FR-4.1:** Reproducible training pipelines for **Logistic Regression**, **Random Forest**, **Support Vector Machine (SVM)**, and **XGBoost**.
- **FR-4.2:** Feature selection, hyperparameter tuning (Grid/Randomized search or Optuna), class imbalance handling (class weights / SMOTE on training folds only), and stratified K-fold cross-validation.
- **FR-4.3:** Soft-voting/stacking ensemble classification with persisted versioned artifacts.

### Module 5: Deep Learning
- **FR-5.1:** Fine-tuned **BERT** (`bert-base-uncased`) and **DistilBERT** (`distilbert-base-uncased`) sequence classifiers for contextual job text evaluation.
- **FR-5.2:** Dense text embedding extraction, training checkpoint management, ONNX/batch inference optimization, model comparison logging, and probability calibration (temperature scaling / Platt scaling).

### Module 6: Recruiter Verification
- **FR-6.1:** Recruiter profile evaluation, email domain extraction, and company domain consistency check.
- **FR-6.2:** Disposable/free email domain detection (e.g., temp-mail, generic free webmail claiming corporate HR identity).
- **FR-6.3:** Company validation indicators, recruiter reputation scoring, duplicate recruiter detection (fuzzy/contact matching), suspicious contact pattern flags, verification status lifecycle (`PENDING`, `VERIFIED`, `FLAGGED`, `REJECTED`), and recruiter risk assessment.

### Module 7: URL and Phishing Detection
- **FR-7.1:** Lexical URL decomposition (scheme, subdomain depth, IP-in-URL, special characters, entropy), HTTPS validation, and URL shortener expansion/flagging without executing active page content.
- **FR-7.2:** Domain similarity / typosquatting detection (Levenshtein/Jaro-Winkler against protected brand/company domains), brand impersonation detection, redirect risk indicators, safe inspection summary, and 0–100 link risk score.

### Module 8: Recruitment Scam Detection
- **FR-8.1:** Multi-label rule + ML classifier identifying specific scam typologies:
  1. Advance payment requests
  2. Fake interview invitations
  3. Unrealistic salary offers
  4. Work-from-home scams
  5. Fake internship offers
  6. Training fee scams
  7. Identity theft attempts (SSN/passport/Aadhaar/ID scans)
  8. Bank information requests
  9. Fake offer letters
  10. Urgent recruitment messages

### Module 9: Explainable AI (XAI)
- **FR-9.1:** Local and global **SHAP** values for tabular/ML features and **LIME** token attributions for text.
- **FR-9.2:** Interactive feature importance charts, sentence-level risk highlighting, explicit risk factor breakdowns, model confidence + prediction uncertainty (entropy/variance), human-readable narrative explanations, counterfactual guidance ("What would lower this risk?"), and downloadable JSON/PDF explanation reports.

### Module 10: Fraud Risk Scoring
- **FR-10.1:** Configurable weighted hybrid score (0–100) mapping to risk bands:
  - `0–20`: Low Risk
  - `21–40`: Moderate Risk
  - `41–60`: Suspicious
  - `61–80`: High Risk
  - `81–100`: Very High Risk
- **FR-10.2:** Thresholds stored in database configuration, validated against held-out datasets, and adjustable by Administrators with audit logging.

### Module 11: Document Analysis
- **FR-11.1:** Secure upload of PDF and image (`PNG`, `JPG`, `WEBP`) offer letters/documents.
- **FR-11.2:** Native PDF text extraction (`pypdf`/`pdfplumber`) and OCR fallback (`pytesseract`/`EasyOCR`).
- **FR-11.3:** Suspicious payment/fee clause detection, company name & contact extraction/consistency checks, PDF metadata inspection (creator/producer anomalies), SHA-256 + perceptual/text hash duplicate detection, and document risk assessment.

### Module 12: Email and Message Analysis
- **FR-12.1:** Analysis of raw recruitment emails (headers + body), subject lines, WhatsApp messages, and SMS texts.
- **FR-12.2:** Email header SPF/DKIM/DMARC indicator parsing (from uploaded `.eml` or pasted headers), sender reply-to mismatch detection, phishing phrase matching, suspicious attachment extension checks, impersonation flags, and message risk classification.

### Module 13: Job Seeker Dashboard
- **FR-13.1:** Quick job/URL/document/message analysis forms, animated risk gauge, history table, saved jobs, fraud alerts, allegation submission, personalized security tips, recruiter verification badges, downloadable reports, and notification preferences.

### Module 14: Recruiter Dashboard
- **FR-14.1:** Recruiter & company profile editor, job posting CRUD with live quality score feedback, verification document upload, verification history, allegation review panel, correction/appeal submission, and notifications.

### Module 15: Admin & Analyst Dashboard
- **FR-15.1:** User and recruiter moderation, fraud report triage queue, model performance & drift monitoring, dataset registry, system settings, searchable audit logs, dynamic risk threshold controls, and platform analytics.

### Module 16: Research and Evaluation
- **FR-16.1:** Reproducible EMSCAD (and compatible public dataset) pipeline: EDA, missing value handling, class distribution plots, deduplication & leakage-free stratified splitting.
- **FR-16.2:** Evaluation reporting Accuracy, Precision, Recall, F1-score, ROC-AUC, PR-AUC, Confusion Matrix, false-positive/false-negative error analysis, ablation studies (NLP-only vs ML vs BERT vs Hybrid), and cross-dataset evaluation.

### Module 17: Reporting and Analytics
- **FR-17.1:** Daily fraud counts, monthly trends, scam category breakdown, model comparison charts, risk score histograms, recruiter risk analytics, interactive date/role/category filters, and PDF, CSV, and Excel (`.xlsx`) exports.

### Module 18: Security and Privacy
- **FR-18.1:** Strict input validation, ORM-backed SQL injection prevention, XSS output escaping + CSP headers, CSRF protection for cookie-backed flows, DRF rate limiting/throttling, magic-byte file validation, PII masking in logs/exports, encryption at rest for sensitive fields, immutable audit logs, and configurable retention/deletion jobs.

### Module 19: Testing and Quality Assurance
- **FR-19.1:** Pytest unit, integration, API, auth, security, model inference, and performance tests; Vitest/RTL frontend component tests; Playwright end-to-end tests; axe-core accessibility validation.

### Module 20: Deployment and Documentation
- **FR-20.1:** Multi-stage Dockerfiles, `docker-compose.yml`, environment validation, automated migrations, GitHub Actions CI/CD, OpenAPI/Swagger API docs, installation, user, developer, architecture, and deployment guides.

---

## 4. Non-Functional Requirements

- **Performance:** Single synchronous job text + ML prediction < 1.5s (p95); BERT inference < 2.5s on CPU (or offloaded asynchronously via Celery for bulk/OCR/heavy transformer jobs).
- **Scalability:** Stateless Django API workers behind reverse proxy; horizontal Celery worker scaling via Redis broker.
- **Availability & Reliability:** Graceful degradation when optional components (e.g., BERT weights, external WHOIS/Safe Browsing) are unavailable — hybrid engine adjusts weights over available signals and reports reduced confidence rather than crashing.
- **Accessibility:** WCAG 2.1 AA contrast, keyboard navigation, ARIA labels across light and dark themes.
- **Maintainability:** Modular Django apps, typed TypeScript interfaces, CI enforcement on every PR.

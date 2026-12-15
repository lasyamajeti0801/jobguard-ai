# System Architecture & Hybrid AI Design
## JobGuard AI

**Version:** 1.0  

---

## 1. High-Level System Architecture

JobGuard AI follows a decoupled, service-oriented architecture separating the React/TypeScript SPA, Django REST API layer, asynchronous Celery worker pool, AI/ML inference engine, and relational/cache persistence layers.

```mermaid
flowchart TB
    User["Users: Job Seeker / Recruiter / Fraud Analyst / Admin"] --> WebUI["React + TypeScript + Vite + Tailwind UI"]
    WebUI -->|HTTPS + JWT REST API| Gateway["Django REST Framework API Gateway"]
    Gateway --> Auth["Auth & RBAC Module"]
    Gateway --> Domain["Domain Services: Jobs, Recruiters, Docs, Messages, Reports"]
    Gateway --> Cache[("Redis Cache & Broker")]
    Gateway --> DB[("PostgreSQL (Prod) / SQLite (Dev)")]
    Domain -->|Sync Fast Path| HybridAI["Hybrid AI Scoring & XAI Engine"]
    Domain -->|Async Bulk / OCR / BERT| Celery["Celery Worker Pool"]
    Celery --> Cache
    Celery --> DB
    Celery --> HybridAI
    HybridAI --> Registry["Model Registry (ML + BERT + Calibrators)"]
    HybridAI --> XAI["SHAP / LIME / Counterfactual Explainer"]
```

---

## 2. Backend Modular Architecture (`backend/`)

The Django backend is organized into cohesive, single-responsibility apps:
- `apps.accounts`: Users, roles, JWT auth, email verification, sessions, login history, security settings.
- `apps.jobs`: Job posting ingestion, completeness scoring, salary/location consistency, bulk uploads.
- `apps.analysis`: Orchestrates NLP, ML, Deep Learning, Scam Typology, Hybrid Scoring, and XAI artifacts.
- `apps.recruiters`: Recruiter profiles, domain/disposable email checks, verification workflows, reputation & appeals.
- `apps.security_checks`: Static URL/phishing analyzer, document OCR/PDF metadata analyzer, email/SMS/WhatsApp analyzer.
- `apps.governance`: Fraud reports/allegations, admin system config, threshold settings, audit logs, data retention.
- `apps.analytics`: Aggregated fraud trends, model comparisons, CSV/Excel/PDF report generation.

---

## 3. Proposed 8-Stage Hybrid AI Architecture

The Hybrid AI Engine combines heterogeneous signals into a calibrated 0–100 risk score while gracefully handling missing modalities (e.g., if a posting has no URL or no recruiter profile attached).

```mermaid
flowchart LR
    Input["Job / Recruiter / URL / Message Input"] --> S1["1. NLP Feature Extraction"]
    Input --> S4["4. Recruiter Metadata Checks"]
    Input --> S5["5. Static URL & Phishing Analysis"]
    S1 --> S2["2. Traditional ML Ensemble (LR, RF, SVM, XGB)"]
    S1 --> S3["3. BERT / DistilBERT Classifier"]
    S2 --> S6["6. Missing-Aware Weighted Fusion & Calibration"]
    S3 --> S6
    S4 --> S6
    S5 --> S6
    S6 --> S7["7. Explainable AI (SHAP, LIME, Highlighting)"]
    S7 --> S8["8. Analyst Review & Feedback Loop"]
```

### Stage Details
1. **NLP Text Feature Extraction (`preprocessing/`):**
   - Normalization, Unicode cleanup, tokenization, lemmatization, stop-word filtering.
   - Outputs TF-IDF sparse vectors, NER counts (`ORG`, `MONEY`, `GPE`), sentiment polarity, urgency score, completeness ratio, and scam-phrase indicators.
2. **Traditional ML Classification (`ml_models/`):**
   - Evaluates Logistic Regression, Random Forest, Linear/RBF SVM, and XGBoost over combined TF-IDF + engineered structural features.
   - Produces per-model calibrated probabilities and an ensemble ML probability $p_{\text{ML}} \in [0, 1]$.
3. **BERT / DistilBERT Contextual Classification (`ml_models/`):**
   - Processes raw contextual text (preserving word order and nuance lost in bag-of-words) using fine-tuned DistilBERT/BERT.
   - Applies temperature scaling calibrated on a validation split to output $p_{\text{DL}} \in [0, 1]$ and predictive entropy.
4. **Recruiter Metadata Analysis (`apps.recruiters`):**
   - Evaluates email domain type (corporate vs free vs disposable), company domain match, duplicate contact overlap, and verification history to yield $p_{\text{rec}} \in [0, 1]$.
5. **URL and Phishing Risk Analysis (`apps.security_checks`):**
   - Static lexical scoring, shortener detection, HTTPS check, brand-similarity/typosquatting distance, and redirect parameter flags to yield $p_{\text{url}} \in [0, 1]$.
   - *Strictly non-executing*: never opens or scrapes untrusted URLs in browsers or headless fetchers.
6. **Configurable Weighted Ensemble & Missing-Input Handling:**
   - Default configurable weights (stored in DB, tunable by Admin):
     - $w_{\text{DL}} = 0.35$, $w_{\text{ML}} = 0.30$, $w_{\text{rec}} = 0.20$, $w_{\text{url}} = 0.15$
   - If a modality $m$ is absent (e.g., no URL provided), its weight is masked ($I_m = 0$) and remaining weights are renormalized:
     $$S_{\text{risk}} = 100 \times \frac{\sum_{m} I_m \, w_m \, p_m}{\sum_{m} I_m \, w_m}$$
   - Confidence score reflects both ensemble agreement (inverse variance across available components) and modality coverage ($\sum I_m w_m$).
7. **Explainable AI (XAI):**
   - **SHAP** explains tabular/structural & top TF-IDF contributions.
   - **LIME** / attention-gradient attribution highlights exact suspicious phrases/sentences in the posting.
   - **Counterfactuals** identify actionable gaps (e.g., "Missing verified corporate domain and concrete salary band contributed +24 risk points").
8. **Human Review & Feedback Loop:**
   - Fraud Analysts review flagged items and adjudicate true fraud vs false positive.
   - Verified labels feed future dataset snapshots and retraining pipelines without contaminating historical evaluation splits.

---

## 4. Frontend Architecture (`frontend/`)

- **Core:** React 18 + TypeScript + Vite.
- **Styling:** Tailwind CSS with CSS-variable-driven Light and Dark themes.
- **State & Networking:** Typed Axios/Fetch API client with JWT refresh interceptor, React Context / lightweight store for auth & theme.
- **Visualization:** Recharts for risk gauges, SHAP bar charts, fraud trend lines, and model ROC/PR comparisons.
- **Role-Based Layouts:** Responsive collapsible sidebar rendering dedicated navigation routes for Job Seeker, Recruiter, Fraud Analyst, and Administrator personas.

---

## 5. External Services & Credential Boundaries

| Service | Purpose | Local/Offline Fallback | Credentials Required |
| :--- | :--- | :--- | :--- |
| **PostgreSQL** | Primary production RDBMS | SQLite (`USE_SQLITE=True`) | DB host/user/password |
| **Redis** | Celery broker & cache | Sync execution fallback in dev/tests | Optional in local dev |
| **SMTP Relay** | Verification & alert emails | Django console email backend | SendGrid/SES/SMTP creds |
| **Safe Browsing / VirusTotal** | Optional external URL reputation | Local static + domain similarity engine | API Key (optional) |
| **HuggingFace Hub** | Downloading base DistilBERT/BERT | Local cached weights / ML-only fallback | None for public models |

# Database Schema Specification
## JobGuard AI

**Target Engines:** PostgreSQL 16 (Production/Docker) & SQLite 3 (Local Development via Django ORM)  

---

## 1. Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ USER_SESSION : has
    USER ||--o{ LOGIN_ACTIVITY : logs
    USER ||--o| RECRUITER_PROFILE : owns
    USER ||--o{ JOB_POSTING : submits
    USER ||--o{ SAVED_JOB : bookmarks
    USER ||--o{ FRAUD_REPORT : files
    USER ||--o{ AUDIT_LOG : performs
    RECRUITER_PROFILE }o--|| COMPANY : belongs_to
    RECRUITER_PROFILE ||--o{ VERIFICATION_REQUEST : submits
    RECRUITER_PROFILE ||--o{ JOB_POSTING : posts
    JOB_POSTING ||--o{ ANALYSIS_RESULT : analyzed_by
    ANALYSIS_RESULT ||--o| XAI_EXPLANATION : explained_by
    ANALYSIS_RESULT ||--o{ URL_CHECK : checks
    USER ||--o{ DOCUMENT_ANALYSIS : uploads
    USER ||--o{ MESSAGE_ANALYSIS : submits
    BULK_JOB_BATCH ||--o{ JOB_POSTING : contains
    MODEL_VERSION ||--o{ ANALYSIS_RESULT : produces
```

---

## 2. Core Tables & Columns

### 2.1 Authentication & Accounts (`apps.accounts`)

#### `accounts_user`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Primary user identifier |
| `email` | `VARCHAR(255)` | UNIQUE, NOT NULL, INDEX | Login email address |
| `password` | `VARCHAR(255)` | NOT NULL | Argon2/PBKDF2 hashed password |
| `full_name` | `VARCHAR(150)` | NOT NULL | Display name |
| `role` | `VARCHAR(20)` | NOT NULL, INDEX | `JOB_SEEKER`, `RECRUITER`, `FRAUD_ANALYST`, `ADMIN` |
| `is_email_verified` | `BOOLEAN` | DEFAULT FALSE | Email verification status |
| `is_active` | `BOOLEAN` | DEFAULT TRUE | Account enabled flag |
| `notification_prefs` | `JSONB/JSON` | DEFAULT `{}` | Email/in-app alert settings |
| `security_settings` | `JSONB/JSON` | DEFAULT `{}` | Session timeout, security alerts |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Update timestamp |

#### `accounts_user_session`
- `id` (UUID PK), `user_id` (FK -> `accounts_user`), `jti` (VARCHAR(255) UNIQUE), `ip_address` (INET/VARCHAR), `user_agent` (TEXT), `expires_at` (TIMESTAMPTZ), `revoked_at` (TIMESTAMPTZ NULL), `created_at` (TIMESTAMPTZ).

#### `accounts_login_activity`
- `id` (UUID PK), `user_id` (FK NULL), `email_attempted` (VARCHAR(255)), `ip_address` (INET/VARCHAR), `user_agent` (TEXT), `success` (BOOLEAN), `failure_reason` (VARCHAR(100)), `created_at` (TIMESTAMPTZ INDEX).

---

### 2.2 Recruiters & Companies (`apps.recruiters`)

#### `recruiters_company`
- `id` (UUID PK), `name` (VARCHAR(200) INDEX), `website_url` (VARCHAR(500)), `official_domain` (VARCHAR(255) INDEX), `industry` (VARCHAR(120)), `registration_number` (VARCHAR(100)), `is_verified` (BOOLEAN DEFAULT FALSE), `created_at` (TIMESTAMPTZ).

#### `recruiters_profile`
- `id` (UUID PK), `user_id` (OneToOne FK -> `accounts_user`), `company_id` (FK -> `recruiters_company` NULL), `work_email` (VARCHAR(255)), `email_domain` (VARCHAR(255)), `is_disposable_email` (BOOLEAN DEFAULT FALSE), `domain_matches_company` (BOOLEAN DEFAULT FALSE), `phone_number` (VARCHAR(40)), `linkedin_url` (VARCHAR(500)), `verification_status` (VARCHAR(20): `PENDING`, `VERIFIED`, `FLAGGED`, `REJECTED`), `reputation_score` (FLOAT DEFAULT 50.0), `risk_score` (FLOAT DEFAULT 50.0), `duplicate_cluster_id` (UUID NULL), `updated_at` (TIMESTAMPTZ).

#### `recruiters_verification_request`
- `id` (UUID PK), `recruiter_id` (FK -> `recruiters_profile`), `document_path` (VARCHAR(500)), `notes` (TEXT), `status` (VARCHAR(20)), `reviewed_by_id` (FK -> `accounts_user` NULL), `review_comment` (TEXT), `created_at` (TIMESTAMPTZ), `reviewed_at` (TIMESTAMPTZ NULL).

---

### 2.3 Job Postings & Bulk Batches (`apps.jobs`)

#### `jobs_bulk_batch`
- `id` (UUID PK), `uploaded_by_id` (FK -> `accounts_user`), `filename` (VARCHAR(255)), `total_rows` (INT), `processed_rows` (INT), `status` (VARCHAR(20): `QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`), `error_summary` (TEXT), `created_at` (TIMESTAMPTZ), `completed_at` (TIMESTAMPTZ NULL).

#### `jobs_posting`
- `id` (UUID PK), `submitted_by_id` (FK -> `accounts_user`), `recruiter_id` (FK -> `recruiters_profile` NULL), `batch_id` (FK -> `jobs_bulk_batch` NULL), `title` (VARCHAR(255) INDEX), `company_name` (VARCHAR(200)), `company_profile` (TEXT), `description` (TEXT NOT NULL), `requirements` (TEXT), `benefits` (TEXT), `salary_min` (DECIMAL(12,2) NULL), `salary_max` (DECIMAL(12,2) NULL), `salary_currency` (VARCHAR(10) DEFAULT 'USD'), `employment_type` (VARCHAR(40)), `location` (VARCHAR(200)), `is_remote` (BOOLEAN DEFAULT FALSE), `contact_email` (VARCHAR(255)), `contact_phone` (VARCHAR(50)), `application_url` (VARCHAR(1000)), `completeness_score` (FLOAT), `consistency_flags` (JSONB/JSON), `created_at` (TIMESTAMPTZ INDEX).

#### `jobs_saved`
- `id` (UUID PK), `user_id` (FK -> `accounts_user`), `job_id` (FK -> `jobs_posting`), `notes` (TEXT), `created_at` (TIMESTAMPTZ). Unique constraint `(user_id, job_id)`.

---

### 2.4 AI Analysis & XAI (`apps.analysis`)

#### `analysis_model_version`
- `id` (UUID PK), `name` (VARCHAR(100)), `model_type` (VARCHAR(40): `LOGREG`, `RF`, `SVM`, `XGB`, `DISTILBERT`, `BERT`, `HYBRID`), `version_tag` (VARCHAR(50)), `artifact_path` (VARCHAR(500)), `metrics` (JSONB/JSON), `is_active` (BOOLEAN DEFAULT FALSE), `trained_at` (TIMESTAMPTZ).

#### `analysis_result`
- `id` (UUID PK), `job_id` (FK -> `jobs_posting`), `model_version_id` (FK -> `analysis_model_version` NULL), `nlp_features` (JSONB/JSON), `ml_scores` (JSONB/JSON), `dl_score` (FLOAT NULL), `recruiter_risk_score` (FLOAT NULL), `url_risk_score` (FLOAT NULL), `final_risk_score` (FLOAT NOT NULL INDEX), `risk_band` (VARCHAR(30) INDEX), `confidence` (FLOAT), `uncertainty` (FLOAT), `scam_categories` (JSONB/JSON), `disclaimer` (TEXT), `created_at` (TIMESTAMPTZ INDEX).

#### `analysis_xai_explanation`
- `id` (UUID PK), `analysis_id` (OneToOne FK -> `analysis_result`), `shap_top_features` (JSONB/JSON), `lime_token_weights` (JSONB/JSON), `highlighted_sentences` (JSONB/JSON), `counterfactuals` (JSONB/JSON), `human_summary` (TEXT), `created_at` (TIMESTAMPTZ).

---

### 2.5 URL, Document & Message Security Checks (`apps.security_checks`)

#### `security_url_check`
- `id` (UUID PK), `analysis_id` (FK -> `analysis_result` NULL), `submitted_by_id` (FK -> `accounts_user`), `raw_url` (VARCHAR(2048)), `normalized_domain` (VARCHAR(255) INDEX), `is_https` (BOOLEAN), `is_shortener` (BOOLEAN), `impersonated_brand` (VARCHAR(200)), `lexical_features` (JSONB/JSON), `risk_score` (FLOAT), `risk_indicators` (JSONB/JSON), `created_at` (TIMESTAMPTZ).

#### `security_document_analysis`
- `id` (UUID PK), `uploaded_by_id` (FK -> `accounts_user`), `filename` (VARCHAR(255)), `mime_type` (VARCHAR(100)), `sha256_hash` (VARCHAR(64) INDEX), `is_duplicate` (BOOLEAN DEFAULT FALSE), `extracted_text` (TEXT), `metadata_json` (JSONB/JSON), `payment_clause_flags` (JSONB/JSON), `extracted_contacts` (JSONB/JSON), `risk_score` (FLOAT), `risk_band` (VARCHAR(30)), `created_at` (TIMESTAMPTZ).

#### `security_message_analysis`
- `id` (UUID PK), `submitted_by_id` (FK -> `accounts_user`), `channel` (VARCHAR(20): `EMAIL`, `WHATSAPP`, `SMS`), `sender_address` (VARCHAR(255)), `subject` (VARCHAR(500)), `body_masked` (TEXT), `header_findings` (JSONB/JSON), `phishing_phrases` (JSONB/JSON), `impersonation_flags` (JSONB/JSON), `risk_score` (FLOAT), `classification` (VARCHAR(40)), `created_at` (TIMESTAMPTZ).

---

### 2.6 Governance, Fraud Reports & Analytics (`apps.governance`)

#### `governance_fraud_report`
- `id` (UUID PK), `reporter_id` (FK -> `accounts_user`), `job_id` (FK -> `jobs_posting` NULL), `recruiter_id` (FK -> `recruiters_profile` NULL), `category` (VARCHAR(60)), `description` (TEXT), `evidence_urls` (JSONB/JSON), `status` (VARCHAR(30): `OPEN`, `UNDER_REVIEW`, `CONFIRMED_FRAUD`, `DISMISSED`, `APPEALED`), `assigned_analyst_id` (FK -> `accounts_user` NULL), `resolution_notes` (TEXT), `created_at` (TIMESTAMPTZ), `resolved_at` (TIMESTAMPTZ NULL).

#### `governance_system_config`
- `id` (INT PK DEFAULT 1), `threshold_low_max` (INT DEFAULT 20), `threshold_moderate_max` (INT DEFAULT 40), `threshold_suspicious_max` (INT DEFAULT 60), `threshold_high_max` (INT DEFAULT 80), `ensemble_weights` (JSONB/JSON), `retention_days` (INT DEFAULT 365), `updated_by_id` (FK -> `accounts_user` NULL), `updated_at` (TIMESTAMPTZ).

#### `governance_audit_log`
- `id` (UUID PK), `actor_id` (FK -> `accounts_user` NULL), `action` (VARCHAR(100) INDEX), `target_type` (VARCHAR(80)), `target_id` (VARCHAR(100)), `ip_address` (INET/VARCHAR), `details` (JSONB/JSON), `created_at` (TIMESTAMPTZ INDEX).

---

## 3. Indexing & Retention Strategy

- **Composite Indexes:** `(submitted_by_id, created_at DESC)` on `jobs_posting`, `(risk_band, created_at DESC)` on `analysis_result`, `(status, created_at DESC)` on `governance_fraud_report`.
- **Retention & Privacy:** Automated Celery beat task purges or anonymizes raw uploaded documents, message bodies, and expired sessions past `retention_days` while preserving anonymized aggregate metrics and immutable audit trails.

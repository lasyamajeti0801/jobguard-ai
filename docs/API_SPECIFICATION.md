# REST API Specification
## JobGuard AI (`/api/v1`)

**Base URL:** `/api/v1`  
**Authentication:** Bearer JWT (`Authorization: Bearer <access_token>`)  
**Interactive Docs:** `/api/v1/schema/` (OpenAPI 3.0), `/api/v1/docs/` (Swagger UI)

---

## 1. Standard Response & Error Format

All errors return structured JSON:
```json
{
  "error": {
    "code": "validation_error",
    "message": "Invalid input parameters.",
    "details": { "field": ["Reason"] },
    "request_id": "req_9f21a..."
  }
}
```

Every prediction response includes the non-definitive disclaimer:
```json
"disclaimer": "Risk scores are probabilistic indicators for decision support and do not constitute definitive proof of fraud."
```

---

## 2. Endpoint Reference by Module

### 2.1 Health & System
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health/` | Public | Liveness & DB/Redis readiness check |

### 2.2 Authentication & Accounts (Module 1)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register/` | Public | Register user (`JOB_SEEKER` or `RECRUITER`) |
| `POST` | `/auth/login/` | Public | Issue JWT access & refresh tokens; log activity |
| `POST` | `/auth/token/refresh/` | Public | Rotate refresh token and issue new access token |
| `POST` | `/auth/logout/` | Authenticated | Revoke current refresh token & session |
| `POST` | `/auth/verify-email/` | Public | Verify account email via signed token |
| `POST` | `/auth/password-reset/` | Public | Request password reset token |
| `POST` | `/auth/password-reset/confirm/` | Public | Complete password reset |
| `GET` | `/auth/me/` | Authenticated | Retrieve current user profile & preferences |
| `PATCH` | `/auth/me/` | Authenticated | Update profile or notification/security settings |
| `GET` | `/auth/sessions/` | Authenticated | List active sessions |
| `DELETE` | `/auth/sessions/{id}/` | Authenticated | Revoke specific session |
| `GET` | `/auth/login-history/` | Authenticated | View user's login activity history |

### 2.3 Job Posting & Hybrid AI Analysis (Modules 2–5, 8–10)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/jobs/analyze/` | Authenticated | Submit single job posting for real-time Hybrid AI + XAI analysis |
| `POST` | `/jobs/bulk-analyze/` | Authenticated | Upload CSV/JSON for async Celery batch analysis |
| `GET` | `/jobs/bulk-batches/{id}/` | Owner / Analyst / Admin | Poll bulk analysis job status and summary |
| `GET` | `/jobs/` | Authenticated (scoped) | List analyzed jobs (filtered by risk band, date, search) |
| `GET` | `/jobs/{id}/` | Owner / Analyst / Admin | Retrieve job details, risk breakdown, and XAI explanation |
| `GET` | `/jobs/{id}/report/` | Owner / Analyst / Admin | Download PDF/JSON explanation report |
| `POST` | `/jobs/{id}/save/` | Job Seeker | Bookmark job posting |
| `DELETE` | `/jobs/{id}/save/` | Job Seeker | Remove bookmark |
| `GET` | `/jobs/saved/` | Job Seeker | List saved job postings |

#### Sample `POST /api/v1/jobs/analyze/` Request
```json
{
  "title": "Remote Data Entry Clerk - $65/hr Immediate Start",
  "company_name": "Global Apex Staffing",
  "description": "No experience needed. Pay $150 refundable registration fee via wire transfer to start today.",
  "salary_min": 120000,
  "salary_max": 135000,
  "employment_type": "FULL_TIME",
  "location": "Remote",
  "is_remote": true,
  "contact_email": "hr.apex.staffing@gmail.com",
  "application_url": "https://bit.ly/apply-apex-fast"
}
```

#### Sample Response (`201 Created`)
```json
{
  "job_id": "7a82e9f4-...",
  "analysis_id": "2c19b301-...",
  "final_risk_score": 88.4,
  "risk_band": "VERY_HIGH_RISK",
  "confidence": 0.91,
  "uncertainty": 0.09,
  "completeness_score": 45.0,
  "scam_categories": ["ADVANCE_PAYMENT_REQUEST", "UNREALISTIC_SALARY", "URGENT_RECRUITMENT"],
  "component_scores": {
    "nlp_heuristic": 84.0,
    "ml_ensemble": 89.2,
    "bert_contextual": 91.5,
    "recruiter_risk": 78.0,
    "url_phishing": 82.0
  },
  "xai": {
    "shap_top_features": [
      { "feature": "advance_fee_phrase", "impact": 0.34 },
      { "feature": "free_email_hr", "impact": 0.19 }
    ],
    "highlighted_sentences": [
      { "sentence": "Pay $150 refundable registration fee via wire transfer to start today.", "score": 0.94 }
    ],
    "counterfactuals": [
      "Removing upfront payment requirements and providing a verified corporate domain reduces predicted risk substantially."
    ],
    "human_summary": "High likelihood of advance-fee recruitment scam driven by payment demands, shortened URL, and generic webmail HR contact."
  },
  "disclaimer": "Risk scores are probabilistic indicators for decision support and do not constitute definitive proof of fraud."
}
```

### 2.4 Recruiter Verification (Modules 6 & 14)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/recruiters/me/` | Recruiter | Get recruiter profile & risk/reputation status |
| `PATCH` | `/recruiters/me/` | Recruiter | Update recruiter & company info (triggers domain checks) |
| `POST` | `/recruiters/verification-requests/` | Recruiter | Upload verification documents for review |
| `GET` | `/recruiters/verification-requests/` | Recruiter / Analyst / Admin | List verification request history |
| `POST` | `/recruiters/verification-requests/{id}/review/` | Analyst / Admin | Approve, flag, or reject verification |
| `GET` | `/recruiters/{id}/risk/` | Authenticated | View public recruiter verification badge & risk indicators |
| `POST` | `/recruiters/allegations/{report_id}/appeal/` | Recruiter | Submit correction/appeal response |

### 2.5 URL, Document & Message Security Checks (Modules 7, 11, 12)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/security/url-check/` | Authenticated | Static URL structure, shortener, brand-similarity & risk scoring |
| `POST` | `/security/document-analyze/` | Authenticated | Upload PDF/image offer letter for OCR, metadata & clause scan |
| `GET` | `/security/documents/` | Owner / Analyst / Admin | List analyzed documents |
| `POST` | `/security/message-analyze/` | Authenticated | Analyze email headers/body, WhatsApp, or SMS recruitment text |
| `GET` | `/security/messages/` | Owner / Analyst / Admin | List analyzed messages |

### 2.6 Fraud Reports, Governance & Admin (Modules 15, 18)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/reports/` | Authenticated | Submit fraud allegation against a job/recruiter |
| `GET` | `/reports/` | Owner / Analyst / Admin | List fraud reports (filtered by status/category) |
| `PATCH` | `/reports/{id}/moderate/` | Analyst / Admin | Adjudicate fraud report (`CONFIRMED_FRAUD`, `DISMISSED`, etc.) |
| `GET` | `/admin/users/` | Admin | List and search platform users |
| `PATCH` | `/admin/users/{id}/` | Admin | Update user role or active status |
| `GET` | `/admin/config/` | Analyst / Admin | Read current thresholds and ensemble weights |
| `PATCH` | `/admin/config/` | Admin | Update thresholds, weights, or retention days (audited) |
| `GET` | `/admin/audit-logs/` | Admin | Query immutable system audit logs |
| `GET` | `/admin/models/` | Analyst / Admin | View registered ML/DL models & validation metrics |
| `POST` | `/admin/models/{id}/activate/` | Admin | Promote validated model version to active inference |

### 2.7 Analytics & Exports (Modules 16 & 17)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/analytics/overview/` | Authenticated (scoped) / Analyst / Admin | Daily counts, monthly trends, category & risk distributions |
| `GET` | `/analytics/model-comparison/` | Analyst / Admin | Benchmark metrics across LR, RF, SVM, XGBoost, BERT, Hybrid |
| `GET` | `/analytics/export/?format=csv|xlsx|pdf` | Authenticated (scoped) / Analyst / Admin | Export filtered fraud analytics report |

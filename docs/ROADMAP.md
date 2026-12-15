# Development Roadmap
## JobGuard AI

**Target Cadence:** 8 Milestones | 20 Core Modules | 200 Scoped Issues & Pull Requests  

---

## Milestone Plan

| Milestone | Scope (Modules) | Issues | Target State |
| :--- | :--- | :--- | :--- |
| **M1: Foundation & Security Identity** | Module 1 (Auth & RBAC), Module 18 (Core Security Foundations), Module 20 (Base CI/Docker) | #001–#010, #171–#175, #191–#195 | Closed / Merged |
| **M2: Ingestion, NLP & Traditional ML** | Module 2 (Job Posting Analysis), Module 3 (NLP), Module 4 (ML Pipeline) | #011–#040 | Closed / Merged |
| **M3: Deep Learning, Recruiter & URL Safety** | Module 5 (BERT/DistilBERT), Module 6 (Recruiter Verification), Module 7 (URL/Phishing) | #041–#070 | Closed / Merged |
| **M4: Scam Typology, XAI & Risk Scoring** | Module 8 (Scam Detection), Module 9 (Explainable AI), Module 10 (Risk Scoring) | #071–#100 | Closed / Merged (Completes 100 Merged PR Milestone) |
| **M5: Document & Multi-Channel Inspection** | Module 11 (Document/OCR), Module 12 (Email/WhatsApp/SMS) | #101–#120 | Staged Feature PRs |
| **M6: Role-Specific Dashboards** | Module 13 (Job Seeker UI), Module 14 (Recruiter UI), Module 15 (Admin UI) | #121–#150 | Staged Feature PRs |
| **M7: Research, Evaluation & Analytics** | Module 16 (EMSCAD Research & Ablations), Module 17 (Reporting & Exports) | #151–#170 | Staged Research & Analytics PRs |
| **M8: Enterprise Hardening, QA & Release** | Module 18 (Privacy/Encryption), Module 19 (Test/E2E/A11y), Module 20 (Deployment/Docs) | #176–#190, #196–#200 | Staged Release & QA PRs |

---

## Stability & Branching Policy

1. `main` must remain deployable and pass backend `pytest` + frontend `npm run lint && npm run build` at every merge.
2. Every issue `#NNN` maps 1:1 to a dedicated branch (`feat/NNN-...`, `ml/NNN-...`, `test/NNN-...`, `docs/NNN-...`) and PR.
3. No empty commits, duplicate PRs, or unverified metrics are permitted.
4. Bulk GitHub issue/PR operations require explicit repository owner approval.

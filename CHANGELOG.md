# Changelog

All notable changes to **JobGuard AI** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial repository structure covering frontend, backend, ML/NLP pipelines, datasets, experiments, tests, docs, and deployment.
- Governance files: `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `LICENSE`, `.gitignore`, `.env.example`, `docker-compose.yml`.
- Phase 1 documentation suite: SRS, System Architecture, Database Schema, REST API Specification, Development Roadmap, 200-Task Backlog with Acceptance Criteria, and Progress Tracker.
- Runnable baseline Django REST API health service and React + TypeScript + Vite + Tailwind frontend shell with CI workflow.
- **Module 1 (Authentication & Authorization, Issues #1–#10 / PRs #11–#20):** Custom UUID `User` model with 4 RBAC roles, registration with password validation, JWT login with refresh rotation and logout blacklisting, signed email verification, single-use password reset, RBAC permission classes, active session tracking/revocation, login activity audit trail, profile/security preferences API, and full integration test suite.
- **Module 2 (Job Posting Analysis, Issues #21–#30 / PRs #31–#40):** `JobPosting`, `BulkJobBatch`, and `SavedJob` models, manual submission/listing/bookmark APIs with RBAC scoping, title/company/currency-aware salary/employment-type/location consistency analyzers, obfuscated contact & keyword extractor with PII masking, 0–100 completeness rubric, and Celery-ready CSV/JSON bulk analysis with malformed-row isolation.
- **Module 3 (Natural Language Processing, Issues #41–#50 / PRs #51–#60):** Idempotent HTML/Unicode text cleaner, negation-preserving tokenizer, POS-aware lemmatizer, leakage-free TF-IDF extractor with joblib persistence, NER (`ORG`, `MONEY`, `GPE`, `PERSON`), sentiment/hype scorer, urgency & scarcity span detector, manipulative language classifier, versioned suspicious phrase matcher, and unified `NLPPipeline` benchmarked under latency budget.
- **Module 4 (Machine Learning, Issues #61–#70 / PRs #71–#80):** Scikit-learn `FeatureUnion` unifying TF-IDF and NLP numeric cues, Logistic Regression, Random Forest, Platt-calibrated LinearSVC, imbalance-weighted XGBoost, Chi2/MI/L1 feature selection study, stratified Grid/Randomized hyperparameter tuning, leakage-free fold-only SMOTE vs class-weight comparison, Stratified K-Fold CV runner, weighted soft-voting `WeightedMLEnsemble`, and Django `ModelVersion` registry.

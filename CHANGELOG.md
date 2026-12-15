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

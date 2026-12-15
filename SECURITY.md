# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in JobGuard AI, please do **not** open a public issue with exploit details. Instead, contact the maintainers privately through GitHub Security Advisories or email the repository administrator.

We aim to acknowledge vulnerability reports within **48 hours** and provide a remediation timeline within **7 business days**.

## Security Architecture & Guardrails

1. **Untrusted Link Safety:** JobGuard AI analyzes URLs statically and via passive DNS/metadata checks. The application and its workers must **never** fetch, execute, or render untrusted external web pages or active scripts in the user's browser or backend workers.
2. **File Upload Hardening:** Uploaded PDFs and images are validated by MIME type, magic bytes, and size limits, stored outside executable paths, and processed in isolated text/OCR extraction pipelines.
3. **Authentication & RBAC:** Short-lived JWT access tokens, rotating refresh tokens, strict role-based permission classes (`Job Seeker`, `Recruiter`, `Fraud Analyst`, `Administrator`), rate limiting, and audit logging on sensitive actions.
4. **Secrets Management:** Never commit `.env` files, API keys, private keys, or database dumps. All secrets must be injected via environment variables.
5. **Responsible AI Predictions:** Fraud scores are probabilistic decision-support metrics (0–100) and are never presented as definitive legal determinations.

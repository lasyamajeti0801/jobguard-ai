# Contributing to JobGuard AI

Thank you for contributing to JobGuard AI. All contributions follow a structured, issue-driven engineering workflow to keep `main` stable, auditable, and reproducible.

## Development Workflow

1. **Select an Issue:** Pick an open issue from the [200-Task Backlog](docs/BACKLOG_200_TASKS.md) or GitHub Issues.
2. **Create a Dedicated Branch:**
   - `feat/<issue-id>-<short-slug>` for features
   - `fix/<issue-id>-<short-slug>` for bug fixes
   - `test/<issue-id>-<short-slug>` for test suites
   - `docs/<issue-id>-<short-slug>` for documentation
   - `ml/<issue-id>-<short-slug>` for modeling and experiments
3. **Implement Incrementally:** Write clean, typed, well-documented code with real implementations (no placeholder stubs).
4. **Add Tests & Run Checks:** Ensure `pytest`, `eslint`, TypeScript checks, and security checks pass locally.
5. **Commit Meaningfully:** Follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`).
6. **Open a Pull Request:** Fill out the PR template completely:
   - Clear title & related issue (`Closes #<id>` or `Refs #<id>`)
   - Problem description & implementation summary
   - Testing evidence (commands run and outputs)
   - Acceptance criteria checklist
   - Known limitations
   - Review checklist

## Code Quality Standards

- **Backend (Python):** PEP 8, type hints, docstrings on public classes/functions, parameterized queries via Django ORM, explicit DRF serializer validation.
- **Frontend (TypeScript/React):** Strict TypeScript, ESLint clean, accessible semantic HTML/ARIA attributes, responsive Tailwind layouts supporting light and dark modes.
- **AI/ML:** Pin random seeds for reproducibility, prevent train/test data leakage, never fabricate metrics or dataset statistics.
- **Security:** Never commit `.env`, credentials, PII, or restricted third-party datasets.

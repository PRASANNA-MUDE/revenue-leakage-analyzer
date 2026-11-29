# Standing Agent Rules for Revenue Leakage Analyzer

1. **Single Source of Truth:** Always read `PLAN.md` before writing or modifying code. Never deviate from the CSV column names, accounting formulas, or FastAPI endpoint paths defined in `PLAN.md`.
2. **Backend First, Frontend Second:** Keep all data processing, validation, and financial calculations in `backend/` (Python + FastAPI + Pandas + DuckDB). Never perform financial reconciliation math in React/Next.js.
3. **Strict Typing & Error Handling:** Every FastAPI endpoint must return clean JSON with Pydantic response models. Never return raw tracebacks to the frontend.
4. **No Placeholder Data in UI:** The Next.js frontend must fetch live data from `http://localhost:8000/api/...` endpoints—never hardcode mock metrics in React components.
5. **Verify After Every Step:** After creating a script or service, run it in the terminal to confirm zero syntax, import, or runtime errors before reporting completion.

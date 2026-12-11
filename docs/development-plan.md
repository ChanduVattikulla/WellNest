# WellNest — Phased Development Plan & Testing Strategy

**Document type:** Implementation Roadmap & QA Plan  
**Version:** 1.2 (Phase 0 Corrected Baseline)  
**Architecture reference:** [`architecture.md`](architecture.md)

---

## 1. Approved 10-Phase Implementation Roadmap

Each phase concludes with automated test execution, browser verification (desktop & mobile), documentation sync, and approval before starting the next phase.

### Phase 0 — Requirements & Architecture *(Completed)*
- Read SRS and Master Prompt completely.
- Lock product/technical decisions, database schema, ownership invariants, interval exclusion constraints, date-boundary rules, timezone preservation, refresh-token family security, CSRF/CORS/session rules, and test DB safeguards.
- **Completion criteria:** Approved [`architecture.md`](architecture.md) and [`development-plan.md`](development-plan.md).

### Phase 1 — Project Foundation *(Scaffolded & Guard-Verified; awaiting local PostgreSQL credentials)*
- Initialize `backend/` (FastAPI, SQLAlchemy 2.x, Alembic, Pytest, Ruff) and `frontend/` (Vite, React, TypeScript, Tailwind CSS, Lucide, Vitest).
- Configure `.env.example`, PostgreSQL connection (dev + guarded `*_test` DB with `0001_enable_btree_gist` migration), `GET /health`, unified-origin deployment assets (`deployment/Dockerfile`, `deployment/render.yaml`), and initial `README.md`.
- **Completion criteria:** Both apps start locally, test-DB safety guardrails and baseline tests/linters pass; live PostgreSQL `GET /health` `200 ok` and `alembic upgrade head` pending local DB credentials/provisioning.

### Phase 2 — Design System & Application Shell *(Completed & Browser-Verified)*
- Implement design tokens (light/dark themes, `#171827`, `#6C63FF`, `#A99BFF`, `#F5F4FA`, semantic colors) and reusable UI primitives (`Button`, `Card`, `Input`, `Dialog`, `Badge`, `EmptyState`, `LoadingState`, `ErrorBanner`).
- Build responsive 6-section shell (`Home`, `Wellness`, `Habits`, `Progress`, `Insights`, `Profile`), compact mobile bottom nav, dashboard skeleton, `GET /api/v1/features`, `ComingSoonModal`, and `Future Roadmap` (`Planned`) section.
- **Completion criteria:** Shell, responsive navigation, theme switching, and static Coming Soon / Planned previews verified by unit tests and browser review with zero fake data or stub API calls. *(Completed)*

### Phase 3 — Authentication & User Management *(Next — Blocked on PostgreSQL provisioning)*
- Implement `users`, `user_sessions` (with `UNIQUE (id, user_id)`), and `refresh_tokens` (with composite FKs ensuring `user_id`, `parent_token_id`, and `replaced_by_token_id` belong to the same session) models/migrations, Argon2id hashing, `GET /api/v1/auth/csrf`, HttpOnly cookie JWT + refresh-token family rotation + reuse detection, active-session check in `get_current_user`, two-layer CSRF, strict CORS, and `POST /api/v1/auth/change-password` session revocation.
- Build `/register`, `/login`, protected route guards, Profile settings (display name, IANA timezone, theme, change password), `/privacy`, `/about`, JSON data export (`GET /users/me/export`), and password-confirmed permanent account deletion (`DELETE /users/me`).
- **Completion criteria:** Full auth, CSRF pre-login init, refresh reuse revocation, DB composite token-family constraints, password-change invalidation, cross-user isolation, export, and hard-deletion tests pass.

### Phase 4 — Mood Center & Journal
- Implement `mood_entries` and `journal_entries` models/migrations (with immutable `local_date`/`entry_date` and `timezone_at_entry`).
- Build 5-point mood logger + optional feeling tags & note, mood history, distraction-free journal editor with tags/search/filter, and Dashboard quick mood/journal triggers.
- **Completion criteria:** CRUD, search/filtering, PII log redaction, timezone date preservation, validation, and cross-user isolation tests pass in Pytest and browser.

### Phase 5 — Habit Engine
- Implement `habits`, `habit_schedule_versions`, `habit_pause_periods`, `habit_logs` migrations with composite `(habit_id, user_id)` ownership FKs, GIST exclusion constraints (no overlapping schedules or pause periods), PostgreSQL `DEFERRABLE INITIALLY DEFERRED` constraint trigger `trg_habit_schedule_continuity` (verifying initial `start_date`, consecutive gap-free dates, and final `effective_to IS NULL`), `archived_from`, and unique `(habit_id, log_date)`.
- Write unit tests for schedule/streak/pause/post-log-pause/timezone/weekly-target/archive rules **first**, then expose API routes and Habits + Dashboard checklist UI (all 6 tracking types including `frequency` vs `weekly_target`, build/reduce, challenges, pause/resume/archive, partial progress saving, and `"Pause starts tomorrow"` handling when paused after logging today).
- **Completion criteria:** Exhaustive unit & integration tests pass for all schedule types, version transitions, pause freezes, post-log today pause validity, partial ISO-week pauses, midweek `weekly_target` edits, archived/ended spans, timezone preservation, duplicate prevention, and DB/API ownership/continuity constraints; full UI verified in browser.

### Phase 6 — Progress Center
- Implement real-data aggregation endpoints and Recharts/heatmap components: mood timeline, mood distribution, weekly activity heatmap (including preserved archived/ended logs), habit completion percentages, current & longest streaks, weekly/monthly summaries, and non-judgmental V1 participation milestones (`achievements` + `user_achievements`).
- **Completion criteria:** Visualizations match DB records across empty, partial, archived, ended, and multi-week datasets.

### Phase 7 — Wellness Toolkit
- Seed `exercises` catalog (guided breathing, grounding, relaxation) and implement `exercise_logs`.
- Build accessible exercise player (clear instructions, keyboard controls, `prefers-reduced-motion` support, optional completion logging, non-medical disclaimer) and Dashboard suggested exercise card.
- **Completion criteria:** Exercises work on desktop and mobile viewports with accurate optional logging.

### Phase 8 — Insights & Complete Coming Soon Previews
- Implement rule-based `GET /insights/summary` computed strictly from stored user records (weekly mood count, habit completions, most consistent habit, weekly activity summary).
- Complete all inline `Coming Soon` previews (AI insights, sentiment analysis, AI journal summaries, personalized recommendations, voice journaling, habit predictions, smart reminders, advanced analytics/reports, extra mindfulness programs) and `Planned` roadmap cards.
- **Completion criteria:** Real-data insights verified; every visible control works; Coming Soon/Planned controls make zero API calls and display zero fake results.

### Phase 9 — Quality, Security & Accessibility Audit
- Run full backend (`pytest`), frontend (`vitest`), and Playwright E2E journey tests.
- Audit cross-user isolation, CSRF enforcement, token reuse revocation, log redaction (zero journal/mood text in logs), mobile/desktop responsiveness, contrast, keyboard navigation, and console/network cleanliness.
- **Completion criteria:** All release-critical tests pass with zero open security or data-integrity defects.

### Phase 10 — Deployment & Handover
- Configure production environment (same-site origin topology for `SameSite=Lax` cookies, HTTPS, secrets, managed PostgreSQL with `btree_gist`, automated backups, Alembic production migration).
- Verify live `/health` and end-to-end user journey; finalize operational `README.md`.
- **Completion criteria:** Production deployment verified end-to-end.

---

## 2. Testing Strategy

### 2.1 Test Database Safety Guards (`backend/tests/conftest.py`)
- Strictly requires `APP_ENV == "test"` before connecting to PostgreSQL or running Alembic migrations (aborts immediately with `RuntimeError` for `"development"`, `"staging"`, `"production"`, or unset).
- Uses `TEST_DATABASE_URL` exclusively and **never** falls back to `DATABASE_URL` (aborts if `TEST_DATABASE_URL` is missing or equals `DATABASE_URL`).
- Aborts with `RuntimeError` if the parsed hostname in `TEST_DATABASE_URL` is non-local (`localhost`, `127.0.0.1`, `::1`, or local test container host) or if the database name does not end with `_test`.

### 2.2 Backend Unit Tests (`pytest`)
- **Habit Engine & Date Boundaries:**
  - All 6 tracking types (`binary`, `quantity`, `duration`, `frequency`, `avoidance`, `routine`), build vs reduce, partial progress saved without incrementing streaks.
  - Clear separation of `frequency` (multi-count within a day) vs `weekly_target` (ISO weeks Mon–Sun).
  - Schedule version edit transitions: unlogged today (`effective_from = today`), already-logged today (`effective_from = today + 1`), midweek `weekly_target` changes (`effective_from = next_monday`), and contiguous gap-free version ranges.
  - Pause period behavior: freeze streak, exclude from scheduled denominator, partial ISO-week pause (full target met -> credited; target unmet -> frozen/non-breaking).
  - **Post-log pause behavior:** Pausing a habit *after* today's log is recorded sets `paused_from = today_local + 1`, keeps `is_paused_on(today_local) == False`, preserves today's checklist presence and daily completion progress, starts the pause tomorrow, and deletes the pending future pause row if resumed today.
  - Archived and ended habits: evaluation stops at `eval_end`, post-log archive (`archived_from = today_local + 1`) keeps today's completion valid, historical logs remain preserved in heatmap/longest-streak, archived habits excluded from future Today checklists and denominators.
  - Timezone change preservation: historical `local_date`, `entry_date`, `log_date`, `start_date`, and `effective_from` remain untouched after `users.timezone` changes.
- **Insights & Milestones:** Rule-based summaries and non-judgmental milestones on empty, partial, and multi-week histories.

### 2.3 Backend Integration Tests (`pytest` + `httpx` against `*_test` PostgreSQL)
- **Test-DB Safety Guard Tests:** Verify fixture/startup fails closed when `APP_ENV != "test"`, when `TEST_DATABASE_URL` is unset (no `DATABASE_URL` fallback), or when target DB lacks `_test` suffix or uses a non-local host.
- **Authentication, Cookies, CSRF & Sessions:**
  - Pre-login `GET /api/v1/auth/csrf` initialization; `POST /auth/login` and `POST /auth/register` reject missing/mismatched `X-CSRF-Token` or invalid `Origin`/`Referer` (`403`).
  - Refresh-token rotation updates `used_at` and `replaced_by_token_id`.
  - **Refresh-token database integrity:** Direct DB tests verifying composite FKs reject inserting a `refresh_tokens` row with mismatched `(session_id, user_id)`, a `parent_token_id` or `replaced_by_token_id` from a different session, or branching token chains.
  - **Refresh-token reuse detection:** Replaying an already-rotated refresh token returns `401` and revokes the entire `user_sessions` row (`revoked_reason = 'token_reuse'`), causing subsequent requests with both the legitimate rotated refresh token and the active `wellnest_access` JWT (`sid` check) to fail with `401`.
  - **Active-session validation & password change:** Logout or `POST /auth/change-password` immediately invalidates existing `wellnest_access` JWTs and all `user_sessions` (`revoked_reason = 'password_change'`).
- **Database & API Ownership & Continuity Isolation:**
  - Cross-user `GET`/`PATCH`/`DELETE`/`POST` attempts across moods, journals, habits, schedule versions, pause periods, logs, and exports return `404`.
  - Direct SQL / ORM test verifying PostgreSQL composite FKs reject mismatched `(habit_id, user_id)` or `(schedule_version_id, habit_id, user_id)` writes.
  - PostgreSQL `EXCLUDE USING gist` constraint tests verifying overlapping `habit_schedule_versions` and overlapping `habit_pause_periods` are rejected at DB level.
  - PostgreSQL `trg_habit_schedule_continuity` constraint-trigger tests verifying transactions fail at `COMMIT` if initial `effective_from != start_date`, if a date gap exists between consecutive versions, or if the final version has non-null `effective_to`, while `DELETE /habits/{id}` cascade succeeds cleanly.
  - Integration test verifying pausing a habit via API after logging today keeps today's item and completion rate valid on `GET /dashboard/today` while marking the habit paused starting tomorrow.
  - Duplicate daily `habit_logs` prevention (`UNIQUE (habit_id, log_date)`), future `log_date` rejection (`422`), JSON export completeness, cascade account deletion.
- **Security & Feature Gates:**
  - Log-redaction test verifying journal `content` and mood/habit `note` never appear in captured logs or validation error responses.
  - Disabled feature flag endpoints return `501`/`403`.

### 2.4 Frontend Tests (`Vitest` + `React Testing Library`)
- Design system primitives, light/dark theme toggle, responsive navigation, form validation, empty/loading/error states, keyboard accessibility & ARIA labels.
- Coming Soon & Planned preview tests verifying **zero** API calls and zero fabricated metrics when clicked.

### 2.5 End-to-End Tests (`Playwright`)
- Full SRS §11.3 journey against live frontend + FastAPI + PostgreSQL: Register -> Login -> Log Mood -> Create/Edit/Search Journal -> Create Custom Habit -> Complete Habit -> Review Progress & Insights -> Complete Guided Exercise -> Export Data -> Change Password / Logout.

---

## 3. Technical Risks & Mitigations

| Risk | Mitigation |
|---|---|
| **Python 3.14.3 package wheels** (`passlib` broken on 3.13+, `psycopg2` lag) | Use `pwdlib[argon2]` + `psycopg[binary]` v3 + latest Pydantic v2 / SQLAlchemy 2.x; verify wheel installs in Phase 1 (fallback: Python 3.12/3.13 venv if any package lacks 3.14 wheels). |
| **PostgreSQL `btree_gist` extension** | Enabled via `CREATE EXTENSION IF NOT EXISTS btree_gist;` in Alembic migration 0001; `btree_gist` is a trusted built-in contrib extension in PG 16–18 and Render managed PostgreSQL. |
| **Cross-site cookies on `*.onrender.com`** | Serve frontend and `/api/*` under a same-site origin in production (or sibling custom subdomains with `COOKIE_DOMAIN` for `wellnest_csrf`) so `HttpOnly` + `SameSite=Lax` cookies work reliably across Safari/Chrome/mobile. |
| **React 19 vs Recharts v2 peer deps & Tailwind v4** | Lock compatible versions explicitly in Phase 1 (`React 18.3 LTS` + `Recharts v2` or verified `Recharts v3`, and explicitly pinned Tailwind CSS version). |

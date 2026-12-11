# WellNest — System Architecture & Phase 0 Decisions

**Document type:** Architecture & Technical Decision Record  
**Version:** 1.2 (Phase 0 Corrected Baseline)  
**Source of truth:** [`WellNest_SRS_v1.0.md`](WellNest_SRS_v1.0.md) & [`WellNest_Antigravity_Master_Prompt.md`](WellNest_Antigravity_Master_Prompt.md)

---

## 1. Approved Product & Architectural Decisions

The following Phase 0 decisions are locked for Version 1 implementation:

1. **Roadmap:** Follow the 10-phase implementation workflow (Phase 0 through Phase 10), covering all SRS §13 milestones with per-phase test and browser verification gates.
2. **Authentication & Sessions:** `HttpOnly`, `Secure`, `SameSite=Lax` cookies paired with CSRF protection (`Origin`/`Referer` validation + double-submit `X-CSRF-Token` initialized via `GET /api/v1/auth/csrf`), active-session validation on every authenticated request, refresh-token family history with reuse detection, and full session revocation on password change or logout.
3. **Mood Scale:** 5-point neutral scale (`1: Very Low`, `2: Low`, `3: Neutral`, `4: Good`, `5: Great`) plus optional neutral feeling/context tags (`Calm`, `Focused`, `Tired`, `Stressed`, `Energized`, `Grateful`). Non-diagnostic framing only.
4. **Habit Engine Semantics:**
   - `frequency` (tracking type: count of occurrences *per day*) is distinct from `weekly_target` (schedule type: target active days *per ISO week*).
   - `weekly_target` habits count **consecutive successful ISO weeks (Monday–Sunday)** for streaks.
   - `quantity` / `duration` / `frequency` habits count toward completion/streaks only when the daily target is met (`value >= target_value` for `build`, `value <= target_value` for `reduce`); partial progress is still saved in `habit_logs`.
   - `routine` habits count toward completion/streaks only when all required steps are completed; partial step progress is saved in `habit_logs`.
   - `habit_pause_periods` freeze streaks (neither increment nor break) and are excluded from completion rate denominators; partial ISO-week pauses freeze missed weeks without breaking streaks while still crediting weeks where the full weekly target was reached on active days.
5. **Future Feature Placement:**
   - **Coming Soon** features (SRS §3.2) appear inline inside their relevant sections (`Wellness`, `Habits`, `Insights`, `Profile`) as clickable preview triggers that make zero API calls and display zero fake data.
   - **Planned** features (SRS §3.3) appear in a dedicated **Future Roadmap** section.
6. **Data Export & Account Deletion:** JSON single-archive full data export; password-confirmed permanent account deletion with an explicit final confirmation step.
7. **Test Database:** Dedicated local PostgreSQL test database (`*_test`), strictly guarded against connecting to production or remote databases.

---

## 2. System Architecture & Technology Stack

WellNest Version 1 uses a **modular monolith** architecture:

```text
[ React + Vite + TypeScript + Tailwind CSS + Recharts + Lucide ]
                             │
                HTTPS / JSON (/api/v1/*)
        Cookies (HttpOnly JWT/Refresh) + X-CSRF-Token
                             │
                             ▼
[ FastAPI Modular Monolith ]
  ├── Security & CSRF Middleware (CORS, Origin check, CSRF check, PII-safe logging)
  ├── API Routes (/api/v1/*) — Pydantic validation + Active-Session & Feature Gate dependencies
  ├── Domain Services (Auth/Sessions, User/Export, Mood, Journal, Habit Engine, Progress, Toolkit, Insights)
  └── SQLAlchemy 2.x ORM + Alembic Migrations
                             │
                             ▼
[ PostgreSQL (Production & Guarded Local *_test DB) ]
```

### Technology Stack
- **Frontend:** React (`18.3 LTS` + Recharts v2, or verified React 19 + Recharts v3), Vite, TypeScript, Tailwind CSS, Recharts, Lucide React, Vitest + React Testing Library, Playwright.
- **Backend:** Python, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, `pwdlib[argon2]` (Argon2id — avoids unmaintained `passlib` on Python 3.14), PyJWT, `psycopg[binary]` (v3), Pytest + HTTPX.
- **Database:** PostgreSQL (production PG 16/17+ compatible; local PostgreSQL 18.2 available; `btree_gist` trusted extension enabled in initial migration for database-level interval exclusion constraints).

### Repository Layout

```text
WellNest/
├── AGENTS.md
├── README.md
├── .gitignore
├── docs/
│   ├── WellNest_SRS_v1.0.md
│   ├── WellNest_Antigravity_Master_Prompt.md
│   ├── architecture.md
│   └── development-plan.md
├── backend/
│   ├── alembic.ini
│   ├── migrations/
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── features.py
│   │   │   ├── security.py
│   │   │   ├── csrf.py
│   │   │   ├── logging.py
│   │   │   └── dependencies.py
│   │   ├── database/
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── api/v1/
│   │   │   ├── router.py
│   │   │   └── routes/
│   │   ├── services/
│   │   └── utils/
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── conftest.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   ├── layout/
│   │   │   └── shared/
│   │   ├── features/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── styles/
│   │   └── types/
│   └── tests/
└── deployment/
```

---

## 3. Database Design & Data Integrity

All timestamps use UTC `TIMESTAMPTZ` (`created_at`, `updated_at`), while user calendar days use explicit `DATE` columns. The initial Alembic migration executes `CREATE EXTENSION IF NOT EXISTS btree_gist;`.

### 3.1 Tables & Constraints

1. **`users`**
   - `id` (UUID PK), `email` (VARCHAR UNIQUE NOT NULL), `password_hash` (TEXT NOT NULL), `display_name` (VARCHAR NOT NULL), `timezone` (VARCHAR(64) NOT NULL DEFAULT `'UTC'`), `theme_preference` (VARCHAR(16) NOT NULL DEFAULT `'system'`), `is_active` (BOOLEAN NOT NULL DEFAULT TRUE), `created_at`, `updated_at`.
2. **`user_sessions`** *(token family / session root)*
   - `id` (UUID PK), `user_id` (UUID NOT NULL FK -> `users.id` ON DELETE CASCADE), `expires_at` (TIMESTAMPTZ NOT NULL), `revoked_at` (TIMESTAMPTZ NULL), `revoked_reason` (VARCHAR(64) NULL), `created_at` (TIMESTAMPTZ NOT NULL).
   - *Constraints & Indexes:* `UNIQUE (id, user_id)` (supports composite ownership FKs from `refresh_tokens`), index `(user_id, revoked_at)`.
3. **`refresh_tokens`** *(refresh-token rotation history per session family)*
   - `id` (UUID PK), `session_id` (UUID NOT NULL), `user_id` (UUID NOT NULL), `token_hash` (VARCHAR(128) UNIQUE NOT NULL), `parent_token_id` (UUID NULL), `replaced_by_token_id` (UUID NULL), `used_at` (TIMESTAMPTZ NULL), `expires_at` (TIMESTAMPTZ NOT NULL), `created_at` (TIMESTAMPTZ NOT NULL).
   - *Constraints & Indexes:*
     - `UNIQUE (id, session_id, user_id)` (composite target ensuring intra-session lineage)
     - `FOREIGN KEY (session_id, user_id) REFERENCES user_sessions(id, user_id) ON DELETE CASCADE` (guarantees `refresh_tokens.user_id` always equals `user_sessions.user_id`)
     - `FOREIGN KEY (parent_token_id, session_id, user_id) REFERENCES refresh_tokens(id, session_id, user_id)` (`MATCH SIMPLE`: allows `NULL` on root token; enforces same `session_id` and `user_id` when non-null)
     - `FOREIGN KEY (replaced_by_token_id, session_id, user_id) REFERENCES refresh_tokens(id, session_id, user_id)` (`MATCH SIMPLE`: allows `NULL` on active head token; enforces same `session_id` and `user_id` when non-null)
     - `CHECK (parent_token_id IS NULL OR parent_token_id <> id)` and `CHECK (replaced_by_token_id IS NULL OR replaced_by_token_id <> id)`
     - Partial unique indexes preventing chain branching: `CREATE UNIQUE INDEX uq_rt_parent_not_null ON refresh_tokens (parent_token_id) WHERE parent_token_id IS NOT NULL;` and `CREATE UNIQUE INDEX uq_rt_replaced_by_not_null ON refresh_tokens (replaced_by_token_id) WHERE replaced_by_token_id IS NOT NULL;`
     - `UNIQUE (token_hash)`, index `(session_id, created_at DESC)`.
4. **`mood_entries`**
   - `id` (UUID PK), `user_id` (UUID FK -> `users.id` ON DELETE CASCADE), `mood_level` (SMALLINT NOT NULL CHECK `mood_level BETWEEN 1 AND 5`), `mood_label` (VARCHAR(32) NOT NULL), `tags` (JSONB NOT NULL DEFAULT `'[]'`), `note` (TEXT NULL), `recorded_at` (TIMESTAMPTZ NOT NULL), `local_date` (DATE NOT NULL), `timezone_at_entry` (VARCHAR(64) NOT NULL), `created_at`, `updated_at`.
   - *Indexes:* `(user_id, local_date DESC)`, `(user_id, recorded_at DESC)`.
5. **`journal_entries`**
   - `id` (UUID PK), `user_id` (UUID FK -> `users.id` ON DELETE CASCADE), `title` (VARCHAR(200) NULL), `content` (TEXT NOT NULL), `tags` (JSONB NOT NULL DEFAULT `'[]'`), `entry_date` (DATE NOT NULL), `timezone_at_entry` (VARCHAR(64) NOT NULL), `created_at`, `updated_at`.
   - *Indexes:* `(user_id, entry_date DESC)`, GIN index on `tags`.
6. **`habits`**
   - `id` (UUID PK), `user_id` (UUID NOT NULL REFERENCES `users(id)` ON DELETE CASCADE), `name` (VARCHAR(120) NOT NULL), `description` (TEXT NULL), `direction` (VARCHAR(16) NOT NULL CHECK IN `('build', 'reduce')`), `status` (VARCHAR(16) NOT NULL CHECK IN `('active', 'paused', 'archived')`), `start_date` (DATE NOT NULL), `end_date` (DATE NULL), `archived_from` (DATE NULL), `challenge_days` (INT NULL), `created_at`, `updated_at`.
   - *Constraints:* `UNIQUE (id, user_id)`, `CHECK (end_date IS NULL OR end_date >= start_date)`, `CHECK (archived_from IS NULL OR archived_from >= start_date)`.
   - *Indexes:* `(user_id, status)`.
7. **`habit_schedule_versions`**
   - `id` (UUID PK), `habit_id` (UUID NOT NULL), `user_id` (UUID NOT NULL), `effective_from` (DATE NOT NULL), `effective_to` (DATE NULL), `tracking_type` (VARCHAR(24) NOT NULL CHECK IN `('binary', 'quantity', 'duration', 'frequency', 'avoidance', 'routine')`), `target_value` (NUMERIC(10, 2) NULL), `unit` (VARCHAR(40) NULL), `routine_steps` (JSONB NULL), `schedule_type` (VARCHAR(24) NOT NULL CHECK IN `('daily', 'weekdays', 'custom_weekly', 'weekly_target')`), `schedule_days` (JSONB NOT NULL DEFAULT `'[]'`), `weekly_target_count` (SMALLINT NULL), `created_at`.
   - *Constraints:*
     - `FOREIGN KEY (habit_id, user_id) REFERENCES habits(id, user_id) ON DELETE CASCADE`
     - `UNIQUE (id, habit_id, user_id)`
     - `UNIQUE (habit_id, effective_from)`
     - `CHECK (effective_to IS NULL OR effective_to >= effective_from)`
     - Partial unique index: `CREATE UNIQUE INDEX uq_habit_open_schedule ON habit_schedule_versions (habit_id) WHERE effective_to IS NULL;`
     - Overlap prevention: `EXCLUDE USING gist (habit_id WITH =, daterange(effective_from, COALESCE(effective_to, 'infinity'::date), '[]') WITH &&)`
8. **`habit_pause_periods`**
   - `id` (UUID PK), `habit_id` (UUID NOT NULL), `user_id` (UUID NOT NULL), `paused_from` (DATE NOT NULL), `paused_to` (DATE NULL), `created_at`.
   - *Constraints:*
     - `FOREIGN KEY (habit_id, user_id) REFERENCES habits(id, user_id) ON DELETE CASCADE`
     - `CHECK (paused_to IS NULL OR paused_to >= paused_from)`
     - Partial unique index: `CREATE UNIQUE INDEX uq_habit_open_pause ON habit_pause_periods (habit_id) WHERE paused_to IS NULL;`
     - Overlap prevention: `EXCLUDE USING gist (habit_id WITH =, daterange(paused_from, COALESCE(paused_to, 'infinity'::date), '[]') WITH &&)`
9. **`habit_logs`**
   - `id` (UUID PK), `habit_id` (UUID NOT NULL), `user_id` (UUID NOT NULL), `schedule_version_id` (UUID NOT NULL), `log_date` (DATE NOT NULL), `completed` (BOOLEAN NOT NULL), `value` (NUMERIC(10, 2) NULL), `routine_progress` (JSONB NULL), `note` (VARCHAR(500) NULL), `timezone_at_log` (VARCHAR(64) NOT NULL), `logged_at` (TIMESTAMPTZ NOT NULL), `created_at`, `updated_at`.
   - *Constraints:*
     - `FOREIGN KEY (habit_id, user_id) REFERENCES habits(id, user_id) ON DELETE CASCADE`
     - `FOREIGN KEY (schedule_version_id, habit_id, user_id) REFERENCES habit_schedule_versions(id, habit_id, user_id)`
     - `UNIQUE (habit_id, log_date)` (prevents duplicate daily logs per habit)
   - *Indexes:* `(user_id, log_date DESC)`.
10. **`exercises`** & **`exercise_logs`**
    - `exercises`: `id`, `slug` (UNIQUE), `title`, `category` (`'breathing' | 'mindfulness' | 'relaxation'`), `description`, `duration_seconds`, `instructions` (JSONB), `is_active`.
    - `exercise_logs`: `id`, `user_id` (FK -> `users.id` ON DELETE CASCADE), `exercise_id` (FK -> `exercises.id`), `completed_at` (TIMESTAMPTZ), `local_date` (DATE), `timezone_at_entry` (VARCHAR(64)), `duration_seconds` (INT), `created_at`.
11. **`achievements`** & **`user_achievements`**
    - `achievements`: `id`, `code` (UNIQUE), `title`, `description`, `criteria_type`, `threshold`.
    - `user_achievements`: `id`, `user_id` (FK -> `users.id` ON DELETE CASCADE), `achievement_id` (FK -> `achievements.id`), `unlocked_at` (TIMESTAMPTZ), `UNIQUE (user_id, achievement_id)`.

---

## 4. Strict Habit Ownership Enforcement (DB + API)

1. **Database Level:**
   - `habits` defines `UNIQUE (id, user_id)`.
   - `habit_schedule_versions`, `habit_pause_periods`, and `habit_logs` carry `user_id` and enforce `FOREIGN KEY (habit_id, user_id) REFERENCES habits(id, user_id) ON DELETE CASCADE`.
   - `habit_logs` enforces `FOREIGN KEY (schedule_version_id, habit_id, user_id) REFERENCES habit_schedule_versions(id, habit_id, user_id)`.
   - PostgreSQL rejects any cross-user reference at the constraint layer regardless of application logic.
2. **API & Service Level:**
   - Pydantic schemas reject/omit `user_id`; ownership always comes from `current_user.id`.
   - Every habit query filters explicitly by `Habit.user_id == current_user.id`.
   - Missing or non-owned resources return `404 Not Found` to prevent ID enumeration.
   - Mutations lock the parent `habits` row (`SELECT ... FOR UPDATE` scoped to `user_id`) before inserting or closing child schedule versions, pause periods, or logs.

---

## 5. Habit Engine Rules, Date Boundaries & Progress Calculations

### 5.1 Clarifying `frequency` vs `weekly_target`
- **`frequency` (Tracking Type):** Records *how many times* an activity happened **on a single logged day** (e.g., "Drink herbal tea 2 times/day", or for `reduce`: "Limit social media checks to <= 3 times/day"). Daily completion evaluates `value >= target_value` (`build`) or `value <= target_value` (`reduce`).
- **`weekly_target` (Schedule Type):** Defines *cadence* across an ISO week (`Monday..Sunday`) instead of fixed weekdays (e.g., "Exercise 3 days per week" using `binary`, `duration`, or `quantity` tracking). The week succeeds when `count(completed=True logs in ISO week) >= weekly_target_count`.

### 5.2 Schedule-Version Overlap & Gap Prevention
Each `habit_schedule_versions` row defines an inclusive closed interval `[effective_from, effective_to]` (`effective_to IS NULL` for the current open-ended version):
- **Overlap Prevention (Immediate Statement-Level):** Enforced at the database level via `EXCLUDE USING gist (habit_id WITH =, daterange(effective_from, COALESCE(effective_to, 'infinity'::date), '[]') WITH &&)` and partial unique index `uq_habit_open_schedule` (`WHERE effective_to IS NULL`).
- **Transaction Statement Ordering:** Because unique and exclusion indexes are checked per statement, every schedule transition runs under `SELECT ... FOR UPDATE` on the parent `habits` row and executes in strict order: (1) `UPDATE` the existing open version to set `effective_to = next_effective_from - 1`, then (2) `INSERT` the new open version (`effective_from = next_effective_from, effective_to = NULL`).
- **Gap & Boundary Continuity (PostgreSQL Deferred Constraint Trigger):** Normal `CHECK` constraints cannot be deferred or inspect adjacent rows. Continuity is enforced at `COMMIT` via a `DEFERRABLE INITIALLY DEFERRED` PostgreSQL constraint trigger:
  - `CREATE CONSTRAINT TRIGGER trg_habit_schedule_continuity AFTER INSERT OR UPDATE OR DELETE ON habit_schedule_versions DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION verify_habit_schedule_continuity();` (paired with a companion `AFTER INSERT OR UPDATE OF start_date` deferred constraint trigger on `habits`).
  - Inside `verify_habit_schedule_continuity()`:
    1. Resolves `target_habit_id := COALESCE(NEW.habit_id, OLD.habit_id)` and queries `habits.start_date`. If the parent `habits` row no longer exists (cascade delete), exits cleanly.
    2. Queries all `habit_schedule_versions` for `target_habit_id` ordered by `effective_from ASC`.
    3. Verifies at least one version exists and the initial version satisfies `v[1].effective_from = habits.start_date`.
    4. Verifies every consecutive pair `(v[i], v[i+1])` is gap-free and contiguous: `v[i].effective_to IS NOT NULL AND v[i+1].effective_from = v[i].effective_to + 1`.
    5. Verifies the final version is open-ended: `v[n].effective_to IS NULL` (raising an exception to roll back the transaction if any invariant fails).

### 5.3 Schedule Edit Transition Boundaries
Let `today_local` be the current date in `users.timezone`:
1. **Creation (`POST /habits`):** Creates `habits` and initial `habit_schedule_versions` with `effective_from = habits.start_date`, `effective_to = NULL`.
2. **Metadata-only edit (`name`, `description`, `end_date`, `challenge_days`):** Updates `habits` without adding a schedule version.
3. **Day-based schedule / tracking / target edit (`daily`, `weekdays`, `custom_weekly`):**
   - Future-starting habit (`start_date > today_local`) or unlogged same-day version (`current.effective_from == today_local` with no log on `today_local`): updates `current` in place.
   - `today_local` has **no log yet** (and current version is not `weekly_target`): closes `current` at `effective_to = today_local - 1 day`; inserts new version starting `effective_from = today_local`.
   - `today_local` **already has a log**: closes `current` at `effective_to = today_local`; inserts new version starting `effective_from = today_local + 1 day` (preserves today's logged schedule context and informs UI that change begins tomorrow).
4. **Midweek changes involving `weekly_target` (entering, leaving, or changing `weekly_target_count`):**
   - To guarantee every ISO week (`Monday..Sunday`) has a single unambiguous evaluation rule without rewriting past days in the current week:
   - If `today_local` is **Monday** with no logs yet today (and `current.effective_from <= today_local`, or future-starting habit): applies `effective_from = today_local` (if `current.effective_from == today_local`, updates in place).
   - Otherwise (any edit Tue–Sun, or Monday after a log exists): closes `current` at `effective_to = next_monday - 1 day` (Sunday) and inserts the new version with `effective_from = next_monday`. The API returns `effective_from` so the UI clearly communicates *"Takes effect Monday, YYYY-MM-DD"*.

### 5.4 Pause Period Overlap Prevention & Post-Log Pause Behavior
- **Overlap Prevention:** Enforced by `EXCLUDE USING gist (habit_id WITH =, daterange(paused_from, COALESCE(paused_to, 'infinity'::date), '[]') WITH &&)` + `uq_habit_open_pause` + `FOR UPDATE` locking on `habits`.
- **Pause (`POST /habits/{habit_id}/pause`):** Only valid when `status == 'active'`. Sets `status = 'paused'`.
  - If `today_local` has **no** `habit_logs` row: inserts `paused_from = today_local, paused_to = NULL`.
  - If `today_local` **already has** a `habit_logs` row (completed or partial): inserts `paused_from = today_local + 1 day, paused_to = NULL` so today's log and daily progress remain valid and unaffected, with the pause taking effect tomorrow.
- **Resume (`POST /habits/{habit_id}/resume`):** Sets `status = 'active'`. If `open_pause.paused_from >= today_local` (zero paused days elapsed yet, including a pending tomorrow pause cancelled today), deletes the pending pause row; otherwise closes `open_pause.paused_to = today_local - 1 day`, making `today_local` active again.
- **Date Evaluation (`is_paused_on(d)`):** A habit is paused on calendar date `d` iff there exists a `habit_pause_periods` row where `paused_from <= d AND (paused_to IS NULL OR d <= paused_to)`. Thus, when paused after completing today's log (`paused_from = today_local + 1 day`), `is_paused_on(today_local)` is `False`.

### 5.5 Partial ISO-Week Pause & Streak Behavior
For `weekly_target` habits over any ISO week `W` (`Monday..Sunday`) clipped to the habit's active span `[start_date, eval_end]`:
- Let `active_days` = days in `W` within `[start_date, eval_end]` not covered by any `habit_pause_periods`.
- **Fully paused week (`active_days == 0`):** Excluded from weekly completion denominator; **freezes** weekly streak.
- **Partially paused week (`1 <= active_days < 7`, or partial start/end week):**
  - If `completed_logs_on_active_days >= weekly_target_count`: week counts as **completed** (advances weekly streak and counts in completed weeks).
  - If `completed_logs_on_active_days < weekly_target_count`: treated as **paused/frozen** (does **not** break the weekly streak and is excluded from the missed-week denominator; all recorded logs remain preserved in history).
- **Current in-progress week:** Never breaks a prior weekly streak before Sunday ends.

### 5.6 Progress Calculations for Archived and Ended Habits
- **Archiving (`POST /habits/{habit_id}/archive`):** Sets `status = 'archived'` and `archived_from = today_local + 1 day` if `today_local` already has a log, else `archived_from = today_local` (closing any open `habit_pause_periods` at `today_local - 1` or deleting pending future/same-day pause).
- **Active Evaluation Span:** `[habit.start_date, eval_end]` where `eval_end = min(today_local, habit.end_date or +inf, (habit.archived_from - 1 day) or +inf)`.
- **Dashboard ("Today's Habits") & Daily Progress:** Evaluates eligibility by **date boundaries rather than raw `status == 'active'` alone**, including any habit where `start_date <= today_local <= (end_date or +inf)`, `(archived_from IS NULL OR today_local < archived_from)`, `NOT is_paused_on(today_local)`, and either scheduled on `today_local` or already logged on `today_local`. Consequently, a habit paused or archived *after* completing today's log remains valid in Today's checklist and Today's completion count/progress bar with a `"Pause starts tomorrow"` / `"Archived starting tomorrow"` indicator, and becomes paused/archived starting `today_local + 1 day`. Ended challenges show a completion summary card with "Continue Habit" / "New Challenge" actions.
- **Habit Detail (`GET /habits/{id}`):** Shows preserved logs, completion rate calculated strictly over `[start_date, eval_end]`, streak as of `eval_end`, longest streak, and challenge summary if `end_date` passed.
- **Global Progress Center (`GET /progress/*`):**
  - **Activity Heatmap & Log Counts:** Always include all historical completed logs (including archived and ended habits).
  - **Aggregate Completion Rate:** Computed over scheduled non-paused days inside `[habit.start_date, eval_end]` falling within the selected reporting window (`week`/`month`). Archived/ended habits outside the window have zero scheduled days in that window and do not distort current rates, while historical windows remain accurate.
  - **Streaks:** Active streaks section tracks active habits; all-time longest streak considers active, ended, and archived habits.

---

## 6. Timezone & Historical Local Date Preservation

1. Calendar-anchored tables store immutable `DATE` columns (`mood_entries.local_date`, `journal_entries.entry_date`, `habit_logs.log_date`, `exercise_logs.local_date`) plus `timezone_at_entry` / `timezone_at_log` captured from `users.timezone` at write time.
2. Habit lifecycle dates (`start_date`, `end_date`, `archived_from`, `effective_from`, `effective_to`, `paused_from`, `paused_to`) are pure `DATE` values.
3. Updating `users.timezone` (`PATCH /api/v1/users/me`, validated via `zoneinfo.available_timezones()`) **never** alters existing historical `DATE` columns—it only updates `today_local` for future writes, future-date validation (`log_date <= today_local`), dashboard views, and streak boundary checks.

---

## 7. Complete Cookie, CSRF, CORS, and Session Strategy

### 7.1 Cookie Specification
| Cookie Name | Purpose | Flags | Path | Lifetime |
|---|---|---|---|---|
| `wellnest_access` | Signed JWT (`sub`, `sid`, `jti`, `type="access"`, `exp`) | `HttpOnly=True`, `Secure` (prod), `SameSite=Lax` | `/` | 15 minutes |
| `wellnest_refresh` | Opaque random secret (SHA-256 stored in `refresh_tokens`) | `HttpOnly=True`, `Secure` (prod), `SameSite=Lax` | `/api/v1/auth` | 14 days (rotated on use) |
| `wellnest_csrf` | HMAC-signed CSRF token readable by frontend JS | `HttpOnly=False`, `Secure` (prod), `SameSite=Lax`, optional `Domain` for sibling subdomains | `/` | Session lifetime |

*(Local HTTP dev sets `COOKIE_SECURE=false` in `.env`; production enforces `COOKIE_SECURE=true` over HTTPS.)*

### 7.2 Pre-Login CSRF Initialization & Subdomain Access
1. **Before Login / Registration:** `GET /api/v1/auth/csrf` is a safe endpoint that sets the `wellnest_csrf` cookie (if absent or expired) and returns `{"csrf_token": "<token>"}`. Frontend initializes CSRF on app boot (and ensures it before `POST /auth/login` or `POST /auth/register`), so **all** unsafe endpoints—including login and registration—enforce both `Origin`/`Referer` verification and `X-CSRF-Token` double-submit validation (preventing login-CSRF).
2. **Same-Origin vs Same-Site Subdomains:**
   - *Recommended Production Topology:* Serve the SPA and `/api/*` under a single origin (reverse proxy / unified domain) so `wellnest_csrf` is host-only and `document.cookie` reads it directly with `SameSite=Lax` across all browsers (including Safari/ITP).
   - *Sibling Subdomains (`app.<domain>` + `api.<domain>`):* Host-only cookies set by `api.<domain>` are unreadable via `document.cookie` on `app.<domain>`. When sibling subdomains are used, configure `COOKIE_DOMAIN=.<domain>` so `wellnest_csrf` is readable by `app.<domain>` JS (and `wellnest_access`/`wellnest_refresh` remain `SameSite=Lax` + `HttpOnly=True`). Never deploy frontend and backend across unrelated public-suffix sites (e.g., two `*.onrender.com` hostnames), which triggers cross-site cookie blocking.

### 7.3 Active-Session Validation & Refresh-Token Family Reuse Detection
1. **Active-Session Validation on Every Request:**
   - Every access JWT carries `sid` (`user_sessions.id`).
   - `get_current_user` verifies JWT signature and expiry **and** queries `user_sessions` + `users` to confirm `session.revoked_at IS NULL`, `session.expires_at > NOW()`, and `user.is_active == True`. Revoked sessions fail immediately with `401` even within the 15-minute access TTL.
2. **Refresh-Token Family Rotation & Reuse Detection (`POST /api/v1/auth/refresh`):**
   - Locks the matching `refresh_tokens` row and its parent `user_sessions` row (`FOR UPDATE`).
   - **If `token.used_at IS NOT NULL` or `token.replaced_by_token_id IS NOT NULL`:** Token reuse detected. Immediately revokes the entire session family (`UPDATE user_sessions SET revoked_at = NOW(), revoked_reason = 'token_reuse'`), commits the revocation, clears auth cookies, and returns `401 Unauthorized`.
   - **If valid & unused:** Inserts a new `refresh_tokens` row (`parent_token_id = current.id`), sets `current.used_at = NOW()` and `current.replaced_by_token_id = new.id`, and sets fresh `wellnest_access`, `wellnest_refresh`, and `wellnest_csrf` cookies.
3. **Logout & Password Change Invalidation:**
   - `POST /api/v1/auth/logout`: revokes current `user_sessions` (`revoked_reason = 'logout'`) and clears all cookies.
   - `POST /api/v1/auth/change-password`: verifies current password, updates `password_hash`, revokes **all** active `user_sessions` for the user (`revoked_reason = 'password_change'`), and clears cookies so every active device/session is invalidated immediately and must re-authenticate.

### 7.4 CORS Configuration
- `allow_origins = [settings.FRONTEND_ORIGIN]` (explicit origin, never `*`).
- `allow_credentials = True`.
- `allow_methods = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]`.
- `allow_headers = ["Content-Type", "X-CSRF-Token"]`.

---

## 8. Test Database Safeguards

Before the test suite can connect to PostgreSQL or execute Alembic migrations, `backend/tests/conftest.py` enforces all of the following startup invariants (failing immediately with `RuntimeError` before creating any SQLAlchemy engine):
1. `APP_ENV == "test"` is **strictly required** (rejects `"development"`, `"staging"`, `"production"`, or unset).
2. Reads **`TEST_DATABASE_URL` exclusively** and **never** falls back to `DATABASE_URL` (raises `RuntimeError` if `TEST_DATABASE_URL` is missing or empty, or if `TEST_DATABASE_URL == DATABASE_URL`).
3. Parsed hostname in `TEST_DATABASE_URL` must be local (`localhost`, `127.0.0.1`, `::1`, or explicit local test container host).
4. Parsed database name must end with `_test` (e.g., `wellnest_test`).

---

## 9. API Design, Security & Feature Isolation

- **Base path:** `/api/v1` + `GET /health`.
- **Auth:** `GET /auth/csrf`, `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `POST /auth/change-password`, `GET /auth/me`.
- **Config, Account, Core Wellness:** `GET /features`, `PATCH /users/me`, `GET /users/me/export`, `DELETE /users/me`, `GET /dashboard/today`, CRUD on `/moods`, `/journals`, `/habits` (+ `/pause`, `/resume`, `/archive`, `PUT/DELETE /logs/{log_date}`), `/progress/*`, `/exercises/*`, `GET /insights/summary`.
- **Privacy Logging:** Custom logging filter strips `Authorization`, `Cookie`, `Set-Cookie`, `X-CSRF-Token`, `password`, `content` (journal text), and `note` (mood/habit notes) from logs and error payloads.
- **Future Features:** Central `FEATURES` registry in `backend/app/core/features.py`. Unimplemented features have no active endpoints (`require_feature(...)` returns `501`/`403`), and `Coming Soon` / `Planned` UI previews make zero HTTP requests and display zero fake data.

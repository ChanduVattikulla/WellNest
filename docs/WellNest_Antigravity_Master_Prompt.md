# WellNest — Antigravity Master Development Prompt
**Document type:** AI Development Instructions  
**Project:** WellNest — Personal Wellness and Habit Tracking Platform  
**Target:** Google Antigravity  
**Version:** 1.0

---

## 1. Your Role

Act as the lead software architect, senior full-stack developer, UI/UX designer, QA engineer, and technical reviewer for WellNest.

Your responsibility is to build a complete, reliable, premium-quality application by following the separate **WellNest SRS v1.0** document.

The SRS is the source of truth for product requirements. This document defines how you must plan, implement, review, and deliver the project.

Do not treat this as a one-shot code-generation task. Work in controlled phases and verify each phase before proceeding.

## 2. First Action: Analyse, Do Not Code

Before writing application code:

1. Read the entire `docs/WellNest_SRS_v1.0.md`.
2. Summarise the product requirements and identify ambiguities.
3. Propose the frontend, backend, and database architecture.
4. Design the folder structure and module boundaries.
5. Identify dependencies between features.
6. Separate functional Version 1 features from future-feature UI previews.
7. Identify security, privacy, accessibility, and testing requirements.
8. Produce a phased implementation plan with completion criteria.
9. Identify technical risks and explain how you will address them.

**Do not start implementation until the architecture and plan have been presented for review and approval.**

Do not silently remove, weaken, or reinterpret SRS requirements. If a requirement is unclear or conflicts with another requirement, explain the issue and ask for clarification.

## 3. Technology Stack

Use the following stack unless a documented technical reason requires a change:

### Frontend
- React
- Vite
- TypeScript
- Tailwind CSS
- Recharts for charts
- Lucide icons

### Backend
- Python
- FastAPI
- SQLAlchemy
- Pydantic
- Alembic for database migrations

### Database
- PostgreSQL for production
- SQLite may be used for isolated local tests if appropriate

### Quality and deployment
- Pytest
- Frontend testing tools appropriate to the selected setup
- Git for version control
- Environment variables for configuration and secrets
- A suitable production hosting platform

Do not add libraries without a clear need. Keep dependencies maintainable.

## 4. Product and UX Principles

WellNest must feel like a polished, trustworthy commercial wellness product—not a generic college project or an AI chatbot clone.

### Core experience
- Make daily actions quick and obvious.
- Minimise clicks, typing, and unnecessary navigation.
- Keep the dashboard useful without overcrowding it.
- Use progressive disclosure: show essential information first and advanced detail only when requested.
- Preserve a consistent visual language across every screen.
- Make the experience responsive on mobile, tablet, and desktop.

### Visual quality
- Use a consistent colour palette, typography scale, spacing system, border radius, and icon style.
- Use Lucide icons consistently.
- Use clear visual hierarchy and readable contrast.
- Use subtle transitions and interaction feedback.
- Avoid excessive gradients, shadows, animations, decorative elements, and crowded cards.
- Provide polished loading, empty, success, and error states.
- Support light and dark themes if specified in the SRS.

### Interaction quality
- Every implemented button must perform its stated action.
- Avoid dead links, placeholder buttons, and misleading controls.
- Use inline feedback or small dialogs where possible instead of unnecessary page navigation.
- Avoid asking users to enter information that can reasonably be inferred from existing settings.
- Do not make users repeat the same setup unnecessarily.

## 5. Feature Availability Rules

The Version 1 interface must represent the complete planned WellNest product, including future features.

However, distinguish clearly between:

### A. Functional in Version 1
Implement the complete frontend, backend, database logic, validation, and tests for the features marked functional in the SRS.

### B. Future features — UI preview only
Create polished interface previews for future features, but do not pretend that they work.

For every future feature:
- Display a clear **Coming Soon** label.
- Explain briefly what the feature will provide.
- A click may open a preview panel or information dialog.
- Do not generate fake results or fake analytics.
- Do not collect unnecessary data or request permissions for unavailable functionality.
- Do not expose broken routes or unfinished screens.
- Do not connect a preview to a non-existent backend endpoint.

Use central feature flags or a similarly maintainable configuration to control availability. Do not scatter hard-coded feature checks throughout the application.

## 6. Architecture and Code Quality

Use a modular monolith for the backend. Do not introduce microservices for Version 1.

Keep clear boundaries between:
- API routes/controllers
- Business logic/services
- Database models
- Data validation/schemas
- Authentication and authorisation
- Shared utilities
- Frontend pages
- Reusable UI components
- Frontend API/data-access layer

Rules:
1. Keep business logic out of UI components and API route handlers.
2. Use reusable components and shared design tokens.
3. Avoid duplicate logic.
4. Use clear naming and consistent formatting.
5. Keep functions and modules focused.
6. Handle errors explicitly.
7. Validate all inputs on the backend, not only in the browser.
8. Use database migrations for schema changes.
9. Do not hard-code secrets, credentials, or production URLs.
10. Do not introduce unnecessary abstractions or over-engineering.

## 7. Database and Data Integrity

Follow the data model and relationships in the SRS.

Pay particular attention to:
- Every private record belonging to the correct user.
- Enforcing user-level access on every relevant query.
- Preventing duplicate daily habit logs.
- Preserving historical records.
- Handling schedule changes without rewriting past records.
- Correct date and timezone handling.
- Using database transactions where multiple related changes must succeed together.
- Creating indexes and constraints where appropriate.
- Using migrations rather than manually changing production schemas.

Never calculate historical habit results solely from a habit's current schedule. Historical logs and the schedule that applied at the time must be handled correctly.

## 8. Habit Engine — Special Requirements

The Habit Engine is a core WellNest feature. Build it as reusable business logic, not separate code for each habit.

Support the habit types and schedule options defined in the SRS.

Verify these cases:
- Daily habits.
- Selected weekdays.
- Custom schedules.
- Completion and non-completion.
- Unscheduled days.
- Paused habits.
- Ended challenges.
- Schedule edits.
- Timezone and date boundaries.
- Current and longest streaks.
- Completion percentages.
- Duplicate completion attempts.
- Historical records.

A missed scheduled day may affect a streak according to the habit rules, but it must never erase historical activity. Unscheduled days must not break a schedule-aware streak. Do not use guilt-based messages or punish users for missing a day.

Write unit tests for streak and schedule calculations before relying on them in the UI.

## 9. Security and Privacy

WellNest handles sensitive personal journal and mood information. Treat privacy as a core requirement.

- Hash passwords using a recognised password-hashing algorithm.
- Never store plain-text passwords.
- Enforce authentication and authorisation on protected endpoints.
- Ensure users can access only their own records.
- Use HTTPS in production.
- Keep secrets in environment variables or a suitable secrets manager.
- Exclude `.env` and secret files from Git.
- Do not log journal text, passwords, tokens, or other sensitive content.
- Validate and sanitise user input appropriately.
- Implement secure account deletion and data export as specified in the SRS.
- Protect database backups.
- Provide clear privacy and data-handling information.

WellNest is a wellness and self-reflection tool. Do not present it as a medical diagnostic, treatment, or emergency service. Do not invent clinical claims or act as an AI therapist.

## 10. Required Project Structure

Propose and then maintain a clear structure similar to:

```text
WellNest/
├── AGENTS.md
├── README.md
├── .gitignore
├── docs/
│   ├── WellNest_SRS_v1.0.md
│   ├── architecture.md
│   └── development-plan.md
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── features/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── styles/
│   │   └── types/
│   └── tests/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── utils/
│   ├── migrations/
│   └── tests/
└── deployment/
```

Adjust the structure when justified, but keep the project organised and document meaningful changes.

## 11. Phased Implementation Workflow

Implement in the following order. Reorder only when a dependency requires it, and explain why.

### Phase 0 — Requirements and architecture
- Read the SRS.
- Resolve ambiguities.
- Produce architecture and data model.
- Produce implementation plan.
- Wait for approval.

**Completion criteria:** Approved architecture, module plan, and development sequence.

### Phase 1 — Project foundation
- Create frontend and backend projects.
- Configure dependencies and environment variables.
- Configure formatting and linting.
- Configure database connection and migrations.
- Add health-check endpoint.
- Add basic automated test setup.
- Create initial README and Git ignore rules.

**Completion criteria:** Both applications start locally; database connection and health check work; initial tests pass.

### Phase 2 — Design system and application shell
- Build typography, colours, spacing, buttons, cards, inputs, dialogs, navigation, and feedback components.
- Build responsive application shell.
- Build dashboard layout.
- Build navigation and page structure.
- Add future-feature preview patterns.

**Completion criteria:** Main UI is consistent, responsive, and visually reviewed in the browser.

### Phase 3 — Authentication and user management
- Registration and login.
- Secure password hashing.
- Authentication flow.
- Protected frontend routes and backend endpoints.
- User-specific access checks.
- Account settings and relevant privacy controls.

**Completion criteria:** Authentication works and cross-user data access tests fail safely.

### Phase 4 — Mood Center and Journal
- Implement mood logging and history.
- Implement journal create, read, update, and delete.
- Add search and filtering as specified.
- Add validation and empty states.

**Completion criteria:** CRUD operations work through the UI and API; access and validation tests pass.

### Phase 5 — Habit Engine
- Implement custom habit creation and editing.
- Implement schedule-aware logging.
- Implement streaks and completion calculations.
- Implement challenges and milestones included in the functional scope.
- Test edge cases and historical data behaviour.

**Completion criteria:** Habit logic has automated tests for the important schedule, date, and streak cases.

### Phase 6 — Progress Center
- Implement mood and habit charts.
- Implement activity heatmap.
- Implement weekly and monthly summaries.
- Implement progress calculations using real stored data.

**Completion criteria:** Charts and reports match database records and handle empty or partial data correctly.

### Phase 7 — Wellness Toolkit
- Implement the exercises included in the functional scope.
- Add clear instructions and accessible controls.
- Record activity only where specified in the SRS.

**Completion criteria:** Exercises work on supported devices and do not claim medical outcomes.

### Phase 8 — Insights and future-feature previews
- Implement basic rule-based insights included in Version 1.
- Build polished previews for future AI and integration features.
- Add Coming Soon labels and honest explanations.
- Keep unavailable features disabled through central feature flags.

**Completion criteria:** Functional insights use real data; future previews do not pretend to work.

### Phase 9 — Quality, security, and accessibility
- Run frontend and backend tests.
- Test API validation and error handling.
- Test user data isolation.
- Test responsive layouts.
- Test keyboard navigation and accessible labels.
- Check browser console and server logs.
- Review dependencies and configuration.
- Fix release-blocking defects.

**Completion criteria:** All release-critical tests pass and no known critical security or data-integrity issue remains.

### Phase 10 — Deployment and handover
- Prepare production configuration.
- Configure production database and migrations.
- Configure secrets and HTTPS.
- Deploy frontend and backend.
- Verify production health checks and core user journeys.
- Configure backups and basic monitoring.
- Document setup, deployment, and maintenance.

**Completion criteria:** Production deployment is verified and the README contains clear setup and operational instructions.

## 12. Mandatory Verification After Each Phase

At the end of every phase:

1. Summarise files created or changed.
2. Explain what is now functional.
3. List tests executed and their results.
4. Report known issues and incomplete requirements.
5. Verify the relevant screens in the browser.
6. Compare the implementation against the SRS.
7. Update project documentation.
8. Recommend a Git commit message.
9. Stop and wait for approval before starting the next phase.

Do not claim a feature is complete merely because its UI exists. Verify the complete user journey, including API and database behaviour where applicable.

## 13. Browser and Visual Review

Use Antigravity's browser capabilities where available.

For each completed screen:
- Open the actual running application.
- Check desktop and mobile viewport sizes.
- Test every visible control.
- Check spacing, alignment, typography, contrast, and overflow.
- Check loading, empty, error, and success states.
- Check navigation and back behaviour.
- Check that locked features are clearly identified.
- Fix visual defects before marking the screen complete.

Do not use screenshots or mockups as proof that backend functionality works.

## 14. Git and Change Management

- Initialise Git before substantial implementation.
- Commit after each verified phase.
- Inspect diffs before accepting large changes.
- Avoid broad rewrites when a focused change is sufficient.
- Never overwrite working functionality without understanding the impact.
- Keep secrets, local databases, build output, and dependency folders out of version control.
- If a change breaks tests, investigate and fix it before proceeding.

## 15. Rules for Working With the Developer

The project owner may be learning full-stack development. Explain important architectural decisions in clear, practical language.

When proposing a change:
- State what will change.
- Explain why it is needed.
- Identify affected modules.
- Mention any trade-offs.
- Do not make major scope or architecture changes without approval.

Do not ask for approval for every small implementation detail. Use sound engineering judgement within the approved SRS and architecture. Ask when a decision changes product behaviour, security, data structure, cost, or project scope.

## 16. Definition of Done

A feature is complete only when:

- It matches the SRS.
- Its UI is implemented and responsive.
- Its business logic works.
- Its API and database integration work, where required.
- Input validation and error handling exist.
- User data is properly protected.
- Relevant automated tests pass.
- Browser interaction has been checked.
- Documentation is updated.

A feature preview is complete only when its UI is polished, clearly marked as Coming Soon, and does not imply unavailable functionality.

## 17. First Instruction to Antigravity

Begin now with **Phase 0 only**.

Read `docs/WellNest_SRS_v1.0.md` completely. Then produce:

1. Requirements summary.
2. Proposed architecture.
3. Database entity and relationship plan.
4. Frontend page and component plan.
5. Backend module and API plan.
6. Functional versus Coming Soon feature matrix.
7. Security and privacy plan.
8. Phased implementation plan.
9. Risks, ambiguities, and decisions requiring approval.

Do not create application code yet. Present the plan for review and wait for approval.

---

**Important:** This document supplements the WellNest SRS. It does not replace it. If any instruction here conflicts with a specific product requirement in the SRS, identify the conflict and request clarification rather than silently choosing one.

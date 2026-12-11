# WellNest — Software Requirements Specification (SRS)
## Complete Product Vision, UI Scope, Functional Requirements, Architecture and Release Plan

**Product:** WellNest — Mental Wellness Journal  
**Document type:** Software Requirements Specification (SRS)  
**Version:** 1.0  
**Status:** Product scope baseline  
**Document purpose:** Define the complete WellNest product experience, including features that will be functional in the first release and future features that must appear in the UI as clearly marked previews.

---

# 1. Product Overview

## 1.1 Product description

WellNest is a personal wellness and habit-tracking platform that helps users understand their moods, express their thoughts, build personal routines, practice mindfulness and review their progress.

The product combines:

- Mood tracking
- Private journaling
- Custom habit tracking
- Challenges and goals
- Progress visualizations
- Guided wellness exercises
- Personal insights and reports
- Future AI-powered capabilities

WellNest must feel like a polished, cohesive product—not a collection of unrelated forms or a generic chatbot.

## 1.2 Product vision

Create a simple, premium and low-friction wellness experience where users can record meaningful information and understand their progress without spending unnecessary time navigating the application.

**Product promise:** Track less. Understand more. Build better routines.

## 1.3 Core product principles

1. Minimize clicks, typing and navigation.
2. Make common daily actions accessible from the dashboard.
3. Use a consistent visual design system.
4. Preserve users' historical records.
5. Make progress understandable and non-judgmental.
6. Clearly distinguish working features from future features.
7. Never show fabricated analytics or pretend that an unavailable feature works.
8. Prioritize privacy and user control.
9. Avoid guilt-based streaks, pressure and addictive engagement patterns.
10. Build a maintainable architecture that supports future releases.

---

# 2. Target Users and Use Cases

## 2.1 Target users

People who want a simple way to:

- Understand and record their moods.
- Write private journal entries.
- Build or reduce personal habits.
- Maintain routines and challenges.
- Review their activity over time.
- Practice short mindfulness activities.

## 2.2 Main use cases

- A user records their mood in a few seconds.
- A user writes a quick journal entry.
- A user creates a custom habit with an independent schedule.
- A user marks a habit complete with one action.
- A user reviews a weekly activity summary.
- A user starts a guided breathing exercise.
- A user previews an upcoming feature without being misled into thinking it is available.

---

# 3. Product Scope and Feature Availability

WellNest Version 1 must present the complete planned product experience in its UI. Not every feature needs to be fully implemented in Version 1.

Every feature must be assigned one of these states:

- **Available:** Fully implemented, tested and usable.
- **Coming Soon:** Visible in the product, but not yet implemented. Clicking it opens a clear preview or information panel.
- **Planned:** Listed in the roadmap or a future-feature area. It must not appear as a working feature.

Do not label a feature “Available” merely because its UI exists.

## 3.1 Version 1 — Functional features

These are the first-release implementation priorities:

1. User registration, login and logout.
2. Dashboard and quick actions.
3. Mood tracking.
4. Journal management.
5. Custom habit creation and tracking.
6. Independent habit streaks and history.
7. Basic progress charts and summaries.
8. Guided breathing and basic mindfulness exercises.
9. User profile and settings.
10. Privacy controls and data management.

## 3.2 Coming Soon — UI previews in Version 1

Show these features in the UI with a visible “Coming Soon” state:

- AI-powered personal insights.
- Advanced journal sentiment analysis.
- AI-generated journal summaries.
- Personalized recommendations.
- Voice journaling.
- Advanced habit pattern analysis and predictions.
- Smart reminders and notification customization.
- Advanced analytics and downloadable reports.
- Additional mindfulness programs.
- More guided wellness activities.

## 3.3 Future expansion

These can appear in a roadmap or future-feature section:

- Wearable integrations.
- Calendar integrations.
- Cross-device synchronization enhancements.
- Advanced personalization.
- Additional wellness programs and habit templates.

## 3.4 Rules for future features

When a user clicks a Coming Soon feature:

1. Do not navigate to a broken or empty page.
2. Open a polished preview panel, modal or detail page.
3. Show the feature name and a short explanation.
4. Display a clear “Coming Soon” label.
5. Explain that it will be available in a future WellNest update.
6. Do not collect unnecessary information or permissions.
7. Do not generate fake results, charts, insights or recommendations.
8. Do not display a button that implies the feature can be used now.
9. Keep the preview consistent with the rest of the application.

Suggested message:

> This feature is being developed for a future WellNest update. It is not available yet.

---

# 4. Information Architecture and Navigation

Use a simple navigation structure. Do not overload the primary navigation.

## 4.1 Primary navigation

The main application should have these sections:

1. **Home**
2. **Wellness**
3. **Habits**
4. **Progress**
5. **Insights**
6. **Profile**

On small screens, use a compact bottom navigation for the most important sections and place secondary destinations inside an appropriate section or menu. Avoid squeezing too many icons into the bottom bar.

## 4.2 Home dashboard

The dashboard is the main entry point.

It should contain:

- Welcome message and current date.
- Quick mood logging.
- Today's habit checklist.
- Quick journal action.
- Daily progress overview.
- Suggested wellness activity.
- Weekly insight preview.
- Relevant reminders, if enabled.

The dashboard should prioritize actions over decoration.

## 4.3 Wellness section

Contains:

- Mood tracker.
- Mood history.
- Journal.
- Journal history.
- Mindfulness and breathing toolkit.

## 4.4 Habits section

Contains:

- Today's habits.
- Custom habit creation.
- Habit details.
- Habit schedules.
- Challenges and goals.
- Habit history and individual statistics.

## 4.5 Progress section

Contains:

- Weekly and monthly summaries.
- Activity heatmap.
- Mood timeline.
- Habit completion rates.
- Current and longest streaks.
- Milestones and achievements.
- Available reports.

## 4.6 Insights section

Contains:

- Basic summaries based on actual recorded data.
- Available rule-based observations.
- Coming Soon previews for AI-powered analysis and recommendations.

## 4.7 Profile section

Contains:

- Account information.
- Preferences.
- Theme settings.
- Privacy settings.
- Data export.
- Account deletion.
- Notification settings when implemented.
- About WellNest.

---

# 5. Functional Requirements

## 5.1 Authentication and account management

The application must support:

- User registration.
- Login and logout.
- Secure password storage.
- Authentication-protected routes and APIs.
- User-specific data access.
- Appropriate validation and error messages.
- Account deletion.

Never expose one user's records to another user.

## 5.2 Mood tracker

Users should be able to:

- Select a mood quickly.
- Optionally add a short note.
- Save a mood entry.
- View previous mood entries.
- View mood history in a timeline or chart.
- Edit or delete their own entries.

Keep mood logging short. Do not require a long questionnaire for a basic mood entry.

Mood categories and labels should be clear, neutral and non-judgmental. Do not imply that a mood selection is a diagnosis.

## 5.3 Journal manager

Users should be able to:

- Create a journal entry.
- Edit an entry.
- Delete an entry.
- View journal history.
- Search or filter entries.
- Add an optional title or tags if useful.

The writing experience should be simple and distraction-free.

Journal content is private user data. Do not expose it in logs, analytics events or public endpoints.

## 5.4 Custom habit engine

The habit engine is a central WellNest feature.

Users must be able to create their own habits instead of being limited to predefined examples.

A habit should support:

- Name.
- Description (optional).
- Habit direction: build or reduce.
- Tracking type.
- Schedule.
- Start date.
- Optional end date or challenge duration.
- Target.
- Unit, where relevant.
- Active, paused or archived status.

### Tracking types

Design the habit engine to support these tracking types:

1. **Binary:** Done or not done.
2. **Quantity:** Record an amount, such as glasses of water.
3. **Duration:** Record time spent on an activity.
4. **Frequency:** Record how many times an activity occurred.
5. **Avoidance:** Record whether a chosen behavior was avoided.
6. **Routine/checklist:** Complete several steps within one routine.

Do not build separate hard-coded systems for every habit. Use one reusable habit engine with configurable tracking rules.

### Habit schedules

Support:

- Daily.
- Selected weekdays.
- Custom weekly schedules.
- Optional target frequency per week.

A day that is not scheduled must not count as a missed day.

### Habit tracking and history

Each habit must have its own:

- Completion history.
- Current streak.
- Longest streak.
- Completion rate.
- Calendar view or heatmap.
- Challenge progress, if applicable.

Important rules:

- A scheduled completion must be stored as a dated log.
- Prevent duplicate logs for the same habit and date.
- A missed scheduled day may end a streak, but must not delete historical data.
- Schedule changes must not rewrite historical records.
- Paused days must be handled separately from missed days.
- Do not allow completion dates in the future.
- Handle date boundaries using the user's configured time zone.
- Do not use streaks to shame or pressure users.

### Habit challenge

For a time-limited habit challenge, such as 30 days:

- Store the start date.
- Calculate the end date according to the selected duration.
- Show completed days and remaining scheduled days.
- Show the completion rate.
- Show current and longest streaks.
- Produce a final summary after the challenge ends.
- Allow the user to continue the habit or create another challenge.

## 5.5 Progress center

Show progress using understandable visualizations:

- Mood timeline.
- Mood distribution.
- Weekly activity heatmap.
- Habit completion percentage.
- Current and longest streaks.
- Weekly and monthly summaries.
- Milestones and achievements.

Only calculate visualizations from real stored data. Handle empty states clearly.

Do not reward users for having a particular mood. Reward meaningful participation and consistency without penalizing difficult days.

## 5.6 Wellness toolkit

Version 1 should include working, simple exercises such as:

- Guided breathing.
- Basic mindfulness.
- Short relaxation activities.

Each exercise should have:

- Clear instructions.
- A simple start and finish flow.
- Accessible controls.
- Optional completion logging.

Do not present exercises as medical treatment.

## 5.7 Insights engine

Version 1 can provide basic summaries using actual data.

Examples:

- Number of mood entries recorded this week.
- Habits completed this week.
- Most consistently completed habit.
- Weekly activity summary.

Advanced AI-generated insights, sentiment analysis and personalized recommendations must remain Coming Soon until implemented, tested and reviewed.

Do not make unsupported claims about a user's mental health or personality.

---

# 6. UI/UX and Visual Design Requirements

## 6.1 Design direction

WellNest should look like a premium, modern wellness application.

The visual experience should be:

- Minimal.
- Calm.
- Clean.
- Consistent.
- Professional.
- Responsive.
- Easy to understand.

Avoid a childish appearance, excessive decoration, cluttered cards and unnecessary gradients.

## 6.2 Color direction

Suggested starting palette:

| Purpose | Color |
|---|---|
| Deep navy | `#171827` |
| Primary violet | `#6C63FF` |
| Soft lavender | `#A99BFF` |
| Soft background | `#F5F4FA` |
| Success | A restrained green |
| Warning | A restrained amber |
| Error | A clear but non-aggressive red |

Use design tokens so colors can be changed consistently. Support light and dark themes.

## 6.3 Typography

- Use a highly readable modern sans-serif font.
- Establish consistent heading, body and caption sizes.
- Avoid too many font families or weights.
- Maintain good contrast and readable line lengths.

## 6.4 Icons

- Use one consistent icon family, such as Lucide.
- Use icons with consistent size and stroke weight.
- Use labels alongside icons where meaning may be unclear.
- Avoid decorative icons that do not communicate an action or category.

## 6.5 Components

Create reusable components for:

- Buttons.
- Inputs.
- Cards.
- Dialogs and modals.
- Navigation.
- Status badges.
- Empty states.
- Loading states.
- Error states.
- Charts and chart containers.
- Feature previews.
- Confirmation messages.

## 6.6 Interaction design

- Prefer one-tap completion for common actions.
- Use autosave only where its behavior is clear and reliable.
- Provide clear save feedback.
- Avoid unnecessary confirmation screens.
- Confirm destructive actions such as deletion.
- Provide keyboard accessibility and visible focus states.
- Respect reduced-motion preferences.
- Ensure controls work on touchscreens.

## 6.7 Responsive design

The application must work on:

- Mobile phones.
- Tablets.
- Desktop screens.

Use a mobile-first layout. Do not simply shrink the desktop layout.

---

# 7. Technical Architecture

## 7.1 Architecture style

Use a **modular monolith** for Version 1.

Keep the frontend, backend and database logically separated. Organize backend functionality into modules. Do not introduce microservices unless future scale and requirements justify them.

## 7.2 Suggested technology stack

| Layer | Technology |
|---|---|
| Frontend | React + Vite |
| Language | JavaScript or TypeScript |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Backend | Python + FastAPI |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Validation | Pydantic |
| Authentication | JWT and secure password hashing |
| Testing | Pytest |
| API documentation | FastAPI OpenAPI |
| Deployment | Render or equivalent hosting |

Choose stable, compatible versions during implementation and record them in the project.

## 7.3 Backend modules

Suggested organization:

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── dependencies.py
│   ├── database/
│   │   ├── session.py
│   │   └── base.py
│   ├── models/
│   ├── schemas/
│   ├── api/
│   │   └── routes/
│   ├── services/
│   │   ├── mood_service.py
│   │   ├── journal_service.py
│   │   ├── habit_service.py
│   │   ├── progress_service.py
│   │   └── exercise_service.py
│   └── tests/
├── migrations/
├── requirements.txt
└── README.md
```

## 7.4 Frontend modules

Suggested organization:

```text
frontend/
├── src/
│   ├── app/
│   ├── components/
│   │   ├── ui/
│   │   ├── layout/
│   │   └── shared/
│   ├── features/
│   │   ├── auth/
│   │   ├── dashboard/
│   │   ├── mood/
│   │   ├── journal/
│   │   ├── habits/
│   │   ├── progress/
│   │   ├── insights/
│   │   ├── toolkit/
│   │   └── profile/
│   ├── services/
│   ├── hooks/
│   ├── config/
│   └── styles/
├── public/
└── package.json
```

Adapt the structure when implementation needs justify it. Avoid unnecessary abstraction.

---

# 8. Database Requirements

Suggested core tables:

| Table | Purpose |
|---|---|
| users | Account information |
| mood_entries | Mood records |
| journal_entries | Private journal records |
| habits | Habit definitions and schedules |
| habit_logs | Dated habit activity |
| exercises | Exercise content |
| exercise_logs | Exercise history |
| achievements | Achievement definitions |
| user_achievements | User milestone records |

Database requirements:

- Use primary keys and foreign keys.
- Enforce user ownership.
- Add appropriate indexes.
- Prevent duplicate habit logs for the same habit and date.
- Use migrations for schema changes.
- Store timestamps consistently.
- Preserve historical records.
- Validate all incoming data.
- Use transactions where multiple related records must change together.

Do not store calculated values as the only source of truth when they can be derived reliably from dated records.

---

# 9. Security and Privacy

WellNest handles personal information and must be designed with privacy in mind.

Requirements:

1. Hash passwords with a modern password-hashing algorithm.
2. Use HTTPS in production.
3. Protect API endpoints with authentication and authorization.
4. Enforce user ownership checks on every private resource.
5. Keep secrets in environment variables or a secure secret manager.
6. Do not log journal content or sensitive personal notes.
7. Validate and sanitize input.
8. Configure database backups and protect them.
9. Provide account deletion and data export.
10. Publish a clear privacy policy and explain data handling.
11. Avoid collecting data that is not needed.
12. Never expose private data in error messages.

WellNest is a personal wellness and self-reflection tool. It is not a medical diagnosis, treatment or emergency service.

---

# 10. Feature Flags and Future Releases

Use centralized feature configuration so future functionality can be enabled without redesigning the UI.

Example:

```python
FEATURES = {
    "mood_tracking": True,
    "journal": True,
    "habit_engine": True,
    "basic_analytics": True,
    "guided_exercises": True,

    "ai_insights": False,
    "sentiment_analysis": False,
    "voice_journal": False,
    "smart_reminders": False,
    "advanced_analytics": False,
    "wearable_sync": False,
}
```

The frontend must receive or use an appropriate feature configuration and render the correct state.

Important:

- A feature flag is not a substitute for backend authorization.
- Disabled features must not expose unfinished APIs as usable functionality.
- Do not rely on hiding a frontend button to secure a backend endpoint.
- Keep the Coming Soon preview functional as a preview, not as a fake implementation.

---

# 11. Testing Requirements

## 11.1 Backend tests

Test:

- Registration and authentication.
- Authorization and user isolation.
- Mood creation, editing and deletion.
- Journal creation, editing and deletion.
- Habit creation and schedule validation.
- Duplicate habit-log prevention.
- Streak calculations.
- Paused and unscheduled days.
- Historical data preservation.
- Time-zone and date-boundary behavior.
- Progress calculations.
- API validation and error responses.

## 11.2 Frontend tests

Test:

- Navigation.
- Forms and validation.
- Quick actions.
- Responsive layouts.
- Empty, loading and error states.
- Coming Soon previews.
- Theme behavior.
- Keyboard accessibility.

## 11.3 End-to-end tests

Verify the main user journey:

1. Register.
2. Log in.
3. Record a mood.
4. Write a journal entry.
5. Create a custom habit.
6. Complete the habit.
7. Review progress.
8. Start a wellness exercise.
9. Log out.

---

# 12. Non-Functional Requirements

- **Performance:** Common screens and actions should feel responsive.
- **Reliability:** Failed requests must show understandable errors.
- **Maintainability:** Use clear module boundaries and reusable components.
- **Scalability:** Keep database and service design suitable for future growth.
- **Accessibility:** Provide readable contrast, keyboard support and clear labels.
- **Compatibility:** Support modern mobile and desktop browsers.
- **Privacy:** Keep personal records protected.
- **Usability:** Minimize the number of steps for frequent actions.

Do not optimize for arbitrary performance numbers before measuring the application. Establish performance targets during testing.

---

# 13. Development Roadmap

## Phase 1 — Product foundation

- Set up repository and project structure.
- Configure frontend and backend.
- Configure database and migrations.
- Establish design tokens and reusable UI components.
- Build authentication.

## Phase 2 — Functional wellness core

- Build dashboard.
- Implement mood tracker.
- Implement journal manager.
- Implement custom habit engine.
- Implement habit history and streak calculations.

## Phase 3 — Progress and toolkit

- Build charts and heatmaps.
- Build weekly summaries.
- Implement guided breathing.
- Implement basic mindfulness activities.
- Build profile and privacy controls.

## Phase 4 — Complete product UI

- Add all planned feature destinations.
- Build Coming Soon preview panels.
- Add feature availability labels.
- Ensure every visible control has a defined behavior.
- Complete responsive and visual polish.

## Phase 5 — Testing and release

- Run backend and frontend tests.
- Test user isolation and privacy.
- Test mobile and desktop layouts.
- Verify deployment and backups.
- Publish privacy policy and terms.
- Complete end-to-end testing.

## Future versions

Future versions can implement:

- AI-powered insights.
- Advanced journal analysis.
- Voice journaling.
- Smart reminders.
- Advanced analytics.
- Wearable and calendar integrations.
- Additional personalization.

---

# 14. Acceptance Criteria

WellNest Version 1 is ready for release only when:

- The functional features are implemented and tested.
- Users can register and securely access their own accounts.
- Mood and journal records can be managed reliably.
- Custom habits support independent schedules and histories.
- Streaks and completion rates are calculated correctly.
- Historical data is preserved.
- The dashboard makes common actions easy to reach.
- The interface works on mobile and desktop.
- All future features are clearly marked.
- Clicking a future feature opens a proper preview.
- No preview fabricates results or claims functionality that does not exist.
- Privacy, security and data-management requirements are verified.
- The main end-to-end user journey passes.

---

# 15. Final Product Definition

**Product name:** WellNest  
**Product type:** Personal Mental Wellness and Habit Tracking Platform  
**Release:** Version 1.0  
**Architecture:** React frontend + FastAPI backend + PostgreSQL  
**Design direction:** Premium, minimal, responsive and low-friction

### Final product principle

WellNest must feel like one complete product from the first release.

The complete product UI should be designed upfront. Core features should work in Version 1. Future capabilities should be visible as polished, clearly labelled previews. They should become functional only in later releases after implementation and testing.

**Do not sacrifice usability for feature count. Do not sacrifice privacy for personalization. Do not sacrifice product quality for speed.**

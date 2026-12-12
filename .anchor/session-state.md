# Session state (auto-saved — last known reality)

_Updated: 2026-12-12 21:22:43_  ·  branch: `main`

## Uncommitted changes
```
 M .anchor/session-state.md
 M chat/services.py
 M core/models.py
 M exams/views.py
 M panel/views.py
 M payments/tests.py
 M templates/base.html
 M templates/dashboard.html
 M templates/exams/exam_detail.html
 M templates/exams_list.html
 M templates/panel/base.html
 M templates/panel/settings.html
 M templates/partials/new_year.html
 M templates/premium.html
 M users/models.py
?? core/migrations/0013_sitesettings_premium_free_until.py
```

Diff stat:
```
 .anchor/session-state.md         | 40 ++++++++++++++------------------------
 chat/services.py                 |  2 +-
 core/models.py                   | 15 ++++++++++++++
 exams/views.py                   |  2 +-
 panel/views.py                   |  8 +++++++-
 payments/tests.py                | 42 ++++++++++++++++++++++++++++++++++++++++
 templates/base.html              |  2 +-
 templates/dashboard.html         |  2 +-
 templates/exams/exam_detail.html |  6 +++---
 templates/exams_list.html        |  4 ++--
 templates/panel/base.html        |  1 +
 templates/panel/settings.html    |  5 +++++
 templates/partials/new_year.html |  8 +++++---
 templates/premium.html           |  1 +
 users/models.py                  | 10 ++++++++++
 15 files changed, 109 insertions(+), 39 deletions(-)
```

## Recent commits
```
75abe39 wdqqw
684625e wqdfw
cbf9b2f feat(exams): implement "Choose TWO letters" question type with UI updates
33af8e5 Refactor listening notes and improve HTML structure
8709a25 Refactor code structure for improved readability and maintainability
68bd50b feat: Enhance caching strategy for tests and improve login failure handling
9d9f048 feat: Update writing task image and content for mock test 15
7bdd1bb feat: Update mock test content and image source for consistency
```

## Resume
Read `memory/HANDOFF.md` for intent/next-step, then reconcile against the diff above. If HANDOFF.md is older than this checkpoint, trust the diff.

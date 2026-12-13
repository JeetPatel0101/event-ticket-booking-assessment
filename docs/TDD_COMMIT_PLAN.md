# Suggested Red-Green-Refactor commit sequence

The code in this repo was delivered as a finished snapshot. To show a genuine TDD history,
re-create it in small steps in a fresh repo (first commit dated after you received the assessment).
For each step: commit the failing test (`test:`), then the minimum code (`feat:`), then cleanup (`refactor:`).
Add the AI co-author trailer to every commit where AI helped.

1. chore: init backend (FastAPI, pytest, TestClient)            -> `requirements.txt`, `pytest.ini`
2. test: auth register/login cases (RED)                        -> `tests/test_auth.py`
3. feat: users table, AuthService, JWT middleware (GREEN)       -> `db.py`, `services/auth.py`, `deps.py`
4. test: event create + admin-only + unique code (RED)          -> first block of `tests/test_events.py`
5. feat: EventService.create, routes (GREEN)
6. test: list upcoming / search filters (RED) -> feat: search (GREEN)
7. test: update / delete / add-seats (RED) -> feat (GREEN)
8. test: booking happy path, ticket-count validation, past events (RED) -> feat: BookingService.book (GREEN)
9. test: price snapshot, rounding (RED) -> feat/refactor
10. test: my bookings, cancel rules (RED) -> feat: cancel (GREEN)
11. refactor: extract validators / Clock injection; docs: README
12. feat(frontend): scaffold, API client, auth pages
13. feat(frontend): events dashboard + filters + booking modal
14. feat(frontend): my bookings + admin console
15. docs: screenshots, test report, "My AI Usage"

Co-author trailer format (two blank lines before it, as the brief specifies):

    git commit -m "feat: implement booking service" -m "" -m "Co-authored-by: Claude <noreply@anthropic.com>"

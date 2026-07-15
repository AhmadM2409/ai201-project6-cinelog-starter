# PR Response: feature/watchlist

Thanks for the review, @dev-lead. I addressed all six review comments and verified the final implementation with the test suite.

## Summary

This PR adds a watchlist feature so users can save films they plan to watch later. Watchlist entries are separate from collection entries, use UUID film IDs consistently, prevent duplicate user/film pairs, and are returned newest-first.

## Review Responses

### 1. Keep film IDs as UUID strings

Updated the watchlist model and service to use `db.String(36)` foreign keys and pass `film_id` through as a UUID string. The service does not cast IDs to integers.

### 2. Follow service naming conventions

Renamed the watchlist service functions to match the repo's `verb_to_noun` convention:

- `add_to_watchlist()`
- `remove_from_watchlist()`
- `get_watchlist()`

### 3. Prevent duplicate watchlist entries

Added a `UniqueConstraint` on `(user_id, film_id)` in `WatchlistEntry` and a service-level duplicate check that raises `AlreadyInWatchlistError`. The API maps that conflict to HTTP 409.

### 4. Add required service tests

Added `tests/test_watchlist.py` with coverage for:

- happy-path add
- duplicate/conflict handling
- nonexistent film IDs
- newest-first ordering
- removal behavior

### 5. Add complete API routes and error responses

Added `routes/watchlist.py` and registered it in the Flask app. The endpoints now support:

- `GET /watchlist/<user_id>`
- `POST /watchlist/<user_id>/add`
- `DELETE /watchlist/<user_id>/remove`

Missing `film_id` returns 400, nonexistent films return 404, duplicates return 409, and missing watchlist entries return 404.

### 6. Update documentation

Updated `README.md` to include the watchlist service, routes, tests, API overview, and data model.

## Manual Test Plan

1. Run `pytest tests/`.
2. Start the app with `python app.py`.
3. Create a user and film in the database, then POST `{"film_id": "<uuid>"}` to `/watchlist/<user_id>/add`.
4. Confirm `GET /watchlist/<user_id>` returns that film newest-first.
5. Confirm adding the same film again returns 409.
6. Confirm `DELETE /watchlist/<user_id>/remove` removes the film and a second delete returns 404.

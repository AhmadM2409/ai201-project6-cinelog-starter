# PR Response Doc — CineLog Watchlist Feature

## AI Usage

Codex was used to inspect the repository, implement changes, run tests, and help verify documentation and commit structure. Final decisions were checked against the actual CineLog code, tests, Git history, and assignment requirements before being written here.

## Comment 1 — Rename

**What I did:**
I addressed the naming feedback by using `add_to_watchlist()` as the service function name instead of `save_to_watchlist()`. The final watchlist service follows the existing verb-to-noun convention already used by `add_to_collection()`, `remove_from_collection()`, and `get_collection()`.

**How I verified:**
I inspected `services/watchlist_service.py` and confirmed the exported function is `add_to_watchlist(user_id, film_id)`. I also searched the repository for `save_to_watchlist` and confirmed no references remain. The route imports and calls `add_to_watchlist()`, and the watchlist tests import that same function.

## Comment 2 — Deduplication

**What I did:**
I added duplicate handling that mirrors the `add_to_collection()` pattern. Before creating a `WatchlistEntry`, `add_to_watchlist()` queries for an existing row with the same `user_id` and `film_id`; if one exists, it raises `AlreadyInWatchlistError`. The model also has a `UniqueConstraint` on `(user_id, film_id)` named `unique_user_film_watchlist`.

**How I verified:**
I compared the implementation with `services/collection_service.py`, where `add_to_collection()` checks for an existing `CollectionEntry` before inserting. I also verified `tests/test_watchlist.py` includes `test_add_to_watchlist_duplicate_raises`, which confirms the second add raises `AlreadyInWatchlistError` and that only one row exists.

## Comment 3 — Missing test

**What I did:**
I added `test_add_to_watchlist_nonexistent_film_raises` for the missing nonexistent-film case. The test uses the same fake UUID value and expectation pattern as `test_add_to_collection_nonexistent_film_raises`.

**How I verified:**
I inspected both `tests/test_collection.py` and `tests/test_watchlist.py` to confirm the watchlist test is modeled after the collection test. I also ran the full suite and confirmed the final result was 14 passed.

## Comment 4 — Default visibility

**My position:**
`public=True` is the better default for CineLog watchlists if a visibility field is added, because CineLog is framed as a community film tracking app and watchlists are useful as shared discovery signals.

**Reasoning:**
The current code does not yet include a `public` or `visibility` column, so there is no implemented default in `WatchlistEntry` to verify. As a product decision, though, public-by-default fits CineLog user behavior: users log films, rate them, build collections, and can use watchlists to show what they plan to watch next. That makes the watchlist part of the same social film-discovery loop as collections.

**Tradeoff acknowledged:**
The privacy tradeoff is real. Some users may treat a watchlist as personal planning rather than public identity. If visibility is implemented later, the UI and API should make the default clear and allow users to choose private watchlists without friction.

## Comment 5 — Sort order

**My position:**
The implemented newest-first order by `date_added` is the right default for `get_watchlist()`.

**Reasoning:**
The current watchlist service orders entries with `WatchlistEntry.date_added.desc()`, matching `get_collection()` and the README description that watchlists return newest first. For a planning list, the most recently added film is usually the freshest intent and should be easiest to find.

**Engagement with reviewer's point:**
Alphabetical sorting could still be useful, especially for longer watchlists where a user is trying to find a specific title. I would keep newest-first as the default and add an explicit sort option later, such as `?sort=title`, rather than changing the default behavior.

## Comment 6 — Rebase

**What conflicted:**
I did not find evidence that a merge conflict occurred. The branch is based on the UUID-refactored `main` branch, which includes commit `07ca580 refactor: migrate film IDs from integer to UUID`.

**How I resolved it:**
I kept the watchlist implementation consistent with the UUID-refactored models: `WatchlistEntry.user_id` and `WatchlistEntry.film_id` are `db.String(36)` foreign keys, and the service accepts UUID string IDs. No integer film-ID logic was introduced.

**How I verified no conflict remains:**
I inspected `models.py`, `services/watchlist_service.py`, and the Git history. `git log --merges main..HEAD` returned no merge commits on the feature branch, and `git diff --name-status main..HEAD` shows the expected watchlist, docs, and test changes. The full test suite passed with 14 passed.

### Git History Screenshot

![Clean conventional commit history](Screenshot/git-log.png)

## PR Description

This PR adds the CineLog watchlist feature. Users can add films they plan to watch, remove films from that list, and retrieve the list newest-first through the new `/watchlist/<user_id>` endpoints.

The visibility-default decision is to use `public=True` if visibility is added, because CineLog is a community film tracking app and public watchlists support discovery. The privacy tradeoff should be handled by making the setting visible and easy to change.

The sort-order decision is to keep newest-first by `date_added` as the default because recent additions best represent current watch intent. Alphabetical sorting can be added later as an explicit option for users managing longer watchlists.

Manual testing instructions:

1. Run `python -m pytest tests/` and confirm the suite reports 14 passed.
2. Start the app with `python app.py`.
3. Create or use an existing user and film in the local database.
4. Send `POST /watchlist/<user_id>/add` with `{"film_id": "<uuid>"}` and confirm the response is 201 with the created watchlist entry.
5. Send the same POST again and confirm the response is 409 for the duplicate.
6. Send `GET /watchlist/<user_id>` and confirm the film appears in newest-first order.
7. Send `DELETE /watchlist/<user_id>/remove` with the same `film_id` and confirm the response is 200.
8. Send the same DELETE again and confirm the response is 404 because the film is no longer in the watchlist.

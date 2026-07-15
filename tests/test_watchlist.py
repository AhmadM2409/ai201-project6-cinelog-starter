"""
tests/test_watchlist.py - CineLog

Tests for the watchlist service and API routes.
"""

from datetime import datetime, timezone, timedelta

import pytest
from app import create_app, db
from models import User, Film, WatchlistEntry
from services.watchlist_service import (
    add_to_watchlist,
    remove_from_watchlist,
    get_watchlist,
    FilmNotFoundError,
    AlreadyInWatchlistError,
    NotInWatchlistError,
)


@pytest.fixture
def app():
    """Create an isolated test app with an in-memory database."""
    app = create_app(config={
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """A Flask test client."""
    return app.test_client()


@pytest.fixture
def sample_user(app):
    """A user to use in tests."""
    with app.app_context():
        user = User(username="watcher", email="watcher@example.com")
        db.session.add(user)
        db.session.commit()
        return user.id


@pytest.fixture
def sample_film(app):
    """A film to use in tests."""
    with app.app_context():
        film = Film(title="Spirited Away", year=2001, genre="Animation")
        db.session.add(film)
        db.session.commit()
        return film.id


def test_add_to_watchlist_creates_entry(app, sample_user, sample_film):
    """
    Adding a valid film should create a WatchlistEntry in the database.
    """
    with app.app_context():
        entry = add_to_watchlist(user_id=sample_user, film_id=sample_film)

        assert entry is not None
        assert entry.user_id == sample_user
        assert entry.film_id == sample_film

        in_db = WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).first()
        assert in_db is not None


def test_add_to_watchlist_duplicate_raises(app, sample_user, sample_film):
    """
    Adding the same film twice should raise AlreadyInWatchlistError.
    """
    with app.app_context():
        add_to_watchlist(user_id=sample_user, film_id=sample_film)

        with pytest.raises(AlreadyInWatchlistError):
            add_to_watchlist(user_id=sample_user, film_id=sample_film)

        count = WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).count()
        assert count == 1


def test_add_to_watchlist_nonexistent_film_raises(app, sample_user):
    """
    Adding a film_id that does not exist should raise FilmNotFoundError.
    """
    with app.app_context():
        fake_film_id = "00000000-0000-0000-0000-000000000000"

        with pytest.raises(FilmNotFoundError):
            add_to_watchlist(user_id=sample_user, film_id=fake_film_id)


def test_get_watchlist_returns_newest_first(app, sample_user):
    """
    get_watchlist() should return films sorted by date_added descending.
    """
    with app.app_context():
        film_a = Film(title="Moonlight", year=2016, genre="Drama")
        film_b = Film(title="Arrival", year=2016, genre="Sci-Fi")
        db.session.add_all([film_a, film_b])
        db.session.commit()

        earlier = datetime.now(timezone.utc) - timedelta(days=3)
        later = datetime.now(timezone.utc)

        entry_a = WatchlistEntry(
            user_id=sample_user, film_id=film_a.id, date_added=earlier
        )
        entry_b = WatchlistEntry(
            user_id=sample_user, film_id=film_b.id, date_added=later
        )
        db.session.add_all([entry_a, entry_b])
        db.session.commit()

        watchlist = get_watchlist(sample_user)
        titles = [f["title"] for f in watchlist]

        assert titles == ["Arrival", "Moonlight"]
        assert "date_added" in watchlist[0]


def test_remove_from_watchlist_deletes_entry(app, sample_user, sample_film):
    """
    Removing an existing watchlist entry should delete it from the database.
    """
    with app.app_context():
        add_to_watchlist(user_id=sample_user, film_id=sample_film)

        removed = remove_from_watchlist(user_id=sample_user, film_id=sample_film)

        assert removed is True
        assert WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).first() is None


def test_remove_from_watchlist_missing_entry_raises(app, sample_user, sample_film):
    """
    Removing a film that is not in the watchlist should raise NotInWatchlistError.
    """
    with app.app_context():
        with pytest.raises(NotInWatchlistError):
            remove_from_watchlist(user_id=sample_user, film_id=sample_film)


def test_watchlist_add_route_returns_created_entry(client, sample_user, sample_film):
    """
    POST /watchlist/<user_id>/add should create and return a watchlist entry.
    """
    response = client.post(
        f"/watchlist/{sample_user}/add",
        json={"film_id": sample_film},
    )

    assert response.status_code == 201
    payload = response.get_json()
    assert payload["user_id"] == sample_user
    assert payload["film_id"] == sample_film


def test_watchlist_add_route_duplicate_returns_conflict(
    client, sample_user, sample_film
):
    """
    Duplicate POSTs should return HTTP 409 instead of creating another row.
    """
    client.post(f"/watchlist/{sample_user}/add", json={"film_id": sample_film})
    response = client.post(
        f"/watchlist/{sample_user}/add",
        json={"film_id": sample_film},
    )

    assert response.status_code == 409
    assert "already" in response.get_json()["error"]


def test_watchlist_add_route_missing_film_id_returns_bad_request(
    client, sample_user
):
    """
    POST /watchlist/<user_id>/add requires a film_id in the JSON body.
    """
    response = client.post(f"/watchlist/{sample_user}/add", json={})

    assert response.status_code == 400
    assert response.get_json()["error"] == "film_id is required"


def test_watchlist_remove_route_returns_not_found_for_missing_entry(
    client, sample_user, sample_film
):
    """
    DELETE /watchlist/<user_id>/remove should return 404 for missing entries.
    """
    response = client.delete(
        f"/watchlist/{sample_user}/remove",
        json={"film_id": sample_film},
    )

    assert response.status_code == 404
    assert "not in this user's watchlist" in response.get_json()["error"]

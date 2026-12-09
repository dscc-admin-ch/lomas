import re
from pathlib import Path

import pytest

from lomas_core.models.collections import User, UserId
from lomas_server.admin_database.local_database import LocalAdminDatabase


@pytest.fixture
def db(tmp_path: Path) -> LocalAdminDatabase:
    return LocalAdminDatabase(tmp_path)


def make_user(name: str, email: str) -> User:
    return User(id=UserId(name=name, email=email), may_query=True)


def email_taken(email: str) -> str:
    return re.escape(f"email {email} already exists")


def test_put_user_duplicate_email(db: LocalAdminDatabase) -> None:
    db.put_user(make_user("alice", "alice@example.com"))

    with pytest.raises(KeyError, match=email_taken("alice@example.com")):
        db.put_user(make_user("bob", "alice@example.com"))


def test_load_users_duplicate_email(db: LocalAdminDatabase) -> None:
    users = [make_user("alice", "same@example.com"), make_user("bob", "same@example.com")]

    with pytest.raises(KeyError, match=email_taken("same@example.com")):
        db.load_users_collection(users, overwrite=False)

    assert not db.does_user_exist("bob")


def test_load_users_overwrite_keeps_other_users(db: LocalAdminDatabase) -> None:
    db.put_user(make_user("alice", "alice@example.com"))
    db.put_user(make_user("bob", "bob@example.com"))

    # Overwriting alice with bob's email must fail, not silently delete bob.
    with pytest.raises(KeyError, match=email_taken("bob@example.com")):
        db.load_users_collection([make_user("alice", "bob@example.com")], overwrite=True)

    assert {u.id.name for u in db.users()} == {"alice", "bob"}

    # Overwriting alice with a new email works.
    db.load_users_collection([make_user("alice", "alice2@example.com")], overwrite=True)
    assert db.get_user("alice").id.email == "alice2@example.com"


def test_replace_user_duplicate_email(db: LocalAdminDatabase) -> None:
    db.put_user(make_user("alice", "alice@example.com"))
    db.put_user(make_user("bob", "bob@example.com"))

    with pytest.raises(KeyError, match=re.escape("Another user has email alice@example.com")):
        db.replace_user(make_user("bob", "alice@example.com"))

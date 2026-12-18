import re
from pathlib import Path

import pytest

from lomas_core.models.collections import User, UserId
from lomas_core.models.responses import Job
from lomas_server.admin_database.local_database import LocalAdminDatabase


@pytest.fixture
def db(tmp_path: Path) -> LocalAdminDatabase:
    return LocalAdminDatabase(tmp_path)


def make_user(name: str, email: str) -> User:
    return User(id=UserId(name=name, email=email), may_query=True)


def email_taken(email: str) -> str:
    return re.escape(f"or email {email}")


def test_put_user_duplicate_email(db: LocalAdminDatabase) -> None:
    db.put_user(make_user("alice", "alice@example.com"))

    with pytest.raises(KeyError, match=email_taken("alice@example.com")):
        db.put_user(make_user("bob", "alice@example.com"))


def test_load_users_duplicate_email(db: LocalAdminDatabase) -> None:
    users = [make_user("alice", "same@example.com"), make_user("bob", "same@example.com")]

    with pytest.raises(KeyError, match=email_taken("same@example.com")):
        db.load_users_collection(users, overwrite=False)

    assert db.get_user_by_name("bob") is None


def test_load_users_overwrite_keeps_other_users(db: LocalAdminDatabase) -> None:
    db.put_user(make_user("alice", "alice@example.com"))
    db.put_user(make_user("bob", "bob@example.com"))

    # Overwriting alice with bob's email must fail, not silently delete bob.
    with pytest.raises(KeyError, match=email_taken("bob@example.com")):
        db.load_users_collection([make_user("alice", "bob@example.com")], overwrite=True)

    assert {u.id.name for u in db.users()} == {"alice", "bob"}

    # Overwriting alice with a new email works.
    db.load_users_collection([make_user("alice", "alice2@example.com")], overwrite=True)
    alice = db.get_user_by_name("alice")
    assert alice is not None
    assert alice.id.email == "alice2@example.com"


def test_replace_user_duplicate_email(db: LocalAdminDatabase) -> None:
    db.put_user(make_user("alice", "alice@example.com"))
    bob = db.put_user(make_user("bob", "bob@example.com"))

    bob.id.email = "alice@example.com"
    with pytest.raises(KeyError, match=email_taken("alice@example.com")):
        db.replace_user(bob)


def test_users_are_keyed_by_uid(db: LocalAdminDatabase) -> None:
    alice = db.put_user(make_user("alice", "alice@example.com"))

    assert db.does_user_exist(alice.id.uid)
    assert db.get_user(alice.id.uid) == alice
    assert db.get_user_by_name("alice") == alice
    assert db.get_user_by_name("nobody") is None

    with pytest.raises(KeyError, match=re.escape("name alice or email other@example.com")):
        db.put_user(make_user("alice", "other@example.com"))

    # Renaming keeps the uid.
    alice.id.name = "alice2"
    db.replace_user(alice)
    assert db.get_user(alice.id.uid).id.name == "alice2"
    assert db.get_user_by_name("alice") is None

    db.del_user(alice.id.uid)
    assert not db.does_user_exist(alice.id.uid)


def test_load_users_overwrite_keeps_uid(db: LocalAdminDatabase) -> None:
    alice = db.put_user(make_user("alice", "alice@example.com"))

    db.load_users_collection([make_user("alice", "alice@example.com")], overwrite=True)

    assert db.users() == [alice]


def test_queries_follow_uid(db: LocalAdminDatabase) -> None:
    alice = db.put_user(make_user("alice", "alice@example.com"))
    job = Job(requested_by="alice", requested_by_uid=alice.id.uid, dataset_name="PENGUIN", query=None)
    db.put_job(job)
    assert db.get_job(job.uid).requested_by_uid == alice.id.uid


def test_load_users_overwrite_keeps_sub(db: LocalAdminDatabase) -> None:
    alice = db.put_user(make_user("alice", "alice@example.com"))
    assert db.link_sub(alice.id.uid, "sub-alice")
    assert not db.link_sub(alice.id.uid, "sub-other")

    db.load_users_collection([make_user("alice", "alice@example.com")], overwrite=True)

    stored = db.get_user_by_sub("sub-alice")
    assert stored is not None
    assert stored.id.uid == alice.id.uid

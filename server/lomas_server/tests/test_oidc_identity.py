"""Identity resolution of authenticated users (no IdP needed: claims are given directly)."""

import logging
from pathlib import Path

import pytest
from pydantic import ValidationError

from lomas_core.exceptions import UserNotFoundException
from lomas_core.models.collections import User, UserId
from lomas_core.models.constants import AuthenticationType
from lomas_server.admin_database.local_database import LocalAdminDatabase
from lomas_server.auth.auth import FreePassAuthenticator, OIDCAuthenticator, OIDCUserClaims


@pytest.fixture
def db(tmp_path: Path) -> LocalAdminDatabase:
    db = LocalAdminDatabase(tmp_path)
    db.put_user(User(id=UserId(name="alice", email="alice@example.com"), may_query=True))
    db.put_user(User(id=UserId(name="bob", email="bob@example.com"), may_query=True))
    return db


def oidc(link_by_verified_email: bool = True) -> OIDCAuthenticator:
    return OIDCAuthenticator(
        authentication_type=AuthenticationType.OIDC,
        oidc_discovery_url="http://idp.invalid/.well-known/openid-configuration",
        link_by_verified_email=link_by_verified_email,
    )


def claims(sub: str, email: str, verified: bool = True, name: str = "Alice") -> OIDCUserClaims:
    return OIDCUserClaims(sub=sub, email=email, email_verified=verified, name=name)


def test_first_login_links_by_verified_email(db: LocalAdminDatabase) -> None:
    user_id = oidc().user_id_from_claims(claims("sub-alice", "alice@example.com"), db)

    assert user_id.name == "alice"
    assert user_id.sub == "sub-alice"
    stored = db.get_user_by_sub("sub-alice")
    assert stored is not None
    assert stored.id.uid == user_id.uid


def test_identity_follows_sub_not_email_or_name(db: LocalAdminDatabase) -> None:
    oidc().user_id_from_claims(claims("sub-alice", "alice@example.com"), db)

    # Email and name changed at the IdP: still alice.
    user_id = oidc().user_id_from_claims(claims("sub-alice", "new@example.com", name="Bob"), db)
    assert user_id.name == "alice"


def test_same_display_name_stays_distinct(db: LocalAdminDatabase) -> None:
    alice = oidc().user_id_from_claims(claims("sub-1", "alice@example.com", name="Sam"), db)
    bob = oidc().user_id_from_claims(claims("sub-2", "bob@example.com", name="Sam"), db)

    assert alice.uid != bob.uid


def test_unverified_email_is_not_linked(db: LocalAdminDatabase) -> None:
    with pytest.raises(UserNotFoundException):
        oidc().user_id_from_claims(claims("sub-alice", "alice@example.com", verified=False), db)

    assert db.get_user_by_sub("sub-alice") is None


def test_linking_can_be_disabled(db: LocalAdminDatabase) -> None:
    with pytest.raises(UserNotFoundException):
        oidc(link_by_verified_email=False).user_id_from_claims(claims("sub-alice", "alice@example.com"), db)

    # An admin sets the subject instead.
    alice = db.get_user_by_name("alice")
    assert alice is not None
    alice.id.sub = "sub-alice"
    db.replace_user(alice)
    assert oidc(False).user_id_from_claims(claims("sub-alice", "x@example.com"), db).name == "alice"


def test_linked_user_is_not_taken_over(db: LocalAdminDatabase) -> None:
    oidc().user_id_from_claims(claims("sub-alice", "alice@example.com"), db)

    # Another IdP account later shows alice's (verified) email: no second link.
    with pytest.raises(UserNotFoundException):
        oidc().user_id_from_claims(claims("sub-other", "alice@example.com"), db)

    stored = db.get_user_by_name("alice")
    assert stored is not None
    assert stored.id.sub == "sub-alice"


def test_claims_parsing() -> None:
    with pytest.raises(ValidationError):
        OIDCUserClaims.model_validate({"email": "alice@example.com", "email_verified": True})

    # Only a JSON true counts as verified; other claims are kept.
    parsed = OIDCUserClaims.model_validate({"sub": "s", "email_verified": "true", "groups": ["a"]})
    assert parsed.email_verified is False
    assert parsed.model_extra == {"groups": ["a"]}


def test_unknown_user(db: LocalAdminDatabase) -> None:
    with pytest.raises(UserNotFoundException):
        oidc().user_id_from_claims(claims("sub-x", "nobody@example.com"), db)


def test_free_pass_warns_on_each_request(db: LocalAdminDatabase, caplog: pytest.LogCaptureFixture) -> None:
    authenticator = FreePassAuthenticator(authentication_type=AuthenticationType.FREE_PASS)
    caplog.clear()

    with caplog.at_level(logging.WARNING):
        assert authenticator.get_user_id("alice", db).name == "alice"
        assert authenticator.get_user_id("alice", db).name == "alice"

    assert len([r for r in caplog.records if "without verification" in r.message]) == 2

from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, HttpUrl

from lomas_core.models.constants import DB_TYPE_FIELD, PrivateDatabaseType
from lomas_core.models.responses import Budget

# Dataset of User
# -----------------------------------------------------------------------------


class DatasetOfUser(BaseModel):
    """BaseModel for informations of a user on a dataset."""

    dataset_name: str
    initial_budget: Budget
    total_spent_budget: Budget = Field(default=Budget.zero())


# User
# -----------------------------------------------------------------------------


class UserId(BaseModel):
    """BaseModel for user identification."""

    uid: UUID = Field(default_factory=uuid4)
    """Internal, immutable user id. Generated when not given (e.g. in user collection files)."""
    name: str
    """Unique user name, can be changed."""
    sub: str | None = None
    """OIDC subject (`sub` claim) of the user at the identity provider. Set on first login if unset."""
    email: str
    client_secret: Annotated[
        str | None,
        Field(default=None, exclude=True),  # exclude the field at serialization for security reasons
    ]


class User(BaseModel):
    """BaseModel for a user in a user collection."""

    id: UserId
    may_query: bool
    admin: bool = False
    datasets: dict[str, DatasetOfUser] = {}


class UserCollection(BaseModel):
    """BaseModel for users collection."""

    users: list[User]


# Dataset Access Data
# -----------------------------------------------------------------------------


class DSPathAccess(BaseModel):
    """BaseModel for a local dataset."""

    database_type: Literal[PrivateDatabaseType.PATH]
    path: HttpUrl | Path  # force check Path should be relative ? or move prefix logic closer


class DSS3Access(BaseModel):
    """BaseModel for a dataset on S3."""

    database_type: Literal[PrivateDatabaseType.S3]
    endpoint_url: HttpUrl
    bucket: str
    key: str
    access_key_id: str | None = None
    secret_access_key: str | None = None
    credentials_name: str


class DSInfo(BaseModel):
    """BaseModel for a dataset."""

    dataset_name: str
    dataset_access: Annotated[DSPathAccess | DSS3Access, Field(discriminator=DB_TYPE_FIELD)]
    metadata_access: Annotated[DSPathAccess | DSS3Access, Field(discriminator=DB_TYPE_FIELD)]


class DatasetsCollection(BaseModel):
    """BaseModel for datasets collection."""

    datasets: list[DSInfo]

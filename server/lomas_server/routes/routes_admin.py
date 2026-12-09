from typing import Annotated
from uuid import UUID

import httpx
from csvw_eo.metadata_structure import TableMetadata
from fastapi import APIRouter, Body, Form, Request, Response, Security, UploadFile, status
from fastapi.responses import JSONResponse, RedirectResponse

from lomas_core.constants import Scopes
from lomas_core.exceptions import (
    DatasetNotFoundException,
    InvalidQueryException,
    UserNotFoundException,
)
from lomas_core.models.collections import DSInfo, User, UserId
from lomas_core.models.requests import (
    AddDatasetModel,
    LomasBudgetRequest,
    LomasRequestModel,
    RenameUserRequest,
    SetUserSubRequest,
)
from lomas_core.models.requests_examples import (
    EXAMPLE_GET_ADMIN_DB_DATA,
    EXAMPLE_GET_DUMMY_DATASET,
)
from lomas_core.models.responses import (
    Budget,
    Job,
)
from lomas_server.admin_database.constants import BudgetDBKey, TopDBKey as TK
from lomas_server.admin_database.local_database import LocalAdminDatabase
from lomas_server.models.responses import BackupResponse, ConfigResponse
from lomas_server.routes.error_handler import API_ERROR_RESPONSES
from lomas_server.routes.utils import get_user_id_from_authenticator
from lomas_server.utils.backup_storage import store_backup

router = APIRouter(responses=API_ERROR_RESPONSES)
example_get_admin_db_data_body = Body(EXAMPLE_GET_ADMIN_DB_DATA)
example_get_dummy_dataset_body = Body(EXAMPLE_GET_DUMMY_DATASET)


@router.get("/")
async def root() -> RedirectResponse:
    """Redirect root endpoint to the state endpoint.

    Returns:
        JSONResponse: The state of the server instance.
    """
    return RedirectResponse(url="/state")


@router.get("/live")
async def health_handler(request: Request) -> JSONResponse:
    """HealthCheck endpoint: server alive.

    Returns:
        JSONResponse: "live"
    """
    config = request.app.state.config
    port = config.user_host_port
    url = f"http://localhost:{port}/live"

    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(url)  # without await -> deadlock
            if response.status_code == status.HTTP_200_OK and response.json().get("status") == "alive":
                return JSONResponse(content={"status": "alive"})

    except (httpx.RequestError, Exception):
        pass

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "unhealthy", "detail": "User server is not alive"},
    )


# Get server state
@router.get("/state", tags=["ADMIN_USER"])
async def get_state(
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
) -> JSONResponse:
    """Returns the current state dict of this server instance.

    Args:
        _ (UserId): A UserId object identifying the user.

    Returns:
        JSONResponse: The state of the server instance.
    """
    return JSONResponse(
        content={
            "state": "live",
        }
    )


# Get server config
@router.get(
    "/config",
    tags=["ADMIN_USER"],
)
async def get_server_config(
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
) -> ConfigResponse:
    """Returns the config of this server instance.

    Args:
        _ (UserId): A UserId object identifying the user.

    Returns:
        ConfigResponse: The server config.
    """
    return ConfigResponse()


#############################
# ADMIN DASHBOARD           #
#############################


@router.get("/datasets")
def list_datasets(
    request: Request, _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])]
) -> list[str]:
    db: LocalAdminDatabase = request.app.state.admin_database
    return [ds.dataset_name for ds in db.datasets()]


@router.get("/users")
def list_users(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    name: str | None = None,
) -> list[User]:
    """Lists all users, or only the user with the given name (to find its uid)."""
    db: LocalAdminDatabase = request.app.state.admin_database
    if name is None:
        return db.users()
    user = db.get_user_by_name(name)
    return [] if user is None else [user]


@router.post("/users")
def put_user(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    new_user: User,
) -> User:
    """Adds a new user with an associated budget for a given dataset.

    Args:
        new_user (User): User to add. Its uid is generated if not given.

    Returns:
        User: The added user, with its uid.
    """
    db: LocalAdminDatabase = request.app.state.admin_database
    try:
        return db.put_user(new_user)
    except KeyError as e:
        raise InvalidQueryException(str(e)) from e


@router.post("/usersfile")
def add_users_yaml(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    file: UploadFile,
    clean: Annotated[bool, Form()],
    overwrite: Annotated[bool, Form()],
    # data: Annotated[FormData, Form()] | None = None
) -> list[User]:
    """Add all users from a yaml file.

    Args:
        file (Path): a path to the YAML file location
        clean (bool): boolean flag
            True if drop current user collection
            False if keep current user collection

    Returns:
        list[User]: The users added, with their uid.
    """
    db: LocalAdminDatabase = request.app.state.admin_database
    try:
        return db.add_users_via_yaml(file.file, clean=clean, overwrite=overwrite)
    except KeyError as e:
        raise InvalidQueryException(str(e)) from e


@router.delete("/users/{user_uid}")
def delete_user(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    user_uid: UUID,
) -> None:
    """Deletes the lomas user.

    Args:
        user_uid (UUID): The uid of the user to be deleted.
    """
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_user_exist(user_uid):
        raise UserNotFoundException(str(user_uid))

    return db.del_user(user_uid)


@router.patch("/users/{user_uid}")
def rename_user(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    user_uid: UUID,
    body: RenameUserRequest,
) -> User:
    """Renames the user. Its uid, budgets and archives do not change.

    Args:
        user_uid (UUID): The uid of the user to rename.
        body (RenameUserRequest): The new name.

    Returns:
        User: The renamed user.
    """
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_user_exist(user_uid):
        raise UserNotFoundException(str(user_uid))

    user = db.get_user(user_uid)
    user.id.name = body.name
    try:
        db.replace_user(user)
    except KeyError as e:
        raise InvalidQueryException(str(e)) from e
    return user


@router.put("/users/{user_uid}/sub")
def set_user_sub(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    user_uid: UUID,
    body: SetUserSubRequest,
) -> User:
    """Links the user to an IdP account (OIDC subject), replacing any previous link.

    Needed when linking by verified email is disabled, or to fix a link by hand.

    Args:
        user_uid (UUID): The uid of the user to link.
        body (SetUserSubRequest): The OIDC subject.

    Returns:
        User: The linked user.
    """
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_user_exist(user_uid):
        raise UserNotFoundException(str(user_uid))

    user = db.get_user(user_uid)
    user.id.sub = body.sub
    try:
        db.replace_user(user)
    except KeyError as e:
        raise InvalidQueryException(str(e)) from e
    return user


@router.delete("/users/{user_uid}/sub")
def unlink_user_sub(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    user_uid: UUID,
) -> User:
    """Unlinks the user from its IdP account (OIDC subject).

    The user is linked again on its next login by verified email, e.g. after a change of IdP.

    Args:
        user_uid (UUID): The uid of the user to unlink.

    Returns:
        User: The unlinked user.
    """
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_user_exist(user_uid):
        raise UserNotFoundException(str(user_uid))

    user = db.get_user(user_uid)
    user.id.sub = None
    db.replace_user(user)
    return user


@router.delete("/collections/{collection_name}")
def delete_collection(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    collection_name: TK,
) -> None:
    """Drops the given collection from the administration database.

    Args:
        collection_name (str): The collection to drop.
    """
    db: LocalAdminDatabase = request.app.state.admin_database
    return db.drop_collection(collection_name)


@router.post("/dataset/bulk")
def add_dataset_bulk(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    file: UploadFile,
    clean: Annotated[bool, Form()],
) -> None:
    db: LocalAdminDatabase = request.app.state.admin_database
    config = request.app.state.config
    return db.add_datasets_via_yaml(file.file, clean=clean, path_prefix=config.data_directory)


@router.post("/dataset")
def add_dataset(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    body: AddDatasetModel,
) -> None:
    db: LocalAdminDatabase = request.app.state.admin_database
    return db.add_dataset(
        body.dataset_name,
        body.database_type,
        body.metadata_database_type,
        body.dataset_path,
        body.metadata_path,
    )


@router.delete("/dataset/{dataset_name}")
def delete_dataset(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    dataset_name: str,
) -> None:
    db: LocalAdminDatabase = request.app.state.admin_database
    return db.del_dataset(dataset_name)


@router.patch("/users/{user_uid}/dataset")
def add_dataset_to_user(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    user_uid: UUID,
    body: LomasRequestModel,
) -> None:
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_user_exist(user_uid):
        raise UserNotFoundException(str(user_uid))

    return db.add_dataset_to_user(user_uid, body.dataset_name, Budget.zero())


@router.patch("/users/{user_uid}/dataset/del")
def del_dataset_to_user(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    user_uid: UUID,
    body: LomasRequestModel,
) -> None:
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_user_exist(user_uid):
        raise UserNotFoundException(str(user_uid))

    return db.del_dataset_to_user(user_uid, body.dataset_name)


@router.patch("/users/{user_uid}/dataset/budget")
def set_budget(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    user_uid: UUID,
    body: LomasBudgetRequest,
) -> None:
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_user_exist(user_uid):
        raise UserNotFoundException(str(user_uid))

    db.set_budget(
        user_uid, body.dataset_name, BudgetDBKey.INITIAL, Budget(epsilon=body.epsilon, delta=body.delta)
    )


@router.get("/users/{user_uid}/archive")
def get_archives_user(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    user_uid: UUID,
) -> list[Job]:
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_user_exist(user_uid):
        raise UserNotFoundException(str(user_uid))

    return db.get_user_queries(user_uid)


@router.get("/dataset/{dataset_name}")
def get_dataset(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    dataset_name: str,
) -> DSInfo:
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_dataset_exist(dataset_name):
        raise DatasetNotFoundException(dataset_name)

    return db.get_dataset(dataset_name)


@router.get("/dataset/{dataset_name}/metadata")
def get_dataset_metadata_admin(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    dataset_name: str,
) -> TableMetadata:
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_dataset_exist(dataset_name):
        raise DatasetNotFoundException(dataset_name)

    return db.get_dataset_metadata(dataset_name)


@router.patch("/dataset/{dataset_name}/metadata")
def set_dataset_metadata_admin(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    dataset_name: str,
    file: UploadFile,
) -> None:
    db: LocalAdminDatabase = request.app.state.admin_database

    if not db.does_dataset_exist(dataset_name):
        raise DatasetNotFoundException(dataset_name)

    db.set_dataset_metadata(dataset_name, file.file)


@router.get("/backup")
def backup_admin_database(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
) -> BackupResponse:

    db: LocalAdminDatabase = request.app.state.admin_database
    config = request.app.state.config

    data = db.backup()
    destination = store_backup(data, db.backup_filename(), config.database_directory, config.backup)

    return BackupResponse(location=destination.location, is_s3=destination.is_s3, size_bytes=len(data))


@router.get("/bootstrap")
def get_bootstrap(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    response: Response,
) -> None:
    # Just returns ok if bootstrap still set.
    if request.app.state.admin_database.get_bootstrap_disabled():
        response.status_code = status.HTTP_410_GONE
    else:
        response.status_code = status.HTTP_200_OK


@router.delete("/bootstrap")
def delete_bootstrap(
    request: Request,
    _: Annotated[UserId, Security(get_user_id_from_authenticator, scopes=[Scopes.ADMIN])],
    response: Response,
) -> None:
    # Bootstrap never set or already removed -> gone forever
    if request.app.state.admin_database.get_bootstrap_disabled():
        response.status_code = status.HTTP_410_GONE
    else:
        request.app.state.admin_database.set_bootstrap_disabled(True)

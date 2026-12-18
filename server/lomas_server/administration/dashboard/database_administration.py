import json
from functools import partial
from pathlib import Path

import httpx2
import pandas as pd
import streamlit as st
import yaml
from returns.converters import maybe_to_result
from returns.maybe import Maybe, Some
from returns.pipeline import flow
from returns.pointfree import alt, bind, bind_result, lash, map_
from returns.result import Failure, ResultE, Success

from lomas_core.models.collections import User, UserCollection, UserId
from lomas_core.models.constants import PrivateDatabaseType
from lomas_core.models.requests import (
    LomasBudgetRequest,
    LomasRequestModel,
    RenameUserRequest,
    SetUserSubRequest,
)
from lomas_core.models.responses import Budget
from lomas_server.admin_database.constants import TopDBKey as TK
from lomas_server.administration.dashboard.utils import (
    confirm_delete,
    ensure_user_has_datasets,
    find_user,
    get_datasets,
    get_user_df,
    get_users,
    list_users,
    query_lomas_auth,
)
from lomas_server.administration.dex.dex_admin import (
    add_dex_user,
    add_dex_users,
    del_all_dex_users,
    del_dex_user,
)
from lomas_server.utils.query import call_if_dex, get_config, recover_if_410

EPSILON_LIMIT = 500.0
EPSILON_STEP = 0.01

DELTA_LIMIT = 0.5
DELTA_STEP = 0.00001


st.title("Bootstrap permissions")

bootstrap_exists = flow(
    query_lomas_auth("/bootstrap", httpx2.get),
    lash(lambda e: recover_if_410(e, default=False)),
    alt(lambda e: st.error(f"Error while fetching bootstrap state: {e}")),
    map_(lambda e: True if e is None else False),  # Define bootstrap_exists
)

delete_bootstrap = False
match bootstrap_exists:
    case Failure():
        pass  # case handled above
    case Success(True):
        with st.container(horizontal_alignment="center"):
            delete_bootstrap = st.button(
                "Delete bootstrap permissions", type="primary", key="del_bootstrap_button"
            )
    case Success(False):
        st.success("Bootstrap permissions already removed")

if delete_bootstrap:
    confirm_delete(
        "Delete bootstrap permissions permanently?",
        lambda: query_lomas_auth("/bootstrap", httpx2.delete),
        "Bootstrap has been deleted",
    )

st.divider()
st.title("Users")

row_selector = flow(
    get_user_df(),
    # Render error (if any)
    alt(lambda e: st.error(f"Error while fetching User dataframe: {e}")),
    # build the dataframe
    map_(
        lambda df: st.dataframe(
            # dsofuser is unserializable (hiding it still spams errors); ids are shown for the selected user.
            df.drop(["dsofuser", "Uid", "IdP subject"], axis=1),
            on_select="rerun",
            selection_mode="single-row",
        )
    ),
)

selected_row: ResultE[pd.DataFrame] = flow(
    row_selector,
    # transform empty row into a Result
    bind_result(
        lambda event: (
            Success(event.selection.rows[0])
            if len(event.selection.rows) > 0
            else Failure(IndexError("No row selected"))
        )
    ),
    # extract the row (safeguarding user_df possible errors)
    bind(lambda idx: get_user_df().map(lambda df: df.iloc[idx])),
)


def show_user_ids(row: pd.Series) -> None:
    sub = f"`{row['IdP subject']}`" if pd.notna(row["IdP subject"]) else "not linked yet"
    st.markdown(f"**{row.Name}**: uid `{row.Uid}`, IdP subject {sub}")


selected_row.map(show_user_ids)

budget_editor = flow(
    selected_row,
    # allow safe \.dsofuser
    bind_result(ensure_user_has_datasets),
    # build the editor
    map_(lambda row: row.dsofuser),
    map_(lambda dsofuser: dsofuser.assign(initial_budget=dsofuser.initial_budget.apply(json.dumps))),
    map_(lambda dsofuser: dsofuser.assign(total_spent_budget=dsofuser.total_spent_budget.apply(json.dumps))),
    map_(
        lambda row: st.data_editor(
            row,
            column_config={
                "dataset_name": st.column_config.TextColumn(label="Dataset", disabled=True),
                "initial_budget": st.column_config.TextColumn(
                    label="initial_budget", required=True, disabled=False
                ),
                "total_spent_budget": st.column_config.TextColumn(
                    label="total_spent_budget", required=True, disabled=True
                ),
            },
            hide_index=True,
        )
    ),
    map_(
        lambda dsofuser: dsofuser.assign(
            initial_budget=dsofuser.initial_budget.apply(Budget.model_validate_json)
        )
    ),
    map_(
        lambda dsofuser: dsofuser.assign(
            total_spent_budget=dsofuser.total_spent_budget.apply(Budget.model_validate_json)
        )
    ),
)


def update_budget(row: ResultE[pd.DataFrame], edited_row: pd.DataFrame) -> None:
    user_select = row.Name
    user_uid = row.Uid

    initial_dsofuser = row.dsofuser.copy()
    initial_dsofuser.initial_budget = initial_dsofuser.initial_budget.apply(Budget.model_validate)
    initial_dsofuser.total_spent_budget = initial_dsofuser.total_spent_budget.apply(Budget.model_validate)

    diff = edited_row.set_index("dataset_name") - initial_dsofuser.set_index("dataset_name")

    for t in diff.itertuples():
        if t.initial_budget != Budget.zero():
            new_val = edited_row.set_index("dataset_name").loc[t.Index]
            budgetReq = LomasBudgetRequest(
                dataset_name=t.Index,
                epsilon=new_val.initial_budget.epsilon,
                delta=new_val.initial_budget.delta,
            )
            query_lomas_auth(
                f"/users/{user_uid}/dataset/budget",
                httpx2.patch,
                json=budgetReq.model_dump(),
            )

            st.success(
                f"Updated ε, δ of {user_select} on dataset {budgetReq.dataset_name} to {budgetReq.epsilon}, {budgetReq.delta}"
            )


update_budget_from_row = flow(
    selected_row, bind_result(ensure_user_has_datasets), map_(lambda row: partial(update_budget, row))
)

budget_editor.apply(update_budget_from_row)


def ds_multi_select(row: ResultE[pd.DataFrame], datasets_list: list[str]) -> None:
    user_select = row.Name
    remaining_ds = set(datasets_list) - set(row.datasets)
    with st.form("Add Dataset to User"):
        ds_multi_select_pill = st.pills(
            f"Add Dataset to {user_select}", options=remaining_ds, selection_mode="multi"
        )
        submit = st.form_submit_button()

    if submit:
        for selected in ds_multi_select_pill:
            query_lomas_auth(
                f"/users/{row.Uid}/dataset",
                httpx2.patch,
                json=LomasRequestModel(dataset_name=selected).model_dump(),
            )
            st.toast(f":green[{selected} added to {user_select}]")


update_user_ds_from_row = flow(
    selected_row,
    map_(lambda row: partial(ds_multi_select, row)),
)

ds_user_editor = get_datasets().apply(update_user_ds_from_row)


def prev_query_btn(row: ResultE[pd.DataFrame]) -> ResultE[httpx2.Response]:
    if st.button("Previous queries"):
        return query_lomas_auth(f"/users/{row.Uid}/archive", httpx2.get)
    return Failure(None)


flow(
    selected_row,
    bind(prev_query_btn),
    map_(st.write),
)


def rename_user_form(row: pd.Series) -> None:
    with st.form("Rename user"):
        new_name = st.text_input(f"Rename {row.Name}", key="rename_user_input")
        submit = st.form_submit_button("Rename")

    if submit and new_name:
        match query_lomas_auth(
            f"/users/{row.Uid}", httpx2.patch, json=RenameUserRequest(name=new_name).model_dump()
        ):
            case Success(_):
                st.success(f"{row.Name} renamed to {new_name}.")
            case Failure(e):
                st.error(f"Failed to rename {row.Name}: {e}")


def set_user_sub_form(row: pd.Series) -> None:
    # Links the user by hand, e.g. when linking by verified email is disabled.
    with st.form("Set IdP subject"):
        new_sub = st.text_input(f"IdP subject (sub) of {row.Name}", key="set_user_sub_input")
        submit = st.form_submit_button("Set IdP subject")

    if submit and new_sub:
        match query_lomas_auth(
            f"/users/{row.Uid}/sub", httpx2.put, json=SetUserSubRequest(sub=new_sub).model_dump()
        ):
            case Success(_):
                st.success(f"{row.Name} linked to IdP subject {new_sub}.")
            case Failure(e):
                st.error(f"Failed to link {row.Name}: {e}")


def unlink_user_btn(row: pd.Series) -> None:
    # A linked user can be unlinked, e.g. after an IdP change: it is linked again on next login.
    if pd.isna(row["IdP subject"]):
        return
    if st.button("Unlink IdP account", key="btn_unlink_user"):
        match query_lomas_auth(f"/users/{row.Uid}/sub", httpx2.delete):
            case Success(_):
                st.success(f"{row.Name} unlinked, linked again on next login.")
            case Failure(e):
                st.error(f"Failed to unlink {row.Name}: {e}")


selected_row.map(rename_user_form)
selected_row.map(set_user_sub_form)
selected_row.map(unlink_user_btn)


def add_lomas_user(new_user: User) -> ResultE:
    # Dex is only changed once lomas accepted the change, so a refused user is not left in Dex.
    return query_lomas_auth("/users", httpx2.post, json=new_user.model_dump(mode="json")).bind(
        lambda _: call_if_dex(  # We keep the Maybe so that we only add dex user if DexConfig
            partial(
                add_dex_user,
                user_name=new_user.id.name,
                user_email=new_user.id.email,
                user_password=new_user.id.client_secret,
            )
        )
    )


def drop_lomas_collection(collection_name: str) -> ResultE[httpx2.Response]:
    return query_lomas_auth(f"/collections/{collection_name}", httpx2.delete)


#############################
# GUI and user interactions #
#############################

st.subheader("Add user")
with st.form("Add user"):
    c1, c2, c3 = st.columns(3, vertical_alignment="center")
    with c1:
        au_username = st.text_input("Username", key="au_username_key")
    with c2:
        au_email = st.text_input("Email", key="au_email_key")
    with c3:
        get_dex_config = flow(get_config(), map_(lambda config: Maybe.from_optional(config.dex_config)))
        match get_dex_config:
            case Failure(_):
                pass
            case Success(Maybe.empty):
                st.write("Make sure the user exists at your ID provider!")
                au_password = None
            case Success(Some(dex_config)):
                au_password = st.text_input(
                    "Password (can be empty)",
                    key="au_password",
                    type="password",
                )
    submit = st.form_submit_button()

if submit:
    # Also checked by the server, but here we can name the user holding the email.
    email_owners = get_user_df().map(lambda udf: dict(zip(udf.Email, udf.Name, strict=True))).value_or({})
    if au_username in list_users():
        st.warning(f"User {au_username} already in the database.")
    elif au_email in email_owners:
        st.warning(f"Email {au_email} already used by user {email_owners[au_email]}.")
    elif au_username and au_email:
        new_user = User(
            id=UserId(name=au_username, email=au_email, client_secret=au_password),
            may_query=False,
            datasets={},
        )
        match add_lomas_user(new_user):
            case Success(_):
                st.success(f"User {au_username} added.")
            case Failure(fail):
                st.error(f"Failed to add {au_username}: {fail}")
    else:
        st.warning("Please fill all fields.")

# --------------------------------------

st.subheader("Bulk users import")

u_file = st.file_uploader("User collection (YAML)", type="yaml")
u_clean = st.toggle("Remove all current users")
u_overwrite = st.toggle("Overwrite existing users")

if u_file and st.button("Import"):
    import_res: ResultE = query_lomas_auth(
        "/usersfile", httpx2.post, json={"clean": u_clean, "overwrite": u_overwrite}, files={"file": u_file}
    ).alt(lambda e: f"Failed to import collection because {e}")

    def import_dex_users(_: object) -> ResultE:
        # Reset cursor to start of file
        u_file.seek(0)
        return call_if_dex(
            partial(
                add_dex_users,
                user_list=UserCollection(**yaml.safe_load(u_file)),
                clean=u_clean,
                overwrite=u_clean,  # TODO u_file does not resolve
            )
        ).alt(lambda e: f"Users imported in lomas, but failed to create dex users because: {e}")

    # Dex is only changed once lomas accepted the import.
    match import_res.bind(import_dex_users):
        case Failure(msg):
            st.error(msg)
        case Success(_):
            st.success("Users imported")
            [st.toast(f"(+) **{username}**") for username in list_users()]


st.divider()
st.title("Datasets")

# TODO: How to nicely show dataset & metadata
ds_select_io = get_datasets().map(lambda ds_list: st.selectbox("Dataset", ds_list, key="select_ds_view"))
match ds_select_io:
    case Failure(e):
        st.warning(f"fail to get dataset list: {e}")
    case Success(None):
        # No selections / no dataset avail. in lomas
        pass
    case Success(ds_select):
        cols = st.columns(2)
        with cols[0]:
            if st.button("Show", key="btn_show_ds"):
                match query_lomas_auth(f"/dataset/{ds_select}", httpx2.get):
                    case Success(dataset_info):
                        st.json(dataset_info, expanded=2)
                    case Failure(fail):
                        st.error(f"{fail}")

        with cols[1]:
            if st.button("Metadata"):
                match query_lomas_auth(f"/dataset/{ds_select}/metadata", httpx2.get):
                    case Success(dataset_metadata):
                        st.json(dataset_metadata, expanded=2)
                    case Failure(fail):
                        st.error(f"{fail}")

        st.divider()
        st.subheader(f"Add/Set metadata to {ds_select}")
        uploaded_metadata = st.file_uploader("File", key="uploaded_metadata_ds")
        if st.button("Submit", key="set_metadata", disabled=(uploaded_metadata is None)):
            match query_lomas_auth(
                f"/dataset/{ds_select}/metadata", httpx2.patch, files={"file": uploaded_metadata}
            ):
                case Success(_):
                    st.success(f"Metadata added to {ds_select}.")
                case Failure(e):
                    st.error(f"Failed to set metadata for {ds_select}:\n{e}")

# ------------------------

# FIXME: Single DS Add
st.subheader("Add dataset")
ad_dataset = st.text_input("Name", key="ad_dataset")
ad_dataset_warning: bool = get_datasets().map(lambda ds_list: ad_dataset in ds_list).value_or(False)
if ad_dataset_warning:
    st.warning(f"{ad_dataset} already in Database.")

ad_path = st.text_input("Path", key="ad_path")

st.write("Metadata")
uploaded_metadata = st.file_uploader("File", key="uploaded_metadata")
ad_meta_path = None  # pylint: disable=invalid-name
if uploaded_metadata is not None:
    ad_meta_path = Path("/tmp/metadata.yaml")
    ad_meta_path.write_bytes(uploaded_metadata.getbuffer())

if st.button("Submit", key="add_dataset", disabled=(uploaded_metadata is None)) and not ad_dataset_warning:
    match query_lomas_auth(
        "/dataset",
        httpx2.post,
        json={
            "dataset_name": ad_dataset,
            "database_type": PrivateDatabaseType.PATH,
            "metadata_database_type": PrivateDatabaseType.PATH,
            "dataset_path": ad_path,
            "metadata_path": str(ad_meta_path),
        },
    ):
        case Success(_):
            st.success(f"Dataset {ad_dataset} added.")
        case Failure(e):
            st.error(f"Failed to add dataset:\n{e}")

# --------------------------------------

st.subheader("Bulk datasets import")
dataset_collection = st.file_uploader("Dataset collection", type="yaml")
ds_clean = st.toggle("Overwrite all current datasets")

if st.button("Import", key="btn_import_ds", disabled=(not dataset_collection)):

    def on_success(arg: httpx2.Response) -> ResultE[list[str]]:
        st.success("Datasets imported")
        return get_datasets()

    def toast_ds(ds_list: list[str]) -> None:
        for ds in ds_list:
            st.toast(f"(+) **{ds}**")

    query_lomas_auth(
        "/dataset/bulk", httpx2.post, json={"clean": ds_clean}, files={"file": dataset_collection}
    ).alt(lambda e: st.error(f"Failed to import datasets: {e}")).bind(on_success).map(toast_ds)


# ---------------------------------------------

st.divider()
st.title("Deletion")
_, center, _ = st.columns(3)
with center:
    st.markdown(":warning: :red[**Danger Zone: deleting is final**]")

col1, col2 = st.columns(2)
with col1:
    usernames = list_users()
    user_select_d: ResultE[str] = (
        Success(st.selectbox("Username", usernames, key="user_select_d"))
        if len(usernames) > 0
        else Failure(None)
    )

with col2:
    user_d: ResultE[User] = user_select_d.bind(lambda username: get_users().bind(find_user(username)))
    ds_select_d: ResultE[str] = (
        user_d.alt(st.warning)
        .map(lambda user: [ds.dataset_name for ds in user.datasets.values()])
        .map(lambda user_ds_list: st.selectbox("Dataset", user_ds_list, key="ds_select_d"))
        .map(Maybe.from_optional)
        .bind(maybe_to_result)
    )


def delete_username_menu(user: User) -> None:
    username = user.id.name
    st.subheader("**Delete User**")
    with st.form("Delete User"):
        submit = st.form_submit_button(f"delete {username}", type="primary")

    if submit:

        def delete_lomas_user() -> ResultE:
            # Dex is only changed once lomas accepted the change.
            return query_lomas_auth(f"/users/{user.id.uid}", httpx2.delete).bind(
                lambda _: call_if_dex(partial(del_dex_user, user_name=username))
            )

        confirm_delete(
            f"Are you sure you want to delete user **{username}**?",
            delete_lomas_user,
            f"**{username}** has been removed",
        )


user_d.map(delete_username_menu)


def delete_dataset_menu(user: User, ds_name: str) -> None:
    username = user.id.name
    cols = st.columns(2)
    with cols[0]:
        st.subheader("**Remove dataset from user**")
        with st.form("Remove dataset from user"):
            submit = st.form_submit_button(f"Remove {ds_name} from {username}", type="primary")

        if submit:
            confirm_delete(
                f"Remove dataset **{ds_name}** from user **{username}**?",
                lambda: query_lomas_auth(
                    f"/users/{user.id.uid}/dataset/del",
                    httpx2.patch,
                    json=LomasRequestModel(dataset_name=ds_name).model_dump(),
                ),
                f"**{ds_name}** has been removed from user **{username}**",
            )


user_d.map(lambda user: ds_select_d.map(lambda ds_name: delete_dataset_menu(user, ds_name)))


def confirm_delete_dataset(ds_name: str) -> None:
    if st.button("Delete", key="btn_delete_ds"):
        confirm_delete(
            f"Delete dataset **{ds_name}** permanently?",
            lambda: query_lomas_auth(f"/dataset/{ds_name}", httpx2.delete),
            f"**{ds_name}** has been removed.",
        )


st.subheader("**Delete dataset**")
ds_delete_select_io = flow(
    get_datasets(),
    map_(lambda ds_list: st.selectbox("Dataset", ds_list, key="select_ds_view_delete")),
    alt(lambda e: st.error(f"Fail to get dataset list: {e}")),
    map_(Maybe.from_optional),
    bind(maybe_to_result),
    map_(confirm_delete_dataset),
)

st.subheader("Delete full collection")
col1, col2, col3 = st.columns(3, vertical_alignment="center")

with col1:
    if st.button("Delete all Users", type="primary", key="delete_all_users"):

        def del_all_lomas_users() -> ResultE:
            # Dex is only changed once lomas accepted the change.
            return drop_lomas_collection(TK.USERS).bind(lambda _: call_if_dex(del_all_dex_users))

        confirm_delete(
            "Are you sure you want to delete ALL USERS?",
            del_all_lomas_users,
            "All Users deleted.",
        )

with col2:
    if st.button("Delete all Datasets", type="primary", key="delete_all_datasets"):
        confirm_delete(
            "Are you sure you want to delete ALL DATASETS?",
            lambda: drop_lomas_collection(TK.DATASETS),
            "All Datasets deleted.",
        )

with col3:
    if st.button("Delete all Archives", type="primary", key="delete_all_archives"):
        confirm_delete(
            "Are you sure you want to delete ALL ARCHIVES?",
            lambda: drop_lomas_collection(TK.ARCHIVE),
            "All Archives deleted.",
        )

st.divider()
st.title("Backup")
st.write("Creates a backup of the admin database (jobs, users, archives).")
if st.button("Backup now", key="btn_backup_admin_db"):
    match query_lomas_auth("/backup", httpx2.get):
        case Success(backup_info):
            size_kb = backup_info["size_bytes"] / 1024
            st.success(f"Backup written to `{backup_info['location']}` ({size_kb:.1f} KB).")
        case Failure(e):
            st.error(f"Backup failed: {e}")

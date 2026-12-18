import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from lomas_core.exceptions import InvalidQueryException
from lomas_core.models.collections import DatasetOfUser, DSInfo, DSPathAccess, User, UserId
from lomas_core.models.constants import PrivateDatabaseType
from lomas_core.models.requests import SmartnoiseSQLQueryModel
from lomas_core.models.requests_examples import EXAMPLE_SMARTNOISE_SQL
from lomas_core.models.responses import Budget, Job, OpenDPQueryResult, QueryResponse
from lomas_server.admin_database.constants import BudgetDBKey
from lomas_server.admin_database.local_database import LocalAdminDatabase
from lomas_server.routes.utils import set_query_result

USER = "Dr.Antartica"
DATASET = "PENGUIN"
INITIAL_BUDGET = Budget(epsilon=10, delta=0.5)
TEST_DATA = Path(__file__).parent / "test_data"


def make_user(name: str) -> User:
    return User(
        id=UserId(name=name, email=f"{name}@example.com"),
        may_query=True,
        datasets={DATASET: DatasetOfUser(dataset_name=DATASET, initial_budget=INITIAL_BUDGET)},
    )


def make_dataset(name: str, metadata_file: str = "penguin_metadata.json") -> DSInfo:
    def access(path: str) -> DSPathAccess:
        return DSPathAccess(database_type=PrivateDatabaseType.PATH, path=Path(path))

    return DSInfo(
        dataset_name=name,
        dataset_access=access("test_penguin.csv"),
        metadata_access=access(f"metadata/{metadata_file}"),
    )


@pytest.fixture
def db(tmp_path):
    database = LocalAdminDatabase(tmp_path / "db")
    database.put_user(make_user(USER))
    return database


@pytest.fixture
def job(db):
    """A job handed over to a worker."""
    query = SmartnoiseSQLQueryModel.model_validate(EXAMPLE_SMARTNOISE_SQL)
    db.put_job(Job(requested_by=USER, dataset_name=DATASET, query=query))
    return db.get_job_pending()


def complete(job: Job, epsilon: float) -> Job:
    """The update sent back by the worker for a successful job."""
    result = OpenDPQueryResult(value=42)
    response = QueryResponse(requested_by=USER, result=result, epsilon=epsilon, delta=0.1)
    return job.model_copy().complete(response)


def test_query_result_charges_budget(db, job):
    set_query_result(db, complete(job, epsilon=3))

    stored_job = db.get_job(job.uid)
    assert stored_job.success()
    assert stored_job.result.result.value == 42
    assert db.get_budget(USER, DATASET, BudgetDBKey.SPENT) == Budget(epsilon=3, delta=0.1)


def test_query_result_over_budget_is_not_released(db, job):
    with pytest.raises(InvalidQueryException, match="Not enough budget"):
        set_query_result(db, complete(job, epsilon=11))

    stored_job = db.get_job(job.uid)
    assert stored_job.failure()
    assert stored_job.result is None
    assert "Not enough budget" in stored_job.error.message
    assert db.get_budget(USER, DATASET, BudgetDBKey.SPENT) == Budget.zero()


def test_query_result_failed_in_worker_is_free(db, job):
    set_query_result(db, job.model_copy().fail(InvalidQueryException("Bad query")))

    stored_job = db.get_job(job.uid)
    assert stored_job.failure()
    assert "Bad query" in stored_job.error.message
    assert db.get_budget(USER, DATASET, BudgetDBKey.SPENT) == Budget.zero()


def test_late_query_result_is_ignored(db, job):
    set_query_result(db, complete(job, epsilon=3))

    with pytest.raises(InvalidQueryException, match="not in progress"):
        set_query_result(db, complete(job, epsilon=4))

    assert db.get_job(job.uid).result.epsilon == 3
    assert db.get_budget(USER, DATASET, BudgetDBKey.SPENT) == Budget(epsilon=3, delta=0.1)


def test_load_datasets_unreadable_metadata_adds_nothing(db):
    datasets = [make_dataset("A"), make_dataset("B", metadata_file="missing.json")]

    with pytest.raises(FileNotFoundError):
        db.load_dataset_collection(datasets, TEST_DATA)

    assert db.datasets() == []


def test_load_datasets_is_rolled_back_on_duplicate(db):
    db.load_dataset_collection([make_dataset("B")], TEST_DATA)

    # A is inserted before the duplicate B fails
    with pytest.raises(KeyError, match="B already exists"):
        db.load_dataset_collection([make_dataset("A"), make_dataset("B")], TEST_DATA)

    assert [ds.dataset_name for ds in db.datasets()] == ["B"]


def test_load_users_is_rolled_back_on_duplicate(db):
    # Alice is inserted before the duplicate USER fails
    with pytest.raises(KeyError, match="already exists"):
        db.load_users_collection([make_user("Alice"), make_user(USER)], overwrite=False)

    assert [user.id.name for user in db.users()] == [USER]


@pytest.mark.parametrize("overwrite", [True, False])
def test_load_users_is_committed(db, overwrite):
    db.load_users_collection([make_user("Alice"), make_user("Bob")], overwrite=overwrite)

    assert {user.id.name for user in db.users()} == {USER, "Alice", "Bob"}


def test_budget_is_not_charged_if_result_cannot_be_stored(db, job, monkeypatch):
    update_job = db.update_job

    def fail_on_success(job_update, *args):
        if job_update.success():
            raise RuntimeError("Cannot store job")
        update_job(job_update, *args)

    monkeypatch.setattr(db, "update_job", fail_on_success)

    with pytest.raises(RuntimeError, match="Cannot store job"):
        set_query_result(db, complete(job, epsilon=3))

    assert db.get_job(job.uid).failure()
    assert db.get_budget(USER, DATASET, BudgetDBKey.SPENT) == Budget.zero()


def test_concurrent_updates_of_a_user_are_all_kept(db):
    names = [f"DATASET_{i}" for i in range(20)]

    with ThreadPoolExecutor(max_workers=10) as executor:
        # list() to raise any exception of the threads
        list(executor.map(lambda name: db.add_dataset_to_user(USER, name, INITIAL_BUDGET), names))
    assert set(db.get_user(USER).datasets) == {DATASET, *names}

    with ThreadPoolExecutor(max_workers=10) as executor:
        list(executor.map(lambda name: db.del_dataset_to_user(USER, name), names))
    assert set(db.get_user(USER).datasets) == {DATASET}


def test_clean_load_replaces_the_collections(db):
    db.load_dataset_collection([make_dataset("A")], TEST_DATA)

    db.add_users_via_yaml(TEST_DATA / "test_user_collection.yaml", clean=True, overwrite=False)
    db.add_datasets_via_yaml(TEST_DATA / "test_datasets.yaml", clean=True, path_prefix=TEST_DATA)

    # Dr.Antartica is in the file too: without clean, it would be a duplicate
    assert len(db.users()) > 1
    assert "A" not in {ds.dataset_name for ds in db.datasets()}


def test_failed_clean_load_keeps_the_collections(db, tmp_path):
    db.load_dataset_collection([make_dataset("A")], TEST_DATA)

    invalid = tmp_path / "invalid.yaml"
    invalid.write_text(yaml.safe_dump({"users": [{"id": "invalid"}], "datasets": [{}]}))
    with pytest.raises(ValidationError):
        db.add_users_via_yaml(invalid, clean=True, overwrite=False)
    with pytest.raises(ValidationError):
        db.add_datasets_via_yaml(invalid, clean=True)

    # Valid, but fails while inserting
    alice, dataset = make_user("Alice"), make_dataset("B")
    with pytest.raises(KeyError):
        db.load_users_collection([alice, alice], overwrite=False, clean=True)
    with pytest.raises(KeyError):
        db.load_dataset_collection([dataset, dataset.model_copy(deep=True)], TEST_DATA, clean=True)

    assert [user.id.name for user in db.users()] == [USER]
    assert [ds.dataset_name for ds in db.datasets()] == ["A"]


def test_databases_use_wal(db, caplog):
    for path in db._sqlite_paths_to_backup():  # pylint: disable=protected-access
        with closing(sqlite3.connect(path)) as conn:
            assert conn.execute("PRAGMA journal_mode").fetchone() == ("wal",)
    assert "WAL" not in caplog.text


def test_warns_if_wal_cannot_be_enabled(tmp_path, monkeypatch, caplog):
    # In-memory databases keep their journal mode, as on file systems without shared memory
    connect = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda path, **kwargs: connect(":memory:", **kwargs))

    LocalAdminDatabase(tmp_path / "db")

    assert caplog.text.count("Could not enable WAL journal mode") == 2

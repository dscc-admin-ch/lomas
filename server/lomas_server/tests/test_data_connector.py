"""Tests of the dataset connectors: lazy polars scans against the pandas reader."""

import json
from pathlib import Path

import pandas as pd
import polars as pl
import pytest
from csvw_eo.metadata_structure import TableMetadata
from polars.testing import assert_frame_equal

from lomas_core.exceptions import InternalServerException
from lomas_core.models.collections import DSS3Access
from lomas_core.models.constants import DatasetFileType, PrivateDatabaseType
from lomas_server.data_connector.path_connector import PathConnector
from lomas_server.data_connector.s3_connector import S3Connector
from lomas_server.routes.utils import get_dataset_connector
from lomas_server.tests.test_api_root import TestSetupRootAPIEndpoint

TEST_DATA = Path(__file__).parent / "test_data"
# Has "NA" nulls, TRUE/FALSE booleans and dates.
COVID_CSV = TEST_DATA / "covid_synthetic_data.csv"


def load_metadata(name: str) -> TableMetadata:
    with open(TEST_DATA / "metadata" / name, encoding="utf-8") as f:
        return TableMetadata.from_dict(json.load(f))


@pytest.fixture(name="covid_metadata")
def fixture_covid_metadata() -> TableMetadata:
    return load_metadata("covid_synthetic_metadata.json")


@pytest.fixture(name="covid_reference")
def fixture_covid_reference(covid_metadata: TableMetadata) -> pd.DataFrame:
    """The dataset as read by pandas.read_csv, which the connectors must match."""
    connector = PathConnector(metadata=covid_metadata, dataset_path=COVID_CSV)
    return pd.read_csv(COVID_CSV, dtype=connector.dtypes, parse_dates=connector.datetime_columns)


def test_csv_scan_matches_pandas(covid_metadata: TableMetadata, covid_reference: pd.DataFrame) -> None:
    """The lazy csv scan gives the same frame as pandas.read_csv, "NA" included, in polars and in pandas."""
    connector = PathConnector(metadata=covid_metadata, dataset_path=COVID_CSV)
    lf = connector.get_polars_lf()
    assert isinstance(lf, pl.LazyFrame)
    df = lf.collect()
    assert df["subType"].null_count() > 0  # "NA" read as null, not as the string "NA"
    assert_frame_equal(df, pl.from_pandas(covid_reference))
    pd.testing.assert_frame_equal(connector.get_pandas_df(), covid_reference)


def test_csv_types_matched_by_name(
    tmp_path: Path, covid_metadata: TableMetadata, covid_reference: pd.DataFrame
) -> None:
    """Csv types are matched by column name, not position: columns in another order."""
    path = tmp_path / "reversed.csv"
    pd.read_csv(COVID_CSV, dtype=str, keep_default_na=False).iloc[:, ::-1].to_csv(path, index=False)

    df = PathConnector(metadata=covid_metadata, dataset_path=path).get_polars_lf().collect()
    assert_frame_equal(df.select(covid_reference.columns), pl.from_pandas(covid_reference))


def test_csv_booleans_as_numbers(
    tmp_path: Path, covid_metadata: TableMetadata, covid_reference: pd.DataFrame
) -> None:
    """Booleans written as 1/0.0 are read as pandas does (PUMS uses 0/1)."""
    path = tmp_path / "bool01.csv"
    raw = pd.read_csv(COVID_CSV, dtype=str, keep_default_na=False)
    for col in ["hospitalization", "death"]:
        raw[col] = raw[col].replace({"TRUE": "1", "FALSE": "0.0"})
    raw.to_csv(path, index=False)

    df = PathConnector(metadata=covid_metadata, dataset_path=path).get_polars_lf().collect()
    assert_frame_equal(df, pl.from_pandas(covid_reference))


def test_csv_invalid_boolean_fails(tmp_path: Path, covid_metadata: TableMetadata) -> None:
    """An unknown boolean value fails when the data is read, it is not made null."""
    path = tmp_path / "badbool.csv"
    raw = pd.read_csv(COVID_CSV, dtype=str, keep_default_na=False)
    raw.loc[0, "death"] = "maybe"
    raw.to_csv(path, index=False)

    lf = PathConnector(metadata=covid_metadata, dataset_path=path).get_polars_lf()
    with pytest.raises(pl.exceptions.InvalidOperationError):
        lf.collect()


def test_parquet_matches_csv(
    tmp_path: Path, covid_metadata: TableMetadata, covid_reference: pd.DataFrame
) -> None:
    """Parquet gives the same frames as the csv, in polars and in pandas."""
    path = tmp_path / "covid.parquet"
    # Other int and datetime precisions than the metadata: the connector casts them.
    pl.from_pandas(covid_reference).with_columns(
        pl.col(pl.Int64).cast(pl.Int32), pl.col(pl.Datetime).cast(pl.Datetime("us"))
    ).write_parquet(path)
    connector = PathConnector(metadata=covid_metadata, dataset_path=path)

    assert_frame_equal(connector.get_polars_lf().collect(), pl.from_pandas(covid_reference))
    pd.testing.assert_frame_equal(connector.get_pandas_df(), covid_reference)


def write_covid_csv(path: Path, column: str, values: dict[int, str]) -> Path:
    """Write the covid csv with some cells of a column replaced, as raw strings."""
    raw = pd.read_csv(COVID_CSV, dtype=str, keep_default_na=False)
    for row, value in values.items():
        raw.loc[row, column] = value
    raw.to_csv(path, index=False)
    return path


def test_csv_integers_like_pandas(
    tmp_path: Path, covid_reference: pd.DataFrame, covid_metadata: TableMetadata
) -> None:
    """Integers written as floats or with spaces are read as pandas does."""
    path = write_covid_csv(tmp_path / "ints.csv", "temporal", {0: "31.0", 1: " 31 ", 2: "3.1e1"})

    df = PathConnector(metadata=covid_metadata, dataset_path=path).get_polars_lf().collect()
    assert df["temporal"].head(3).to_list() == [31, 31, 31]
    assert_frame_equal(df, pl.from_pandas(covid_reference))


def test_csv_non_whole_integer_fails(tmp_path: Path, covid_metadata: TableMetadata) -> None:
    """A non whole number in an integer column fails, as in pandas, it is not truncated."""
    path = write_covid_csv(tmp_path / "frac.csv", "temporal", {0: "31.5"})

    connector = PathConnector(metadata=covid_metadata, dataset_path=path)
    with pytest.raises(pl.exceptions.InvalidOperationError):
        connector.get_polars_lf().collect()
    with pytest.raises(InternalServerException, match="temporal"):
        connector.get_pandas_df()


def test_parquet_non_whole_integer_fails(
    tmp_path: Path, covid_metadata: TableMetadata, covid_reference: pd.DataFrame
) -> None:
    """Floats in an integer column are read if whole, and fail if not instead of being truncated."""
    whole = pl.from_pandas(covid_reference).with_columns(pl.col("temporal").cast(pl.Float64))
    path = tmp_path / "whole.parquet"
    whole.write_parquet(path)
    lf = PathConnector(metadata=covid_metadata, dataset_path=path).get_polars_lf()
    assert_frame_equal(lf.collect(), pl.from_pandas(covid_reference))

    path = tmp_path / "frac.parquet"
    whole.with_row_index().with_columns(
        pl.when(pl.col("index") == 0).then(pl.col("temporal") + 0.5).otherwise(pl.col("temporal"))
    ).drop("index").write_parquet(path)
    lf = PathConnector(metadata=covid_metadata, dataset_path=path).get_polars_lf()
    with pytest.raises(pl.exceptions.InvalidOperationError):
        lf.collect()


def test_unsupported_file_type(tmp_path: Path, covid_metadata: TableMetadata) -> None:
    """A file that is neither csv nor parquet is refused by both readers.

    The location is set by the admin, so this is not the user's error.
    """
    path = tmp_path / "covid.json"
    path.write_text("{}")
    connector = PathConnector(metadata=covid_metadata, dataset_path=path)

    with pytest.raises(InternalServerException):
        connector.get_polars_lf()
    with pytest.raises(InternalServerException):
        connector.get_pandas_df()


def test_file_type_case_insensitive(covid_metadata: TableMetadata) -> None:
    """File suffixes are matched without case: .CSV is a csv."""
    connector = PathConnector(metadata=covid_metadata, dataset_path=COVID_CSV)
    assert connector.file_type_from_suffix(".CSV") == DatasetFileType.CSV
    assert connector.file_type_from_suffix(".Parquet") == DatasetFileType.PARQUET


def test_missing_file_fails_on_scan(tmp_path: Path, covid_metadata: TableMetadata) -> None:
    """A missing file fails when the scan is built, not later in OpenDP."""
    path = tmp_path / "gone.csv"
    path.write_text("id\n1\n")
    connector = PathConnector(metadata=covid_metadata, dataset_path=path)
    path.unlink()

    with pytest.raises(InternalServerException):
        connector.get_polars_lf()


class TestS3Connector(TestSetupRootAPIEndpoint):
    """S3 connector built as the worker does, from test_datasets_with_s3.yaml.

    S3 parquet is covered end to end by the client integration tests on TITANIC.
    """

    def test_s3_csv_scan_matches_pandas(self) -> None:
        """The lazy scan of an S3 csv gives the same frame as boto3 and pandas.read_csv."""
        connector = get_dataset_connector(
            self.config.database, "TINTIN_S3_TEST", self.config.private_db_credentials
        )
        assert isinstance(connector, S3Connector)
        body = connector._client.get_object(Bucket=connector.bucket, Key=connector.key)["Body"]
        expected = pd.read_csv(body, dtype=connector.dtypes, parse_dates=connector.datetime_columns)
        assert_frame_equal(connector.get_polars_lf().collect(), pl.from_pandas(expected))
        pd.testing.assert_frame_equal(connector.get_pandas_df(), expected)


@pytest.mark.parametrize(
    ("key", "file_type"),
    [
        ("data/titanic.parquet", DatasetFileType.PARQUET),
        ("data/titanic.PARQUET", DatasetFileType.PARQUET),
        ("data/titanic.csv", DatasetFileType.CSV),
        ("data/titanic", DatasetFileType.CSV),
    ],
)
def test_s3_file_type(covid_metadata: TableMetadata, key: str, file_type: DatasetFileType) -> None:
    """S3 suffixes are matched without case, keys without a known suffix are csv."""
    credentials = DSS3Access(
        database_type=PrivateDatabaseType.S3,
        endpoint_url="http://localhost:9000",
        bucket="bucket",
        key=key,
        credentials_name="creds",
    )
    assert S3Connector(metadata=covid_metadata, credentials=credentials).file_type == file_type

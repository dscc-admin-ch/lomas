from functools import cached_property
from pathlib import PurePosixPath
from typing import Literal

import boto3
import pandas as pd
import polars as pl
from pydantic import computed_field

from lomas_core.exceptions import InternalServerException
from lomas_core.models.collections import DSS3Access
from lomas_core.models.constants import DatasetFileType
from lomas_server.data_connector.data_connector import DataConnector


class S3Connector(DataConnector):
    """DataConnector for dataset in S3 storage.

    File can be csv or parquet.
    """

    type: Literal["S3Connector"] = "S3Connector"

    credentials: DSS3Access

    # private to avoid serialization
    @cached_property
    def _client(self) -> boto3.session.Session.client:
        return boto3.client(
            "s3",
            endpoint_url=str(self.credentials.endpoint_url),
            aws_access_key_id=self.credentials.access_key_id,
            aws_secret_access_key=self.credentials.secret_access_key,
        )

    @property
    def _storage_options(self) -> dict[str, str]:
        """Polars (object_store) options, equivalent to the boto3 client above."""
        endpoint = self.credentials.endpoint_url
        options = {"aws_endpoint_url": str(endpoint).rstrip("/")}
        if endpoint.scheme == "http":
            options["aws_allow_http"] = "true"
        if self.credentials.access_key_id is not None:
            options["aws_access_key_id"] = self.credentials.access_key_id
        if self.credentials.secret_access_key is not None:
            options["aws_secret_access_key"] = self.credentials.secret_access_key
        return options

    @computed_field  # type: ignore[prop-decorator]
    @property
    def bucket(self) -> str:
        return self.credentials.bucket

    @computed_field  # type: ignore[prop-decorator]
    @property
    def key(self) -> str:
        return self.credentials.key

    @property
    def file_type(self) -> DatasetFileType:
        """File type: parquet for a .parquet key, csv for any other key (as before parquet support).

        Unlike PathConnector, unknown suffixes are read as csv: existing S3 keys may have none.
        """
        match PurePosixPath(self.key).suffix.lower():
            case DatasetFileType.PARQUET:
                return DatasetFileType.PARQUET
            case _:
                return DatasetFileType.CSV

    def get_pandas_df(self) -> pd.DataFrame:
        """Get the data in pandas dataframe format.

        Raises:
            InternalServerException: If the dataset cannot be read.

        Returns:
            pd.DataFrame: pandas dataframe of dataset
        """
        if self.df is not None:
            return self.df

        match self.file_type:
            case DatasetFileType.PARQUET:
                self.df = self.lazy_to_pandas()
            case DatasetFileType.CSV:
                obj = self._client.get_object(Bucket=self.bucket, Key=self.key)
                try:
                    self.df = pd.read_csv(obj["Body"], dtype=self.dtypes, parse_dates=self.datetime_columns)
                except Exception as err:
                    raise InternalServerException(
                        "Error reading csv at s3 path:" + f"{self.bucket}/{self.key}: {err}"
                    ) from err
        return self.df

    def get_polars_lf(self) -> pl.LazyFrame:
        """Get the data as a lazy scan of the S3 object.

        The credentials are in the storage options of the plan: never log the plan.

        Returns:
            pl.LazyFrame: The polars lazyframe for this dataset.
        """
        return self.scan(
            f"s3://{self.bucket}/{self.key}",
            self.file_type,
            f"s3 path:{self.bucket}/{self.key}",
            self._storage_options,
        )

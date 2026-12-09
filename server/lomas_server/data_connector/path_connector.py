from pathlib import Path, PurePosixPath
from typing import Literal

import pandas as pd
import polars as pl
from pydantic import FilePath, HttpUrl

from lomas_core.exceptions import InternalServerException
from lomas_core.models.constants import DatasetFileType
from lomas_server.data_connector.data_connector import DataConnector


class PathConnector(DataConnector):
    """
    DataConnector for dataset located at constant path.

    Path can be local or remote (http). File can be csv or parquet.
    """

    type: Literal["PathConnector"] = "PathConnector"

    dataset_path: FilePath | HttpUrl

    @property
    def file_type(self) -> DatasetFileType:
        """File type, from the suffix of the path.

        Raises:
            InternalServerException: If the file type is not supported.
        """
        if isinstance(self.dataset_path, Path):
            suffix = self.dataset_path.suffix
        else:
            suffix = PurePosixPath(self.dataset_path.path or "").suffix
        return self.file_type_from_suffix(suffix)

    def get_pandas_df(self) -> pd.DataFrame:
        """Get the data in pandas dataframe format.

        Raises:
            InternalServerException: If the file type is not supported or the file cannot be read.

        Returns:
            pd.DataFrame: pandas dataframe of dataset
        """
        if self.df is not None:
            return self.df

        match self.file_type:
            case DatasetFileType.PARQUET:
                self.df = self.lazy_to_pandas()
            case DatasetFileType.CSV:
                try:
                    self.df = pd.read_csv(
                        str(self.dataset_path),
                        dtype=self.dtypes,
                        parse_dates=self.datetime_columns,
                    )
                except Exception as err:
                    raise InternalServerException(
                        f"Error reading csv at http path:{self.dataset_path}: {err}",
                    ) from err
        return self.df

    def get_polars_lf(self) -> pl.LazyFrame:
        """Get the data as a lazy scan of the file.

        Returns:
            pl.LazyFrame: The polars lazyframe for this dataset.
        """
        return self.scan(str(self.dataset_path), self.file_type, str(self.dataset_path))

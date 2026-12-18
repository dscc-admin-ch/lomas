from abc import ABC, abstractmethod
from typing import Annotated

import pandas as pd
import polars as pl
from csvw_eo.datatypes import XSD_GROUP_MAP, DataTypes, DataTypesGroups, to_pandas_dtype
from csvw_eo.metadata_structure import TableMetadata
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    computed_field,
)

from lomas_core.exceptions import InternalServerException
from lomas_core.models.constants import DatasetFileType
from lomas_core.models.utils import dataframe_to_dict
from lomas_server.constants import CSV_BOOLEAN_VALUES, CSV_NULL_VALUES


def to_polars_dtype(csvw_type: DataTypes) -> pl.DataType:
    """Convert a CSVW datatype to the polars dtype matching to_pandas_dtype.

    Args:
        csvw_type (DataTypes): CSVW (XML Schema) datatype of the column.

    Returns:
        pl.DataType: The polars dtype.
    """
    match XSD_GROUP_MAP[csvw_type]:
        case DataTypesGroups.INTEGER:
            return pl.Int64()
        case DataTypesGroups.FLOAT:
            return pl.Float64()
        case DataTypesGroups.BOOLEAN:
            return pl.Boolean()
        case DataTypesGroups.DATETIME:
            return pl.Datetime("ns")
        case DataTypesGroups.DURATION:
            return pl.Duration("ns")
        case _:
            return pl.String()


def int_from_float(col: pl.Expr) -> pl.Expr:
    """Cast floats to Int64 like pandas: fail on non whole values, do not truncate.

    Non whole values are replaced by NaN, which the strict cast refuses.
    The error then names NaN, not the private value.
    """
    whole = (col == col.round()).fill_null(True)
    return pl.when(whole).then(col).otherwise(float("nan")).cast(pl.Int64)


def int_from_csv(col: pl.Expr) -> pl.Expr:
    """Parse csv strings as Int64 like pandas.read_csv: accepts " 1 ", "1.0" and "1e3".

    "1.0" is common: pandas writes an integer column with missing values as
    floats, and csvw-eo still declares it integer since all values are whole.
    The polars csv parser refuses "1.0" for an Int64 column.
    """
    col = col.str.strip_chars()
    return pl.coalesce(col.cast(pl.Int64, strict=False), int_from_float(col.cast(pl.Float64)))


class DataConnector(BaseModel, ABC):
    """Overall access to sensitive data."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    metadata: TableMetadata

    df: Annotated[pd.DataFrame | None, Field(exclude=True), PlainSerializer(dataframe_to_dict)] = None

    @property
    def dtypes(self) -> dict[str, str]:
        return {
            col.name: to_pandas_dtype(col.datatype)
            for col in self.metadata.columns
            if XSD_GROUP_MAP[col.datatype] != DataTypesGroups.DATETIME
        }

    @property
    def polars_schema(self) -> dict[str, pl.DataType]:
        """Polars dtypes of the columns, from the metadata."""
        return {col.name: to_polars_dtype(col.datatype) for col in self.metadata.columns}

    @computed_field  # type: ignore[prop-decorator]
    @property
    def datetime_columns(self) -> list[str]:
        return [
            col.name
            for col in self.metadata.columns
            if XSD_GROUP_MAP[col.datatype] == DataTypesGroups.DATETIME
        ]

    @abstractmethod
    def get_pandas_df(self) -> pd.DataFrame:
        """Get the data in pandas dataframe format.

        Returns:
            pd.DataFrame: The pandas dataframe for this dataset.
        """

    @abstractmethod
    def get_polars_lf(self) -> pl.LazyFrame:
        """Get the data in polars lazyframe format.

        Returns:
            pl.LazyFrame: The polars lazyframe for this dataset.
        """

    @staticmethod
    def file_type_from_suffix(suffix: str) -> DatasetFileType:
        """Get the file type of a dataset from its file suffix.

        Args:
            suffix (str): The file suffix, e.g. ".csv".

        Raises:
            InternalServerException: If the file type is not supported.
                The dataset location is set by the admin, not by the user.

        Returns:
            DatasetFileType: The file type.
        """
        try:
            return DatasetFileType(suffix.lower())
        except ValueError as err:
            raise InternalServerException(
                f"File type {suffix!r} not supported, only {[t.value for t in DatasetFileType]}."
            ) from err

    def scan(
        self,
        source: str,
        file_type: DatasetFileType,
        location: str,
        storage_options: dict[str, str] | None = None,
    ) -> pl.LazyFrame:
        """Scan a csv or parquet file lazily, with the dtypes of the metadata.

        Only the schema is read here, so that missing files or wrong
        credentials fail now. The rows are read
        when the plan is executed: errors in the values (e.g. a cell that is not
        a number) are raised then, and contain the value.

        Args:
            source (str): Path or URL (http(s)://, s3://) of the file.
            file_type (DatasetFileType): File type, selects the reader.
            location (str): Human readable location, for error messages.
                Must not contain credentials.
            storage_options (dict[str, str] | None): Options for remote storage.

        Raises:
            InternalServerException: If the file cannot be read.

        Returns:
            pl.LazyFrame: The lazyframe of the dataset.
        """
        try:
            match file_type:
                case DatasetFileType.CSV:
                    schema = self.polars_schema
                    bool_cols = [name for name, dtype in schema.items() if dtype == pl.Boolean]
                    int_cols = [name for name, dtype in schema.items() if dtype == pl.Int64]
                    # schema_overrides, not schema: matched by name, not by position.
                    # Booleans and integers are read as strings, then parsed like
                    # pandas does: the polars csv parser is stricter.
                    # Datetimes are parsed by polars: ISO 8601, as csvw-eo expects.
                    lf = pl.scan_csv(
                        source,
                        schema_overrides=schema | dict.fromkeys(bool_cols + int_cols, pl.String()),
                        null_values=CSV_NULL_VALUES,
                        storage_options=storage_options,
                    ).with_columns(
                        *(
                            pl.col(name).replace_strict(CSV_BOOLEAN_VALUES, return_dtype=pl.Boolean)
                            for name in bool_cols
                        ),
                        *(int_from_csv(pl.col(name)) for name in int_cols),
                    )
                case DatasetFileType.PARQUET:
                    lf = pl.scan_parquet(source, storage_options=storage_options)
                    source_schema = lf.collect_schema()
                    # A float column cast to Int64 is truncated: check it is whole.
                    lf = lf.with_columns(
                        int_from_float(pl.col(name))
                        for name, dtype in self.polars_schema.items()
                        if dtype == pl.Int64 and name in source_schema and source_schema[name].is_float()
                    ).cast(self.polars_schema)
            lf.collect_schema()
        except Exception as err:
            raise InternalServerException(
                f"Error reading {file_type.name.lower()} at {location}: {err}"
            ) from err
        return lf

    def lazy_to_pandas(self) -> pd.DataFrame:
        """Load get_polars_lf() into a pandas dataframe with the dtypes of read_csv.

        Pandas and polars thus see the same values, checked the same way.

        Raises:
            InternalServerException: If the file cannot be read or a value is invalid.

        Returns:
            pd.DataFrame: The pandas dataframe of the dataset.
        """
        lf = self.get_polars_lf()
        try:
            df = lf.collect().to_pandas()
        except Exception as err:
            raise InternalServerException(f"Error reading dataset: {err}") from err
        return df.astype(self.dtypes)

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

from lomas_core.models.utils import dataframe_to_dict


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

    def get_polars_lf(self) -> pl.LazyFrame:
        """Get the data in polars lazyframe format.

        Returns:
            pl.LazyFrame: The polars lazyframe for this dataset.
        """
        return pl.from_pandas(self.get_pandas_df()).lazy()

from typing import Literal

import pandas as pd
import polars as pl

from lomas_server.data_connector.data_connector import DataConnector


class InMemoryConnector(DataConnector):
    """DataConnector for a dataset created from an in-memory pandas DataFrame."""

    type: Literal["InMemoryConnector"] = "InMemoryConnector"

    def get_pandas_df(self) -> pd.DataFrame:
        """Get the data in pandas dataframe format.

        Returns:
            pd.DataFrame: pandas dataframe of dataset (a copy)
        """
        assert self.df is not None
        # We use a copy here for safety.
        return self.df.copy()  # pylint: disable=no-member

    def get_polars_lf(self) -> pl.LazyFrame:
        """Get the data in polars lazyframe format.

        The data is already in memory (dummy datasets are generated in pandas), so it
        is converted, not scanned. No defensive copy as in get_pandas_df: the
        conversion already builds a new frame and leaves self.df untouched.

        Returns:
            pl.LazyFrame: The polars lazyframe for this dataset.
        """
        assert self.df is not None
        return pl.from_pandas(self.df).lazy()  # pylint: disable=no-member

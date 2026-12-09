import string
from enum import StrEnum

# Dummy dataset generation
RANDOM_STRINGS = list(string.ascii_lowercase + string.ascii_uppercase + string.digits)

# Data preprocessing
NUMERICAL_DTYPES = ["int16", "int32", "int64", "float16", "float32", "float64"]

# Csv parsing (polars), identical to pandas.read_csv with the metadata dtypes
# Strings read as null in csv files. Same list as the pandas.read_csv default
# (pandas._libs.parsers.STR_NA_VALUES), so that the pandas and polars readers agree.
CSV_NULL_VALUES = [
    "",
    "#N/A",
    "#N/A N/A",
    "#NA",
    "-1.#IND",
    "-1.#QNAN",
    "-NaN",
    "-nan",
    "1.#IND",
    "1.#QNAN",
    "<NA>",
    "N/A",
    "NA",
    "NULL",
    "NaN",
    "None",
    "n/a",
    "nan",
    "null",
]

# Strings read as booleans in csv files. Same as pandas "boolean" dtype
# (pandas.core.arrays.boolean.BooleanArray._TRUE_VALUES / _FALSE_VALUES).
# Polars alone only reads true/false.
CSV_BOOLEAN_VALUES = {
    **dict.fromkeys(["True", "TRUE", "true", "1", "1.0"], True),
    **dict.fromkeys(["False", "FALSE", "false", "0", "0.0"], False),
}


class OIDCClaims(StrEnum):
    """OIDC claim names, also used as claim names in JWT token."""

    USER_NAME = "name"
    USER_EMAIL = "email"


# DP Libraries
# -----------------------------------------------------------------------------

# Smartnoise sql
SSQL_STATS = ["count", "sum_int", "sum_large_int", "sum_float", "threshold"]
SSQL_MAX_ITERATION = 5


# OpenDP
class OpenDPMeasurement(StrEnum):
    """Type of divergence for opendp measurement.

    see https://docs.opendp.org/en/stable/api/python/opendp.measurements.html
    """

    ZERO_CONCENTRATED_DIVERGENCE = "ZeroConcentratedDivergence"
    APPROX_ZERO_CONCENTRATED_DIVERGENCE = "Approximate(ZeroConcentratedDivergence)"
    APPROX_MAX_DIVERGENCE = "Approximate(MaxDivergence)"
    MAX_DIVERGENCE = "MaxDivergence"

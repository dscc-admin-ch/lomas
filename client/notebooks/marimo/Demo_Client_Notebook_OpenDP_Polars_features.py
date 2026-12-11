# /// script
# dependencies = ["lomas-client"]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App()


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Using OpenDP Polars: Features
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This notebook showcases how researcher could use the Secure Data Disclosure system. It explains the different functionnalities provided by the `lomas_client` library to interact with the secure server.

    The secure data are never visible by researchers. They can only access to differentially private responses via queries to the server.

    Each user has access to one or multiple projects and for each dataset has a limited budget with $\epsilon$ and $\delta$ values.
    """)


@app.cell
def _():
    from rich.jupyter import print

    # magic command not supported in marimo; please file an issue to add support
    # %load_ext rich
    return (print,)


@app.cell
def _(mo):
    mo.image(mo.notebook_dir() / "../images/image_demo_client.png", width=800)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    We will use a synthetic dataset about COVID to demonstrate the how to use the library `lomas_client` with polars queries.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 1: Install the library

    It can be installed via the pip command:
    """)


@app.cell
def _():
    import opendp.prelude as dp

    try:
        from lomas_client import Client
    except ModuleNotFoundError:
        pass  # packages added via marimo's package management: lomas_client !pip install lomas_client
    return Client, dp


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 2: Initialise the client

    Once the library is installed, a Client object must be created. It is responsible for sending sending requests to the server and processing responses in the local environment. It enables a seamless interaction with the server.

    The client needs a few parameters to be created. Usually, these would be set in the environment by the system administrator and be transparent to lomas users. In this instance, the following code snippet sets a few of these parameters that are specific to this notebook.
    """)


@app.cell
def _():
    # The following would usually be set in the environment by a system administrator
    # and be tranparent to lomas users.
    # Uncomment them if you are running against a Kubernetes deployment.
    # They have already been set for you if you are running locally within a devenv or the Jupyter lab set up by Docker compose.

    import os
    # os.environ["LOMAS_CLIENT_APP_URL"] = "https://lomas.example.com:443"
    # os.environ["LOMAS_CLIENT_OIDC_DISCOVERY_URL"] = "https://dex.example.com:443/.well-known/openid-configuration"
    # os.environ["LOMAS_CLIENT_TELEMETRY__ENABLED"] = "false"
    # os.environ["LOMAS_CLIENT_TELEMETRY__COLLECTOR_ENDPOINT"] = "http://otel.example.com:445"
    # os.environ["LOMAS_CLIENT_TELEMETRY__COLLECTOR_INSECURE"] = "true"
    # os.environ["LOMAS_CLIENT_TELEMETRY__SERVICE_ID"] = "my-app-client"
    # os.environ["LOMAS_CLIENT_REALM"] = "lomas"

    # We set these ones because they are specific to this notebook.

    os.environ["LOMAS_CLIENT_USER_NAME"] = "mr.corona@example.com"
    os.environ["LOMAS_CLIENT_USER_PASSWORD"] = "mr.corona"
    os.environ["LOMAS_CLIENT_DATASET_NAME"] = "COVID_SYNTHETIC"

    # Note that all client settings can also be passed as keyword arguments to the Client constructor.
    # eg. client = Client(user_name = "Mr.corona") takes precedence over setting the "LOMAS_CLIENT_USER_NAME"
    # environment variable.


@app.cell
def _(Client):
    client = Client()
    return (client,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 3: Metadata and dummy dataset
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Getting dataset metadata

    The user has never seen the data and as a first step to understand what is available to her, she would like to check the metadata of the dataset. Therefore, she just needs to call the `get_dataset_metadata()` function of the client. As this is public information, this does not cost any budget.

    This function returns metadata information in a format based on [SmartnoiseSQL dictionary format](https://docs.smartnoise.org/sql/metadata.html#dictionary-format), where among other, there is information about all the available columns, their type, bound values (see Smartnoise page for more details). Any metadata is required for Smartnoise-SQL is also required here and additional information such that the different categories in a string type column column can be added.
    """)


@app.cell
def _(client):
    covid_metadata = client.get_dataset_metadata()
    covid_metadata


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Get a dummy dataset

    Now, that she has seen and understood the metadata, she wants to get an even better understanding of the dataset (but is still not able to see it). A solution to have an idea of what the dataset looks like it to create a dummy dataset.

    Based on the public metadata of the dataset, a random dataframe can be created created. By default, there will be 100 rows and the seed is set to 42 to ensure reproducibility, but these 2 variables can be changed to obtain different dummy datasets.
    Getting a dummy dataset does not affect the budget as there is no differential privacy here. It is not a synthetic dataset and all that could be learn here is already present in the public metadata (it is created randomly on the fly based on the metadata).

    Dr. FSO first create a dummy dataset with 200 rows and chooses a seed of 0.
    """)


@app.cell
def _():
    NB_ROWS = 200
    SEED = 0
    return NB_ROWS, SEED


@app.cell
def _(NB_ROWS, SEED, client, print):
    dummy_lf = client.get_dummy_dataset(nb_rows=NB_ROWS, seed=SEED, lazy=True)
    print(dummy_lf.collect())
    return (dummy_lf,)


@app.cell
def _(NB_ROWS, SEED, client):
    test = client.get_dummy_dataset(nb_rows=NB_ROWS, seed=SEED)
    test.dtypes


@app.cell
def _(client):
    context = client.get_context(epsilon=1.0)
    context
    return (context,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 4: Prepare the pipeline
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    It is necessary to prepare the pipeline before sending the query to the client.
    """)


@app.cell
def _():
    import polars as pl

    pl.__name__, pl.__version__
    return (pl,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    * basic computations (mean, sum, etc.)

    * basic on dates

    * group by / agg

    * with_columns (row-wise)

    * join

    * drop

    * filter / select

    * sort
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### basic computation

    a. Dataframe length
    """)


@app.cell
def _(context, dp):
    plan = context.query().select(dp.len())
    plan.release().collect()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    b. sum
    """)


@app.cell
def _(client):
    context_1 = client.get_context(epsilon=1.0)
    return (context_1,)


@app.cell
def _(client):
    temporal_min, temporal_max = client.get_column_bounds("temporal")
    temporal_min, temporal_max
    return temporal_max, temporal_min


@app.cell
def _(context_1, pl, temporal_max, temporal_min):
    plan_1 = context_1.query().select(pl.col("temporal").dp.sum(bounds=(temporal_min, temporal_max)))
    # result on dummy dataset with dp
    plan_1.release().collect()
    return (plan_1,)


@app.cell
def _(dummy_lf, pl):
    # result on dummy dataset without dp
    dummy_lf.select(pl.col("temporal").sum()).collect()


@app.cell
def _(client, plan_1, print):
    _res = client.opendp.query(plan_1, epsilon=1.0)
    print(_res.result.value)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Aggregation
    """)


@app.cell
def _(client):
    context_2 = client.get_context(epsilon=1.0, delta=1e-06)
    return (context_2,)


@app.cell
def _(context_2, pl):
    # Count the number of death per sex and age_group
    plan_2 = (
        context_2.query().group_by(["sex", "agegroup"]).agg([pl.col("death").cast(int).dp.sum(bounds=(0, 1))])
    )
    result = plan_2.release().collect()
    result.sort("death", descending=True)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### `with_columns`
    """)


@app.cell
def _(client):
    context_3 = client.get_context(epsilon=1.0, delta=1e-06)
    return (context_3,)


@app.cell
def _(context_3, pl):
    breaks = [13, 26, 39]
    labels = pl.Series("quarter", list(range(len(breaks) + 1)), dtype=pl.UInt32)
    plan_3 = (
        context_3.query()
        .with_columns(pl.col.temporal.cut(breaks=breaks, left_closed=True).to_physical().alias("quarter"))
        .group_by(pl.col.quarter)
        .agg([pl.col("death").cast(int).dp.sum(bounds=(0, 1))])
        .with_keys(pl.LazyFrame([labels]))
    )
    release = plan_3.release()
    return plan_3, release


@app.cell
def _(release):
    release.collect().sort("quarter")


@app.cell
def _(client, plan_3):
    _res = client.opendp.query(plan_3, epsilon=1.0, delta=1e-06)
    _res.result.value.sort("quarter")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Datetime
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    a. Group by `year`
    """)


@app.cell
def _(client):
    context_4 = client.get_context(epsilon=1.0, delta=1e-06)
    return (context_4,)


@app.cell
def _(context_4, dp, pl):
    # Group by year and count the number of rows per year
    plan_4 = (
        context_4.query()
        .with_columns(YEAR=pl.col.date.dt.year(), MONTH=pl.col.date.dt.month())
        .group_by("YEAR")
        .agg(dp.len())
    )
    return (plan_4,)


@app.cell
def _(plan_4):
    # Check plan works on local dummy dataset
    plan_4.release().collect()


@app.cell
def _(client, plan_4, print):
    _res = client.opendp.query(plan_4, epsilon=1.0, delta=1e-06)
    print(_res.result.value)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    b. Group by "month"
    """)


@app.cell
def _(client, dp, pl, print):
    context_5 = client.get_context(epsilon=1.0, delta=1e-06)
    plan_5 = (
        context_5.query()
        .with_columns(YEAR=pl.col.date.dt.year(), MONTH=pl.col.date.dt.month())
        .group_by("MONTH")
        .agg(dp.len())
    )
    _res = client.opendp.query(plan_5, epsilon=1.0, delta=1e-06)
    print(_res.result.value.sort("MONTH"))


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### `filter`
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    a. basic filter
    """)


@app.cell
def _(client):
    context_6 = client.get_context(epsilon=1.0, delta=1e-06)
    return (context_6,)


@app.cell
def _(context_6, pl):
    plan_6 = (
        context_6.query()
        .filter(pl.col.sex == "female")
        .filter(pl.col("temporal") >= 26)
        .select(pl.col.death.cast(int).dp.sum(bounds=(0, 1)))
    )
    release_1 = plan_6.release()
    return plan_6, release_1


@app.cell
def _(release_1):
    # dummy result with dp
    release_1.collect()


@app.cell
def _(dummy_lf, pl):
    # dummy result without dp

    (
        dummy_lf.filter(pl.col.sex == "female").filter(pl.col("temporal") >= 26).select(pl.col.death.sum())
    ).collect()


@app.cell
def _(client, plan_6):
    _res = client.opendp.query(plan_6, epsilon=1.0, delta=1e-06)
    _res.result.value


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    2. `n_unique`
    """)


@app.cell
def _(client):
    context_7 = client.get_context(epsilon=1.0, delta=1e-06)
    return (context_7,)


@app.cell
def _(context_7, pl):
    plan_7 = context_7.query().select(pl.col.id.dp.n_unique())
    plan_7.release().collect().item()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### `join`
    """)


@app.cell
def _(client):
    context_8 = client.get_context(epsilon=1.0, delta=1e-06)
    return (context_8,)


@app.cell
def _(pl):
    breaks_1 = [13, 26, 39]
    labels_1 = pl.LazyFrame(pl.Series("quarter", list(range(len(breaks_1) + 1)), dtype=pl.UInt32))
    return breaks_1, labels_1


@app.cell
def _(breaks_1, context_8, labels_1, pl):
    plan_8 = (
        context_8.query()
        .with_columns(pl.col.temporal.cut(breaks=breaks_1, left_closed=True).to_physical().alias("quarter"))
        .group_by(pl.col.quarter)
        .agg([pl.col("death").cast(int).dp.sum(bounds=(0, 1))])
        .join(labels_1, how="right", on="quarter")
    )
    collect = plan_8.release().collect()
    return collect, plan_8


@app.cell
def _(collect):
    collect.sort("quarter")


@app.cell
def _(client, plan_8):
    _res = client.opendp.query(plan_8, epsilon=1.0, delta=1e-06)
    _res.result.value.sort("quarter")


if __name__ == "__main__":
    app.run()

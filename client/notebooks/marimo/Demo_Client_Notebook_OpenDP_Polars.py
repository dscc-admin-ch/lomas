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
    # Using OpenDP Polars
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
    We will use the Synthetic Swiss Income Dataset to demonstrate the how to use the library `lomas_client` with polars queries.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 1: Install the library

    It can be installed via the pip command:
    """)


@app.cell
def _():
    import numpy as np
    import opendp.prelude as dp

    try:
        from lomas_client import Client
    except ModuleNotFoundError:
        pass  # packages added via marimo's package management: lomas_client !pip install lomas_client
    return Client, dp, np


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

    os.environ["LOMAS_CLIENT_USER_NAME"] = "dr.fso@example.com"
    os.environ["LOMAS_CLIENT_USER_PASSWORD"] = "dr.fso"
    os.environ["LOMAS_CLIENT_DATASET_NAME"] = "FSO_INCOME_SYNTHETIC"

    # Note that all client settings can also be passed as keyword arguments to the Client constructor.
    # eg. client = Client(user_name = "Dr.fso") takes precedence over setting the "LOMAS_CLIENT_USER_NAME"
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

    Dr. FSO has never seen the data and as a first step to understand what is available to her, she would like to check the metadata of the dataset. Therefore, she just needs to call the `get_dataset_metadata()` function of the client. As this is public information, this does not cost any budget.

    This function returns metadata information in a format based on [SmartnoiseSQL dictionary format](https://docs.smartnoise.org/sql/metadata.html#dictionary-format), where among other, there is information about all the available columns, their type, bound values (see Smartnoise page for more details). Any metadata is required for Smartnoise-SQL is also required here and additional information such that the different categories in a string type column column can be added.
    """)


@app.cell
def _(client):
    income_metadata = client.get_dataset_metadata()
    income_metadata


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
    ### a. mean
    """)


@app.cell
def _(client):
    # Income bounds
    income_meta = client.get_column_metadata("income")
    income_lower_bound, income_upper_bound = income_meta["minimum"], income_meta["maximum"]
    return income_lower_bound, income_upper_bound


@app.cell
def _(client):
    # Get a context
    context = client.get_context(epsilon=1.0)
    return (context,)


@app.cell
def _(context, dp, income_lower_bound, income_upper_bound, pl, print):
    plan = context.query().select(
        pl.col("income").dp.mean(bounds=(income_lower_bound, income_upper_bound)), dp.len()
    )
    print(plan.explain(optimized=True))
    return (plan,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **You can first visualize with polars**
    """)


@app.cell
def _(dummy_lf, pl):
    # same query written only with polars on the local dummy lazyframe
    plan_polars = (dummy_lf.select(pl.col("income").mean(), pl.len())).collect()
    plan_polars


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **You can also directly try your plan with your local context**
    """)


@app.cell
def _(plan):
    result_dummy_dp = plan.release().collect()
    result_dummy_dp


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 5: Send the queries
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### a. Dummy queries
    """)


@app.cell
def _(NB_ROWS, SEED, client, plan, print):
    _res = client.opendp.query(plan, dummy=True, nb_rows=NB_ROWS, seed=SEED, epsilon=1.0)
    print(_res.result.value)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    By default, the client will use a laplace mechanism. Note that Dr. FSO can also use a Gaussian mechanism if wanted.
    """)


@app.cell
def _(NB_ROWS, SEED, client, plan, print):
    # Specifying rho would tell opendp to use the Gaussian mechanism
    _res = client.opendp.query(plan, rho=0.5, delta=1e-06, dummy=True, nb_rows=NB_ROWS, seed=SEED)
    print(_res.result.value)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### b. budget estimation
    """)


@app.cell
def _(client, plan):
    _res = client.opendp.cost(plan, epsilon=1.0)
    _res


@app.cell
def _(client, plan):
    _res = client.opendp.cost(plan, rho=0.5, delta=1e-06, approx_zcdp=True)
    _res


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### c. Actual queries
    """)


@app.cell
def _(client, plan, print):
    _res = client.opendp.query(plan, epsilon=1.0)
    print(_res.result.value)


@app.cell
def _(client, plan, print):
    _res = client.opendp.query(plan, rho=0.5, delta=0.001)
    print(_res.result.value)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Group_by examples
    """)


@app.cell
def _(client, income_lower_bound, income_upper_bound, pl):
    context_1 = client.get_context(epsilon=1.0)
    # Grouped by "sex"
    plan_1 = (
        context_1.query()
        .group_by("sex")
        .agg([pl.col("income").dp.mean(bounds=(income_lower_bound, income_upper_bound))])
    )
    return context_1, plan_1


@app.cell
def _(client, plan_1, print):
    _res = client.opendp.query(plan_1, dummy=True, epsilon=1.0)
    print(_res.result.value)


@app.cell
def _(context_1, income_lower_bound, income_upper_bound, pl):
    plan_2 = (
        context_1.query()
        .group_by(["sex", "region"])
        .agg([pl.col("income").dp.mean(bounds=(income_lower_bound, income_upper_bound))])
    )
    return (plan_2,)


@app.cell
def _(client, plan_2, print):
    _res = client.opendp.query(plan_2, dummy=True, epsilon=1.0, delta=0.001)
    print(_res.result.value)


@app.cell
def _(client, plan_2, print):
    _res = client.opendp.cost(plan_2, rho=0.5, delta=1e-06)
    print(_res)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Quantile examples
    """)


@app.cell
def _():
    candidates = list(range(1_000, 100_000, 1000))
    return (candidates,)


@app.cell
def _(candidates, context_1, pl):
    plan_3 = context_1.query().select(pl.col("income").dp.quantile(alpha=0.75, candidates=candidates))
    return (plan_3,)


@app.cell
def _(client, plan_3, print):
    _res = client.opendp.query(plan_3, epsilon=1.0)
    print(_res.result.value)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Quantile with group_by
    """)


@app.cell
def _(candidates, context_1, pl):
    plan_4 = (
        context_1.query()
        .group_by("sex")
        .agg([pl.col("income").dp.quantile(alpha=0.25, candidates=candidates)])
    )
    return (plan_4,)


@app.cell
def _(client, plan_4, print):
    _res = client.opendp.query(plan_4, epsilon=1.0)
    print(_res.result.value)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Quantile with group_by on mulitple columns
    """)


@app.cell
def _(candidates, context_1, pl):
    plan_5 = (
        context_1.query()
        .group_by(["sex", "region"])
        .agg([pl.col("income").dp.quantile(alpha=0.75, candidates=candidates)])
    )
    return (plan_5,)


@app.cell
def _(client, plan_5, print):
    _res = client.opendp.query(plan_5, epsilon=1.0)
    print(_res.result.value)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Income distribution for partitions of the population:
    #### Prepare the pipeline
    """)


@app.cell
def _():
    import matplotlib.pyplot as plt
    import pandas as pd
    import seaborn as sns

    return pd, plt, sns


@app.cell
def _():
    # Partitions
    PARTITIONS = ["sex", "region"]
    # Prepare a list of candidates
    candidates_1 = [x * 250.0 for x in range(8, 52)]
    return PARTITIONS, candidates_1


@app.cell
def _(candidates_1, context_1, pl):
    def make_quantile_pipeline(quantile):
        return (
            context_1.query()
            .group_by(["sex", "region"])
            .agg([pl.col("income").dp.quantile(alpha=quantile, candidates=candidates_1)])
        )  # Create expression

    return (make_quantile_pipeline,)


@app.cell
def _(make_quantile_pipeline):
    q25 = make_quantile_pipeline(0.25)
    q50 = make_quantile_pipeline(0.5)
    q75 = make_quantile_pipeline(0.75)
    return q25, q50, q75


@app.cell
def _(client, q25, q50, q75):
    r25 = client.opendp.query(q25, epsilon=1)
    r50 = client.opendp.query(q50, epsilon=1)
    r75 = client.opendp.query(q75, epsilon=1)
    return r25, r50, r75


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Let us put together the results and show them in a table. Notice that the output is a polars dataframe, we thus need to transform it to a pandas DataFrame if we want to work with pandas.
    """)


@app.cell
def _(r25, r50, r75):
    r25_1 = r25.result.value.to_pandas()
    r50_1 = r50.result.value.to_pandas()
    r75_1 = r75.result.value.to_pandas()
    return r25_1, r50_1, r75_1


@app.cell
def _(PARTITIONS, pd, r25_1, r50_1, r75_1):
    results = pd.merge(r25_1, r50_1, on=PARTITIONS, suffixes=("_25", "_50"))
    results = pd.merge(results, r75_1, on=PARTITIONS)
    results.sort_values(by=["region", "sex"]).head()
    return (results,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Visualise results
    """)


@app.cell
def _(np, results):
    def quantile_data(q1, q2, q3):
        return np.concatenate((np.random.uniform(q1, q2, size=50), np.random.uniform(q2, q3, size=50)))

    results["data"] = results.apply(
        lambda row: quantile_data(row["income_25"], row["income_50"], row["income"]), axis=1
    )
    results["sex"] = results["sex"].replace({0: "woman", 1: "man"})
    results["region"] = results["region"].replace(
        {
            1: "Lemanique",
            2: "Mittleland",
            3: "North-West",
            4: "Zürich",
            5: "Oriental",
            6: "Central",
            7: "Ticino",
        }
    )
    results_1 = results.explode("data", ignore_index=True)
    return (results_1,)


@app.cell
def _(plt, results_1, sns):
    plt.figure(figsize=(10, 6))
    sns.boxplot(x="region", y="data", hue="sex", data=results_1, palette="Set1", width=0.5)
    plt.xticks(fontsize=12)
    plt.yticks(fontsize=12)
    plt.xlabel("Regions", fontsize=15)
    plt.ylabel("Income per month (in CHF)", fontsize=15)
    plt.title("Income per partition of the population", fontsize=16)
    plt.show()


if __name__ == "__main__":
    app.run()

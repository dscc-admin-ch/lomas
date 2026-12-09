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
    # Using Smartnoise-SQL
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This notebook showcases how researcher could use lomas platform with Smartnoise-SQL. It explains the different functionnalities provided by the `lomas-client` client library to interact with lomas server.

    The secure data are never visible by researchers. They can only access to differentially private responses via queries to the server.

    Each user has access to one or multiple projects and for each dataset has a limited budget $\epsilon$, $\delta$.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    In this notebook the researcher is a penguin researcher named Dr. Antarctica. She aims to do a grounbdbreaking research on various penguins data.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 1: Install the library
    To interact with the secure server on which the data is stored, Dr.Antartica first needs to install the library `lomas-client` on her local developping environment.

    It can be installed via the pip command:
    """)


@app.cell
def _():
    # magic command not supported in marimo; please file an issue to add support
    # %reload_ext rich
    import numpy as np
    from csvw_eo.csvw_to_smartnoise_sql import csvw_to_smartnoise_sql
    from rich.jupyter import print

    try:
        from lomas_client import Client
    except ModuleNotFoundError:
        pass  # packages added via marimo's package management: lomas_client !pip install lomas_client
    return Client, csvw_to_smartnoise_sql, np, print


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 2: Initialise the client

    Once the library is installed, a Client object must be created. It is responsible for sending sending requests to the server and processing responses in the local environment. It enables a seamless interaction with the server.

    The client needs a few parameters to be created. Usually, these would be set in the environment by the system administrator (queen Icebergina) and be transparent to lomas users. In this instance, the following code snippet sets a few of these parameters that are specific to this notebook.

    She will only be able to query on the real dataset if the administrator has previously made her an account in the database, given her access to the PENGUIN dataset and has given her some $\epsilon$, $\delta$ privacy loss budget.
    """)


@app.cell
def _():
    # The following would usually be set in the environment by a system administrator
    # and be tranparent to lomas users.
    # Uncomment them if you are running against a Kubernetes deployment.
    # They have already been set for you if you are running locally within a devenv or the Jupyter lab set up by Docker compose.

    import os
    # os.environ["LOMAS_CLIENT_APP_URL"] = "https://lomas-demo.lab.sspcloud.fr:443"
    # os.environ["LOMAS_CLIENT_OIDC_DISCOVERY_URL"] = "https://lomas-demo-dex.lab.sspcloud.fr:443/.well-known/openid-configuration"
    # os.environ["LOMAS_CLIENT_APP_URL"] = "https://lomas.example.com:443"
    # os.environ["LOMAS_CLIENT_OIDC_DISCOVERY_URL"] = "https://dex.example.com:443/.well-known/openid-configuration"
    # os.environ["LOMAS_CLIENT_TELEMETRY__ENABLED"] = "false"
    # os.environ["LOMAS_CLIENT_TELEMETRY__COLLECTOR_ENDPOINT"] = "http://otel.example.com:445"
    # os.environ["LOMAS_CLIENT_TELEMETRY__COLLECTOR_INSECURE"] = "true"
    # os.environ["LOMAS_CLIENT_TELEMETRY__SERVICE_ID"] = "my-app-client"
    # os.environ["LOMAS_CLIENT_REALM"] = "lomas"

    # We set these ones because they are specific to this notebook.

    os.environ["LOMAS_CLIENT_USER_NAME"] = "dr.antartica@example.com"
    os.environ["LOMAS_CLIENT_USER_PASSWORD"] = "dr.antartica"
    os.environ["LOMAS_CLIENT_DATASET_NAME"] = "PENGUIN"

    # Note that all client settings can also be passed as keyword arguments to the Client constructor.
    # eg. client = Client(user_name = "Dr.Antartica") takes precedence over setting the "LOMAS_CLIENT_USER_NAME"
    # environment variable.


@app.cell
def _(Client):
    client = Client()
    return (client,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    And that's it for the preparation. She is now ready to use the various functionnalities offered by `lomas-client`.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 3: Getting dataset metadata
    """)


@app.cell
def _(client):
    metadata = client.get_dataset_metadata()
    metadata
    return (metadata,)


@app.cell
def _(metadata, print):
    nb_penguin = metadata["publicLength"]
    print(f"Number of penguins: {nb_penguin}.")
    return (nb_penguin,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 4: Average bill length with Smartnoise-SQL
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Query dummy dataset

    Now that she has an idea of what the data looks like, she wants to start querying the real dataset to for her research. However, before this, other tools are at her disposal to reduce potential error risks and avoid spending budget on irrelevant queries. Of course, this does not have any impact on the budget.

    It is possible to specify the flag `dummy=True` in the various queries to perform the query on the dummy dataset instead of the real dataset and ensure that the queries are doing what is expected of them.
    """)


@app.cell
def _():
    # Average bill length in mm
    QUERY = "SELECT AVG(bill_length_mm) AS avg_bill_length_mm FROM df"
    return (QUERY,)


@app.cell
def _():
    EPSILON = 0.5
    DELTA = 1e-5
    return DELTA, EPSILON


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    # On the remote server dummy dataframe
    dummy_res = client.smartnoise_sql.query(
        query=QUERY,
        epsilon=EPSILON,
        delta=DELTA,
        dummy=True,
    )
    return (dummy_res,)


@app.cell
def _(dummy_res, np):
    _avg_bl_dummy = np.round(dummy_res.result.df["avg_bill_length_mm"][0], 2)
    f"Average bill length on dummy: {_avg_bl_dummy}mm."


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Estimate cost of a query
    Dr. Antartica checks the budget that computing the average bill length will really cost her if she asks the query with an `epsilon` and a `delta`.
    """)


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    cost = client.smartnoise_sql.cost(
        query=QUERY,
        epsilon=EPSILON,
        delta=DELTA,
    )
    return (cost,)


@app.cell
def _(cost):
    f"This query would actually cost her {cost.epsilon} epsilon and {cost.delta} delta."


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This is actually twice as much as what she initially put in. In the background, Smartnoise-SQL decomposes the DP query in multiple other queries and the budget given as input is spent on each of these sub-queries. Here for the average, we need a sum divided by a count, hence `EPSILON` is spent once for the sum and then once more for the count. (see NOTE below for tips and explanation).
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Overide DP mechanism
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She wants to use another DP-mechanism for this query. She can change it via the `mechanism` argument. See Smartnoise-SQL documentation [here for overriding mechanisms](https://docs.smartnoise.org/sql/advanced.html#overriding-mechanisms).
    """)


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    # On the remote server dummy dataframe
    dummy_res_1 = client.smartnoise_sql.query(
        query=QUERY,
        epsilon=EPSILON,
        delta=DELTA,
        mechanisms={"count": "gaussian", "sum_float": "laplace"},
        dummy=True,
    )
    return (dummy_res_1,)


@app.cell
def _(dummy_res_1, np):
    _avg_bl_dummy = np.round(dummy_res_1.result.df["avg_bill_length_mm"][0], 2)
    f"Average bill length on dummy: {_avg_bl_dummy}mm."


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    cost_1 = client.smartnoise_sql.cost(
        query=QUERY, epsilon=EPSILON, delta=DELTA, mechanisms={"count": "gaussian", "sum_float": "laplace"}
    )
    cost_1


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Query real dataset
    Dr. Antartica is ready to query the real dataset and get a differentially private response for the average bill length. The `dummy` flag is False by default, so setting it is optional. She uses the values of `epsilon` and `delta` that she selected just before.

    Careful: This command DOES spend the budget of the user and the remaining budget is updated for every query.
    """)


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    avg_bill_length_response = client.smartnoise_sql.query(
        query=QUERY,
        epsilon=EPSILON,
        delta=DELTA,
        mechanisms={"count": "gaussian", "sum_float": "laplace"},
        dummy=False,
    )
    return (avg_bill_length_response,)


@app.cell
def _(avg_bill_length_response, np, print):
    avg_bill_length = avg_bill_length_response.result.df["avg_bill_length_mm"].iloc[0]
    print(f"Average bill length on private data: {np.round(avg_bill_length, 2)}mm.")
    return (avg_bill_length,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    After each query on the real dataset, the budget informations are also returned to the researcher. It is possible possible to check the remaining budget again afterwards:
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Postprocess
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    It is also possible to use the 'postprocess' argument from Smartnoise-SQL [see its documentation here](https://docs.smartnoise.org/sql/advanced.html#postprocess) by specifying it in the query.
    """)


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    dummy_res_2 = client.smartnoise_sql.query(
        query=QUERY, epsilon=EPSILON, delta=DELTA, postprocess=True, dummy=True
    )
    dummy_res_2


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    dummy_res_3 = client.smartnoise_sql.query(
        query=QUERY, epsilon=EPSILON, delta=DELTA, postprocess=False, dummy=True
    )
    dummy_res_3


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 4: Penguin statistics
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Confidence intervals for flipper length over the whole population
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She is first interested to have a better idea of the distribution of bill length of all species. She already has the number of penguins (=number of rows as `max_ids=1`) from the metadata and the average bill length from step 3, so she just needs to compute the standard deviation. As it is just an exploration step, she uses very little budget values.
    """)


@app.cell
def _():
    QUERY_1 = "SELECT STD(bill_length_mm) AS std_bill_length_mm FROM df"
    return (QUERY_1,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She again first verifies that her query works on the dummy dataset:
    """)


@app.cell
def _(QUERY_1, client):
    dummy_res_4 = client.smartnoise_sql.query(query=QUERY_1, epsilon=0.5, delta=1e-05, dummy=True)
    return (dummy_res_4,)


@app.cell
def _(dummy_res_4, np):
    dummy_std = np.round(dummy_res_4.result.df["std_bill_length_mm"].iloc[0], 2)
    f"The dummy standard variation is {dummy_std}."


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The syntax of the query works, now she checks the budget:
    """)


@app.cell
def _(QUERY_1, client):
    cost_2 = client.smartnoise_sql.cost(query=QUERY_1, epsilon=0.5, delta=1e-05)
    return (cost_2,)


@app.cell
def _(cost_2):
    f"This query would actually cost her {cost_2.epsilon} epsilon and {cost_2.delta} delta."


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This time it is three times the budget because the standard deviation needs the average, then a difference and a count again.
    """)


@app.cell
def _(QUERY_1, client):
    response = client.smartnoise_sql.query(query=QUERY_1, epsilon=0.5, delta=1e-05)
    return (response,)


@app.cell
def _(np, print, response):
    std_bill_length = response.result.df["std_bill_length_mm"].iloc[0]
    print(f"Standard deviation of bill length: {np.round(std_bill_length, 2)}.")
    return (std_bill_length,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She can now do all the postprocessing that she wants with the returned data without increasing the privacy risk.
    """)


@app.cell
def _(nb_penguin, np, print, std_bill_length):
    # Get standard error
    standard_error = std_bill_length / np.sqrt(nb_penguin)
    print(f"Standard error of bill length: {np.round(standard_error, 2)}.")
    return (standard_error,)


@app.cell
def _(avg_bill_length, np, print, standard_error):
    # Compute the 95% confidence interval
    _ZSCORE = 1.96
    lower_bound, upper_bound = (
        avg_bill_length - _ZSCORE * standard_error,
        avg_bill_length + _ZSCORE * standard_error,
    )
    print(
        f"The 95% confidence interval of the bill length of all penguins is [{np.round(lower_bound, 2)}, {np.round(upper_bound, 2)}]."
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Note on budget with Smartnoise-SQL (Advanced)
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    All of these queries will cost the same budget in Smartnoise-SQL. The reason is that the smartnoise-sql translates the input query in sub queries, finds the answer for each sub query for the budget in input and then assembles the results. For the first 'standard deviation' query, it requires a count, an average, and only then the computation for the standard deviation. Hence, to save budget it is better to make a general query directly and retrieve all the 'sub-answers'.
    """)


@app.cell
def _():
    epsilon = 1.0
    delta = 1e-5
    return delta, epsilon


@app.cell
def _(client, delta, epsilon):
    QUERY_2 = "SELECT STD(bill_length_mm) AS std_bill_length_mm FROM df"
    cost_3 = client.smartnoise_sql.cost(query=QUERY_2, epsilon=epsilon, delta=delta)
    cost_3


@app.cell
def _(client, delta, epsilon):
    QUERY_3 = "SELECT AVG(bill_length_mm) AS avg_bl, STD(bill_length_mm) as std_bl FROM df"
    cost_4 = client.smartnoise_sql.cost(query=QUERY_3, epsilon=epsilon, delta=delta)
    cost_4


@app.cell
def _(client, delta, epsilon):
    QUERY_4 = "SELECT COUNT(bill_length_mm) AS count_bl, AVG(bill_length_mm) AS avg_bl, STD(bill_length_mm) as std_bl FROM df"
    cost_5 = client.smartnoise_sql.cost(query=QUERY_4, epsilon=epsilon, delta=delta)
    cost_5


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A way to know the sub-queries of a query is to use the following Smartnoise-SQL code:
    """)


@app.cell
def _(csvw_to_smartnoise_sql, metadata):
    # Convert metadata to Smartnoise-SQL compliant metadata
    snsql_metadata = csvw_to_smartnoise_sql(metadata)
    snsql_metadata
    return (snsql_metadata,)


@app.cell
def _():
    # Write the query to inspect
    # QUERY = "SELECT COUNT(*) as nb_row FROM df"
    QUERY_5 = "SELECT STD(bill_length_mm) as std_bl FROM df"
    return (QUERY_5,)


@app.cell
def _(QUERY_5, snsql_metadata):
    from snsql.sql.private_rewriter import Rewriter

    rewriter = Rewriter(snsql_metadata)
    rewriter.options.row_privacy = snsql_metadata[""][""]["df"]["row_privacy"]
    rewriter.options.max_contrib = snsql_metadata[""][""]["df"]["max_ids"]
    dp_query = rewriter.query(QUERY_5)
    dp_query
    return (dp_query,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The original dp query is represented as one query:
    """)


@app.cell
def _(dp_query):
    dp_query._named_symbols


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    But has 4 named symbols inside: 2 alias for the 2 SQL subqueries
    - 'keycount' for 'count_bill_length_mm',
    - 'sum_alias_0xxxx' for 'sum_bill_length_mm'
    """)


@app.cell
def _(dp_query):
    subquery = dp_query.source.relations[0].primary.query
    syms = subquery._named_symbols
    syms


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This last query with `group_by` will cost the same because `max_ids=1` (a penguin appears in the dataset at most once) and so the `group_by` is applied on different partitions of the population.
    """)


@app.cell
def _(client, delta, epsilon):
    QUERY_6 = "SELECT COUNT(bill_length_mm) AS count_bl, AVG(bill_length_mm) AS avg_bl, STD(bill_length_mm) as std_bl FROM df GROUP BY species"
    cost_6 = client.smartnoise_sql.cost(query=QUERY_6, epsilon=epsilon, delta=delta)
    cost_6


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    NOTE: in the current code of Smartnoise-SQL, there is no odometer. Meaning all queries are independant. If someone first queries the private dataset for a count, then a second time for the average and then for the standard deviation then the total cost will be added: 3 count + 2 average + 1 std. That's why it is better to do everything in one query.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Hypothesis testing
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    So, Dr. Antartica has now the opportunity to study the various penguins dimensions and will do an hypotheses testing analysis to discover if flipper length differ between the penguins species.

    She will do a two-tailed two-sample $t$ test.

    - The null hypothese $H_0$ is flipper length does not differ between species.
    - The alternative hypothesis $H_a$ is flipper length does differ between species.

    She set the level of significance at 0.05.
    """)


@app.cell
def _():
    CRITICAL_VALUE = 0.05
    return (CRITICAL_VALUE,)


@app.cell
def _():
    QUERY_7 = "SELECT         species AS species,         COUNT(bill_length_mm) AS nb_penguin,          AVG(bill_length_mm) AS avg_bill_length_mm,         STD(bill_length_mm) AS std_bill_length_mm         FROM df GROUP BY species"
    return (QUERY_7,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She checks the remaining budget:
    """)


@app.cell
def _(client):
    client.get_remaining_budget()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She estimates how much budget it would really cost:
    """)


@app.cell
def _(QUERY_7, client):
    client.smartnoise_sql.cost(query=QUERY_7, epsilon=1.0, delta=0.0001)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The real cost seems to be 3 times the epsilon that she sets. It is a lot but she tries on the dummy dataset to verify all is working properly.
    """)


@app.cell
def _(LomasAPIException, QUERY_7, client, print):
    # Expect an error: the budget is too small to generate output
    try:
        client.smartnoise_sql.query(query=QUERY_7, epsilon=0.1, delta=1e-08, dummy=True)
    except LomasAPIException as _e:
        print(f"LomasAPIException: {_e}")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She did not give enough budget for the query to work. This is why there are 'NANs' in the output. She has to spend more budget for the query to work.
    """)


@app.cell
def _(QUERY_7, client):
    dummy_res_6 = client.smartnoise_sql.query(query=QUERY_7, epsilon=5, delta=0.0001, dummy=True)
    dummy_res_6


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    If it errors, she might need to re-run the query a few times until it works. The budget is not affected by dummy queries anyway.
    """)


@app.cell
def _(QUERY_7, client, print):
    from lomas_core.exceptions import LomasAPIException

    flipper_length_response = None
    for i in range(0, 10):
        try:
            flipper_length_response = client.smartnoise_sql.query(query=QUERY_7, epsilon=5, delta=0.0001)
            break
        except LomasAPIException:
            print(f"Attempt number {i + 1} failed.")
            continue
    if flipper_length_response is None:
        print("10 unsuccessfull query attempts.")
    return LomasAPIException, flipper_length_response


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    And now she should not have any remaining budget:
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    But she can do her post-processing and hypothesis analysis.
    """)


@app.cell
def _(flipper_length_response):
    df_flipper = flipper_length_response.result.df
    df_flipper
    return (df_flipper,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    And finally the $t$-test:
    """)


@app.cell
def _(np):
    def t_test(avg_1, avg_2, std_1, std_2, nb_1, nb_2):
        standard_error = (std_1 * (nb_1 - 1) + std_2 * (nb_2 - 1)) / (nb_1 + nb_2 - 2)
        return (avg_1 - avg_2) / np.sqrt(standard_error**2 * (1 / nb_1 + 1 / nb_2))

    return (t_test,)


@app.cell
def _(df_flipper):
    nb_0, avg_0, std_0 = df_flipper[["nb_penguin", "avg_bill_length_mm", "std_bill_length_mm"]].iloc[0]
    nb_1, avg_1, std_1 = df_flipper[["nb_penguin", "avg_bill_length_mm", "std_bill_length_mm"]].iloc[1]
    nb_2, avg_2, std_2 = df_flipper[["nb_penguin", "avg_bill_length_mm", "std_bill_length_mm"]].iloc[2]
    return avg_0, avg_1, avg_2, nb_0, nb_1, nb_2, std_0, std_1, std_2


@app.cell
def _(
    CRITICAL_VALUE,
    avg_0,
    avg_1,
    avg_2,
    nb_0,
    nb_1,
    nb_2,
    np,
    print,
    std_0,
    std_1,
    std_2,
    t_test,
):
    t_01 = t_test(avg_0, avg_1, std_0, std_1, nb_0, nb_1)
    t_02 = t_test(avg_0, avg_2, std_0, std_2, nb_0, nb_2)
    t_12 = t_test(avg_1, avg_2, std_1, std_2, nb_1, nb_2)

    print(
        f"T test between species 0 and specie 1: {np.round(t_01, 2)}.  Reject null hypothesis: {abs(t_01) > CRITICAL_VALUE}."
    )
    print(
        f"T test between species 0 and specie 2: {np.round(t_02, 2)}. Reject null hypothesis: {abs(t_02) > CRITICAL_VALUE}."
    )
    print(
        f"T test between species 1 and specie 2: {np.round(t_12, 2)}.   Reject null hypothesis: {abs(t_12) > CRITICAL_VALUE}."
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    All t-tests are above the critical value of 0.5. She can reject the null hypothesis.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She finally computes the confidence intervals for the flipper length of each species
    """)


@app.cell
def _(df_flipper, np):
    _ZSCORE = 1.96
    df_flipper["standard_error"] = df_flipper["std_bill_length_mm"] / np.sqrt(df_flipper["nb_penguin"])
    df_flipper["ci_95_lower_bound"] = (
        df_flipper["avg_bill_length_mm"] - _ZSCORE * df_flipper["standard_error"]
    )
    df_flipper["ci_95_upper_bound"] = (
        df_flipper["avg_bill_length_mm"] + _ZSCORE * df_flipper["standard_error"]
    )
    df_flipper


if __name__ == "__main__":
    app.run()

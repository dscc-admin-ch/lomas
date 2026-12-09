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
    # Researcher using Penguin dataset
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Install the lomas-client library
    """)


@app.cell
def _():
    from IPython.display import JSON

    return (JSON,)


@app.cell
def _():
    # magic command not supported in marimo; please file an issue to add support
    # %%capture
    # #!pip install lomas-client
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Prepare code to interact with the platform
    """)


@app.cell
def _():
    from lomas_client import Client

    return (Client,)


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
    and now we are ready.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Understand the available data
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##### Metadata
    """)


@app.cell
def _(JSON, client):
    penguin_metadata = client.get_dataset_metadata()
    JSON(penguin_metadata)
    return (penguin_metadata,)


@app.cell
def _(penguin_metadata):
    # Number of rows = Number of penguin
    N_TOT = penguin_metadata["publicLength"]
    N_TOT
    return (N_TOT,)


@app.cell
def _(client):
    bill_length_meta = client.get_column_metadata("bill_length_mm")
    bill_length_meta
    return (bill_length_meta,)


@app.cell
def _(client):
    flipper_length_meta = client.get_column_metadata("flipper_length_mm")
    flipper_length_meta
    return (flipper_length_meta,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##### Dummy dataset (RANDOM DATA)
    """)


@app.cell
def _(client):
    df_dummy = client.get_dummy_dataset()
    df_dummy.head()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Scientific question
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Question: Are bill length and flipper length correlated ?

    - $H_0$: Bill lenth and flipper length ARE NOT correlated.
    - $H_1$: Bill lenth and flipper length ARE correlated.

    Model $Y = \alpha + \beta x$ where:
    - x is the bill length,
    - Y is the flipper length,
    - $\alpha$ and $\beta$ are unknown.

    If $H_0$, then $\beta_0 = 0$.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Plan
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Dr. Antartica will compute the $t_{score} = \frac{\beta_{estimate} - \beta_0}{SE}$,

    with $\beta_{estimate}$ the estimated slope on the real data and $SE$ the standard error of least square estimators of $\beta$.

    She will compute $t_{critical}$ with a 95% confidence interval ($\alpha=0.5$%).

    Then,
    - If $|t_{score}| > t_{critical}$, reject the null hypothesis ($H_0$).
    - If $|t_{score}| \leq t_{critical}$, fail to reject the null hypothesis.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Query Lomas to get parameters
    """)


@app.cell
def _():
    from diffprivlib import models
    from scipy.stats import t
    from sklearn.pipeline import Pipeline

    return Pipeline, models, t


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Compute $\beta_{estimate}$
    """)


@app.cell
def _(Pipeline, bill_length_meta, flipper_length_meta, models):
    pipeline = Pipeline(
        [
            (
                "lr",
                models.LinearRegression(
                    epsilon=4.0,
                    bounds_X=(bill_length_meta["minimum"], bill_length_meta["maximum"]),
                    bounds_y=(flipper_length_meta["minimum"], flipper_length_meta["maximum"]),
                ),
            ),
        ]
    )
    return (pipeline,)


@app.cell
def _(client, pipeline):
    TEST_SIZE = 0.3

    response = client.diffprivlib.query(
        pipeline=pipeline,
        feature_columns=["bill_length_mm"],
        target_columns=["flipper_length_mm"],
        test_size=TEST_SIZE,
    )
    return TEST_SIZE, response


@app.cell
def _(response):
    model = response.result.model.steps[0][1]
    model
    return (model,)


@app.cell
def _(model):
    alpha_estimate = model.intercept_
    alpha_estimate


@app.cell
def _(model):
    beta_estimate = model.coef_[0]
    beta_estimate
    return (beta_estimate,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Compute SE (standard error of the slope)
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    $SE = \frac{\sqrt{\frac{1}{N_{test} - 2}SSR}}{\sqrt{\sum_{i=1}^{N_{tot}} (x_i - \bar x)^2}}$

    From the documentation, the model score is $score = (1 - \frac{SSR}{TSS})$,

    $\;\;\;\;\;\;$ with $SSR = \sum_{i=1}^{N_{test}} (y_i - y_i)^2$ the sum of squares residual

    $\;\;\;\;\;\;$ and $TSS = \sum_{i=1}^{N_{test}} (y_i - \bar y)^2 = N_{test} * Var(flipper-length)$ the total sum of squares.

    $\;\;\;\;\;\;$ with $N_{test} = N_{tot} * TEST\_SIZE$.

    Finally, $SSR = (1 - score) * TSS$,

    And $\sum_{i=1}^{N_{tot}} (x_i - \bar x)^2 = N_{tot} * Var(bill-length)$.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Overall: $SE = \frac{\sqrt{\frac{N_{test}}{N_{test} - 2}(1 - score) * Var(flipper-length)}}{\sqrt{N_{tot} * Var(bill-length)}}$
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    We need:
    - the model score (computed on the test set),
    - the variance of the flipper length,
    - the variance of the bill length.

    We already have $N_{tot}$ from the metadata.
    """)


@app.cell
def _(response):
    score = response.result.score
    score
    return (score,)


@app.cell
def _():
    query = "SELECT \
            STD(bill_length_mm) AS std_bill_length, \
            STD(flipper_length_mm) AS std_flipper_length \
            FROM df"
    return (query,)


@app.cell
def _(client, query):
    sql_response = client.smartnoise_sql.query(query=query, epsilon=1, delta=1e-4)
    res = sql_response.result.df
    res
    return (res,)


@app.cell
def _(res):
    var_bill_length = res["std_bill_length"][0] ** 2
    var_flipper_length = res["std_flipper_length"][0] ** 2
    return var_bill_length, var_flipper_length


@app.cell
def _(N_TOT, TEST_SIZE, score, var_bill_length, var_flipper_length):
    N_TEST = N_TOT * TEST_SIZE
    SE = ((N_TEST / (N_TEST - 2)) * (1 - score) * var_flipper_length) ** 0.5 / (
        (N_TOT * var_bill_length) ** 0.5
    )
    SE
    return N_TEST, SE


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Compute $t_{score}$
    """)


@app.cell
def _(SE, beta_estimate):
    t_score = (beta_estimate - 0) / SE
    t_score
    return (t_score,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Compute $t_{critical}$
    """)


@app.cell
def _(N_TEST, t):
    alpha = 0.05
    t_critical = t.ppf(1 - alpha / 2, N_TEST - 2)
    t_critical
    return (t_critical,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Conclusion
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Compare $|t_{score}|$ and $t_{critical}$.
    """)


@app.cell
def _(t_critical, t_score):
    if abs(t_score) > t_critical:
        print("Result: |t_score| > t_critical")
        print("We reject the null hypothesis: there is a correlation between bill length and flipper length.")
    else:
        print("Result: |t_score| <= t_critical")
        print("We fail to reject the null hypothesis.")


if __name__ == "__main__":
    app.run()

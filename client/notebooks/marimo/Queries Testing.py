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
    # Quick Testing and Verify Observability
    """)


@app.cell
def _():

    from lomas_client import Client

    return (Client,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Basic Queries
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
    # os.environ["REQUESTS_CA_BUNDLE"] = "/etc/ssl/certs/ca-certificates.crt"
    # os.environ["LOMAS_CLIENT_TELEMETRY__ENABLED"] = "false"
    # os.environ["LOMAS_CLIENT_TELEMETRY__COLLECTOR_ENDPOINT"] = "http://otel.example.com:445"
    # os.environ["LOMAS_CLIENT_TELEMETRY__COLLECTOR_INSECURE"] = "true"
    # os.environ["LOMAS_CLIENT_TELEMETRY__SERVICE_ID"] = "my-app-client"

    # We set these ones because they are specific to this notebook.

    os.environ["LOMAS_CLIENT_USER_NAME"] = "dr.fso@example.com"
    os.environ["LOMAS_CLIENT_USER_PASSWORD"] = "dr.fso"
    os.environ["LOMAS_CLIENT_DATASET_NAME"] = "FSO_INCOME_SYNTHETIC"

    # Note that all client settings can also be passed as keyword arguments to the Client constructor.
    # eg. client = Client(user_name = "Dr.Antartica") takes precedence over setting the "LOMAS_CLIENT_USER_NAME"
    # environment variable.


@app.cell
def _(Client):
    client = Client()
    return (client,)


@app.cell
def _(client):
    penguin_metadata = client.get_dataset_metadata()
    penguin_metadata


@app.cell
def _(client):
    df_dummy = client.get_dummy_dataset(nb_rows=100, seed=0)
    df_dummy.head()


@app.cell
def _(client):
    _ib = client.get_initial_budget()
    print(_ib)
    _tsb = client.get_total_spent_budget()
    print(_tsb)
    _rb = client.get_remaining_budget()
    print(_rb)


@app.cell
def _(client):
    QUERY = "SELECT AVG(income) AS avg_income FROM df"
    EPSILON = 0.5
    DELTA = 0.0001
    _cost = client.smartnoise_sql.cost(query=QUERY, epsilon=EPSILON, delta=DELTA)
    _cost
    return DELTA, EPSILON, QUERY


@app.cell
def _(QUERY, client):
    _dummy_res = client.smartnoise_sql.query(
        query=QUERY, epsilon=100.0, delta=0.99, dummy=True, nb_rows=100, seed=0
    )
    _dummy_res


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    res = client.smartnoise_sql.query(query=QUERY, epsilon=EPSILON, delta=DELTA, dummy=False)
    res


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Many Queries
    """)


@app.cell
def _(DELTA, EPSILON, QUERY, client):
    for _i in range(0, 10):
        print(_i)
        _ib = client.get_initial_budget()
        print(_ib)
        _tsb = client.get_total_spent_budget()
        print(_tsb)
        _rb = client.get_remaining_budget()
        print(_rb)
        _cost = client.smartnoise_sql.cost(query=QUERY, epsilon=EPSILON, delta=DELTA)
        print(_cost)


@app.cell
def _(QUERY, client):
    for _i in range(0, 10):
        print(_i)
        _dummy_res = client.smartnoise_sql.query(
            query=QUERY, epsilon=100.0, delta=0.99, dummy=True, nb_rows=100, seed=0
        )
        print(_dummy_res)


if __name__ == "__main__":
    app.run()

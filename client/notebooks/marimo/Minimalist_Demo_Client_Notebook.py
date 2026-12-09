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
    # Lomas: Client demo
    """)


@app.cell
def _(mo):
    mo.image(mo.notebook_dir() / "../images/image_mini_demo_client.png", width=800)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 1: Install the library
    Install the library `lomas-client` via the pip command (uncomment first):
    """)


@app.cell
def _():
    # !pip install lomas-client
    return


@app.cell
def _():
    import numpy as np

    from lomas_client import Client

    return Client, np


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 2: Initialise the client

    Once the library is installed, a Client object must be created. It is responsible for sending requests to the server and processing responses in the local environment. It enables a seamless interaction with the server.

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
    ## Step 3: Use the library
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### a. Get metadata
    """)


@app.cell
def _(client):
    penguin_metadata = client.get_dataset_metadata()
    penguin_metadata


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### b. Get a dummy dataset
    """)


@app.cell
def _():
    NB_ROWS = 100
    SEED = 0
    return NB_ROWS, SEED


@app.cell
def _(NB_ROWS, SEED, client):
    df_dummy = client.get_dummy_dataset(nb_rows=NB_ROWS, seed=SEED)

    print(df_dummy.shape)
    df_dummy.head()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### c. Compute average bill length with Smartnoise-SQL
    """)


@app.cell
def _(client):
    response = client.smartnoise_sql.query(
        query="SELECT AVG(bill_length_mm) AS avg_bill_length_mm FROM df", epsilon=0.5, delta=1e-4, dummy=True
    )
    return (response,)


@app.cell
def _(np, response):
    avg_bill_length = np.round(response.result.df["avg_bill_length_mm"].iloc[0], 2)
    print(f"Average bill length of penguins in real data: {avg_bill_length}mm.")


if __name__ == "__main__":
    app.run()

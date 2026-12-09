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
    # Using DiffPrivlib
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This notebook showcases how researcher could use lomas platform with DiffPrivLib. It explains the different functionnalities provided by the `lomas-client` client library to interact with lomas server.

    The secure data are never visible by researchers. They can only access to differentially private responses via queries to the server.

    Each user has access to one or multiple projects and for each dataset has a limited budget with $\epsilon$ and $\delta$ values.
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
    # !pip install lomas_client
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Or using a local version of the client
    """)


@app.cell
def _():
    import os
    import sys

    sys.path.append(os.path.abspath(os.path.join("..")))
    return (os,)


@app.cell
def _():
    import numpy as np

    from lomas_client import Client

    return Client, np


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 2: Initialise the client

    Once the library is installed, a Client object must be created. It is responsible for sending sending requests to the server and processing responses in the local environment. It enables a seamless interaction with the server.

    The client needs a few parameters to be created. Usually, these would be set in the environment by the system administrator (queen Icebergina) and be transparent to lomas users. In this instance, the following code snippet sets a few of these parameters that are specific to this notebook.

    She will only be able to query on the real dataset if the queen Icebergina has previously made her an account in the database, given her access to the PENGUIN dataset and has given her some epsilon and delta credit.
    """)


@app.cell
def _(os):
    # The following would usually be set in the environment by a system administrator
    # and be tranparent to lomas users.
    # Uncomment them if you are running against a Kubernetes deployment.
    # They have already been set for you if you are running locally within a devenv or the Jupyter lab set up by Docker compose.
    os.environ["LOMAS_CLIENT_USER_NAME"] = "dr.antartica@example.com"
    os.environ["LOMAS_CLIENT_USER_PASSWORD"] = "dr.antartica"
    # os.environ["LOMAS_CLIENT_APP_URL"] = "https://lomas.example.com:443"
    # os.environ["LOMAS_CLIENT_OIDC_DISCOVERY_URL"] = "https://dex.example.com:443/.well-known/openid-configuration"
    # os.environ["LOMAS_CLIENT_TELEMETRY__ENABLED"] = "false"
    # os.environ["LOMAS_CLIENT_TELEMETRY__COLLECTOR_ENDPOINT"] = "http://otel.example.com:445"
    # os.environ["LOMAS_CLIENT_TELEMETRY__COLLECTOR_INSECURE"] = "true"
    # os.environ["LOMAS_CLIENT_TELEMETRY__SERVICE_ID"] = "my-app-client"
    # os.environ["LOMAS_CLIENT_REALM"] = "lomas"
    # We set these ones because they are specific to this notebook.
    # Note that all client settings can also be passed as keyword arguments to the Client constructor.
    # eg. client = Client(user_name = "Dr.Antartica") takes precedence over setting the "LOMAS_CLIENT_USER_NAME"
    # environment variable.
    os.environ["LOMAS_CLIENT_DATASET_NAME"] = "PENGUIN"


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
    ## Step 3: Metadata and dummy dataset
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Getting dataset metadata

    Dr. Antartica has never seen the data and as a first step to understand what is available to her, she would like to check the metadata of the dataset. Therefore, she just needs to call the `get_dataset_metadata()` function of the client. As this is public information, this does not cost any budget.
    """)


@app.cell
def _(client):
    penguin_metadata = client.get_dataset_metadata()
    penguin_metadata


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 4: Train Logistic Regression model with DiffPrivLib
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    We want to train an ML model to guess the species of penguins based on their bill length and depth, flipper length and body mass.

    Therefore, we use a DiffPrivLib pipeline which:
    - standard scales the dimensions between the metadata bounds
    - and then performs a logistic regression
    to predict the species of penguins.
    """)


@app.cell
def _():
    import pandas as pd
    from diffprivlib import models
    from sklearn.pipeline import Pipeline

    return Pipeline, models, pd


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Classification: Logistic Regression
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Dr. Antartica wants to do a logistic regression on the feature columns 'bill_length_mm', 'bill_depth_mm', 'flipper_length_mm' and'body_mass_g' to predict penguin species.
    """)


@app.cell
def _():
    feature_columns = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
    target_columns = ["species"]
    return feature_columns, target_columns


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### She starts to write the associated DiffPrivLib pipeline and tries it on the dummy.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    If the DiffprivlibCompatibilityWarning is raised by DiffPrivLib library, an warning will be raised the first time (as in DiffPrivLib) then the 'wrong' parameters will be ignored within the server.
    """)


@app.cell
def _(Pipeline, models):
    # DiffprivlibCompatibilityWarning Error expected
    dpl_pipeline = Pipeline(
        [
            ("scaler", models.StandardScaler(epsilon=0.5)),
            ("classifier", models.LogisticRegression(epsilon=1.0, svd_solver="full")),
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    To resolve the DiffprivlibCompatibilityWarning issue, the svd_solver should not be set as it is incompatible with DiffPrivLib. If these warnings are ignore by the user, the default behaviour of DiffPrivLib will be applied.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    If PrivacyLeakWarning are encountered, then the query will not be processed by the server and will return an error.
    """)


@app.cell
def _(Pipeline, models):
    dpl_pipeline_1 = Pipeline(
        [
            ("scaler", models.StandardScaler(epsilon=0.5)),
            ("classifier", models.LogisticRegression(epsilon=1.0)),
        ]
    )
    return (dpl_pipeline_1,)


@app.cell
def _(client, dpl_pipeline_1, feature_columns, target_columns):
    from lomas_core.exceptions import LomasAPIException

    # Expect PrivacyLeakWarning Error
    try:
        client.diffprivlib.query(
            pipeline=dpl_pipeline_1, feature_columns=feature_columns, target_columns=target_columns, dummy=True
        )
    except LomasAPIException as _e:
        print(f"LomasAPIException: {_e}")
    return (LomasAPIException,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Diffprivlib requests that have **PrivacyLeakWarning** will not be processed in the server.
    In lomas, the bounds must always be specified. For most model, it is best to use **the standard scaler must always be used as a first step** and fill it based on the metadata values.
    """)


@app.cell
def _(client, feature_columns):
    bounds = client.get_diffprivlib_bounds(feature_columns)
    bounds
    return (bounds,)


@app.cell
def _(Pipeline, bounds, models):
    dpl_pipeline_2 = Pipeline(
        [
            ("scaler", models.StandardScaler(epsilon=0.5, bounds=bounds)),
            ("classifier", models.LogisticRegression(epsilon=1.0)),
        ]
    )
    return (dpl_pipeline_2,)


@app.cell
def _(LomasAPIException, client, dpl_pipeline_2, feature_columns, target_columns):
    # Expect PrivacyLeakWarning Error
    try:
        client.diffprivlib.query(
            pipeline=dpl_pipeline_2, feature_columns=feature_columns, target_columns=target_columns, dummy=True
        )
    except LomasAPIException as _e:
        print(f"LomasAPIException: {_e}")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Again, we have a Privacy Leak. For the same reason, the data_norm should be computed based on metadata and given as argument as explained in the error message.
    """)


@app.cell
def _(bounds, np):
    # The max l2 norm of any row of the data. This defines the spread of data that will be protected by differential privacy.
    data_norm = np.sqrt(np.linalg.norm(bounds[1]))
    return (data_norm,)


@app.cell
def _(Pipeline, bounds, data_norm, models):
    dpl_pipeline_3 = Pipeline(
        [
            ("scaler", models.StandardScaler(epsilon=0.5, bounds=bounds)),
            ("classifier", models.LogisticRegression(epsilon=1.0, data_norm=data_norm)),
        ]
    )
    return (dpl_pipeline_3,)


@app.cell
def _(client, dpl_pipeline_3, feature_columns, target_columns):
    dummy_response_2 = client.diffprivlib.query(
        pipeline=dpl_pipeline_3, feature_columns=feature_columns, target_columns=target_columns, dummy=True
    )
    return (dummy_response_2,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The pipeline worked, she can check that she has a dummy model and a dummy score associated. In the case of a Logistic Regression the score is a mean accuracy as specified [here](https://diffprivlib.readthedocs.io/en/latest/modules/models.html#diffprivlib.models.LogisticRegression.score).
    Each model return an associated score. The associated documentation is in the DiffPrivLib documentation in the `score` method of each model.
    """)


@app.cell
def _(dummy_response_2):
    dummy_response_2.result.model


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Now that the pipeline seems to work, she also wants to choose another data imputation method: be default the missing data are dropped but she wants the replace them with the mean. Therefore, she uses the `imputer_strategy` argument.
    """)


@app.cell
def _(client, dpl_pipeline_3, feature_columns, target_columns):
    dummy_response_3 = client.diffprivlib.query(
        pipeline=dpl_pipeline_3,
        feature_columns=feature_columns,
        target_columns=target_columns,
        imputer_strategy="mean",
        dummy=True,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    It also works. It she wanted she could replace by the mean value with `imputer_strategy = "mean"` or the most frequent value with `imputer_strategy = "most_frequent"` (most_frequent makes more sense in the case of categorical columns).
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Finally, she wants to use as much data as possible to train the model so she decides to reduce the `test_size` to 0.1 (meaning that 10% of the data will be used as the test set and 90% and the training set). Also she modifies the seed for the random split between training and testing data `test_train_split_seed` because why not. By default `test_size = 0.2` and `test_train_split_seed = 1`.
    """)


@app.cell
def _(client, dpl_pipeline_3, feature_columns, target_columns):
    dummy_response_4 = client.diffprivlib.query(
        pipeline=dpl_pipeline_3,
        feature_columns=feature_columns,
        target_columns=target_columns,
        test_size=0.1,
        test_train_split_seed=4,
        imputer_strategy="mean",
        dummy=True,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### She can now estimated the cost of this pipeline
    """)


@app.cell
def _(client, dpl_pipeline_3, feature_columns, target_columns):
    res = client.diffprivlib.cost(
        dpl_pipeline_3,
        feature_columns=feature_columns,
        target_columns=target_columns,
        test_size=0.1,
        test_train_split_seed=4,
        imputer_strategy="mean",
    )
    res
    return (res,)


@app.cell
def _(res):
    f"The cost will be {res.epsilon} epsilon and {res.delta} delta."


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Now we train the same pipeline on the real dataset.
    """)


@app.cell
def _(client, dpl_pipeline_3, feature_columns, target_columns):
    res_1 = client.diffprivlib.query(
        pipeline=dpl_pipeline_3,
        feature_columns=feature_columns,
        target_columns=target_columns,
        test_size=0.1,
        test_train_split_seed=4,
        imputer_strategy="mean",
    )
    return (res_1,)


@app.cell
def _(res_1):
    f"The accuracy score of the model trained on real data is {res_1.result.score}."


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The model is with different trained parameters is also available:
    """)


@app.cell
def _(res_1):
    model = res_1.result.model
    return (model,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    We predict what would be the specie of the smallest possible penguin in all dimension versus to biggest possible penguin in all dimensions.
    """)


@app.cell
def _(bounds, model, pd):
    x_to_predict = pd.DataFrame(
        {
            "bill_length_mm": [bounds[0][0], bounds[1][0]],
            "bill_depth_mm": [bounds[0][1], bounds[1][1]],
            "flipper_length_mm": [bounds[0][2], bounds[1][2]],
            "body_mass_g": [bounds[0][3], bounds[1][3]],
        }
    )
    _predictions = model.predict(x_to_predict)
    x_to_predict["predictions"] = _predictions
    x_to_predict


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 5: Train other models with DiffPrivLib
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The logic is always the same for all the models. The `pipeline` and `feature_columns` arguments must always be specified for all models. The `target_columns` must be specified except for Clustering (K-Means) and Dimensinnality reduction (PCA).

    Here are examples of each on dummy dataframes.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Classification: Gaussian Naive Bayes
    """)


@app.cell
def _():
    feature_columns_1 = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm"]
    target_columns_1 = ["species"]
    return feature_columns_1, target_columns_1


@app.cell
def _(client, feature_columns_1):
    bounds_1 = client.get_diffprivlib_bounds(feature_columns_1)
    return (bounds_1,)


@app.cell
def _(Pipeline, bounds_1, models):
    dpl_pipeline_4 = Pipeline(
        [
            ("scaler", models.StandardScaler(epsilon=0.5, bounds=bounds_1)),
            ("gaussian", models.GaussianNB(epsilon=1.0, bounds=bounds_1, priors=(0.3, 0.3, 0.4))),
        ]
    )
    return (dpl_pipeline_4,)


@app.cell
def _(client, dpl_pipeline_4, feature_columns_1, target_columns_1):
    dummy_response_5 = client.diffprivlib.query(
        pipeline=dpl_pipeline_4,
        feature_columns=feature_columns_1,
        target_columns=target_columns_1,
        test_size=0.15,
        imputer_strategy="median",
        dummy=True,
    )


@app.cell
def _(client, dpl_pipeline_4, feature_columns_1, target_columns_1):
    _cost_res = client.diffprivlib.cost(
        dpl_pipeline_4,
        feature_columns=feature_columns_1,
        target_columns=target_columns_1,
        test_size=0.15,
        imputer_strategy="median",
    )
    _cost_res


@app.cell
def _(client, dpl_pipeline_4, feature_columns_1, target_columns_1):
    response = client.diffprivlib.query(
        pipeline=dpl_pipeline_4,
        feature_columns=feature_columns_1,
        target_columns=target_columns_1,
        imputer_strategy="median",
        test_size=0.15,
    )
    return (response,)


@app.cell
def _(bounds_1, pd):
    x_to_predict_1 = pd.DataFrame(
        {
            "bill_length_mm": [bounds_1[0][0], bounds_1[1][0]],
            "bill_depth_mm": [bounds_1[0][1], bounds_1[1][1]],
            "flipper_length_mm": [bounds_1[0][2], bounds_1[1][2]],
        }
    )
    return (x_to_predict_1,)


@app.cell
def _(response, x_to_predict_1):
    _predictions = response.result.model.predict(x_to_predict_1)
    x_to_predict_1["predictions"] = _predictions
    x_to_predict_1


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Random Forest
    """)


@app.cell
def _():
    feature_columns_2 = ["bill_length_mm", "bill_depth_mm", "body_mass_g"]
    target_columns_2 = ["island"]
    return feature_columns_2, target_columns_2


@app.cell
def _(client, feature_columns_2):
    bounds_2 = client.get_diffprivlib_bounds(feature_columns_2)
    return (bounds_2,)


@app.cell
def _(client):
    island_metadata = client.get_column_metadata("island")
    island_metadata
    return (island_metadata,)


@app.cell
def _(island_metadata):
    categories = island_metadata["keyValues"]
    return (categories,)


@app.cell
def _(Pipeline, bounds_2, categories, models):
    dpl_pipeline_5 = Pipeline(
        [
            (
                "rf",
                models.RandomForestClassifier(
                    n_estimators=10, epsilon=2.0, bounds=bounds_2, classes=categories
                ),
            )
        ]
    )
    return (dpl_pipeline_5,)


@app.cell
def _(client, dpl_pipeline_5, feature_columns_2, target_columns_2):
    dummy_response_6 = client.diffprivlib.query(
        pipeline=dpl_pipeline_5,
        feature_columns=feature_columns_2,
        target_columns=target_columns_2,
        imputer_strategy="drop",
        dummy=True,
    )  # default


@app.cell
def _(client, dpl_pipeline_5, feature_columns_2, target_columns_2):
    _cost_res = client.diffprivlib.cost(
        dpl_pipeline_5,
        feature_columns=feature_columns_2,
        target_columns=target_columns_2,
        imputer_strategy="drop",
    )
    _cost_res


@app.cell
def _(client, dpl_pipeline_5, feature_columns_2, target_columns_2):
    response_1 = client.diffprivlib.query(
        pipeline=dpl_pipeline_5,
        feature_columns=feature_columns_2,
        target_columns=target_columns_2,
        imputer_strategy="drop",
    )  # default
    return (response_1,)


@app.cell
def _(response_1):
    model_1 = response_1.result.model
    return (model_1,)


@app.cell
def _(bounds_2, model_1, pd):
    x_to_predict_2 = pd.DataFrame(
        {
            "bill_length_mm": [bounds_2[0][0], bounds_2[1][0]],
            "bill_depth_mm": [bounds_2[0][1], bounds_2[1][1]],
            "body_mass_g": [bounds_2[0][2], bounds_2[1][2]],
        }
    )
    _predictions = model_1.predict(x_to_predict_2)
    x_to_predict_2["predictions"] = _predictions
    x_to_predict_2


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Decision Tree Classifier
    """)


@app.cell
def _():
    feature_columns_3 = ["bill_length_mm", "body_mass_g"]
    target_columns_3 = ["species"]
    return feature_columns_3, target_columns_3


@app.cell
def _(client, feature_columns_3):
    bounds_3 = client.get_diffprivlib_bounds(feature_columns_3)
    return (bounds_3,)


@app.cell
def _(client):
    species_metadata = client.get_column_metadata("species")
    species_metadata
    return (species_metadata,)


@app.cell
def _(Pipeline, bounds_3, models, species_metadata):
    dpl_pipeline_6 = Pipeline(
        [
            (
                "dtc",
                models.DecisionTreeClassifier(
                    epsilon=2.0, bounds=bounds_3, classes=species_metadata["keyValues"]
                ),
            )
        ]
    )
    return (dpl_pipeline_6,)


@app.cell
def _(client, dpl_pipeline_6, feature_columns_3, target_columns_3):
    dummy_response_7 = client.diffprivlib.query(
        pipeline=dpl_pipeline_6,
        feature_columns=feature_columns_3,
        target_columns=target_columns_3,
        test_size=0.2,
        test_train_split_seed=1,
        dummy=True,
        nb_rows=100,
        seed=42,
    )


@app.cell
def _(client, dpl_pipeline_6, feature_columns_3, target_columns_3):
    response_2 = client.diffprivlib.query(
        pipeline=dpl_pipeline_6,
        feature_columns=feature_columns_3,
        target_columns=target_columns_3,
        test_size=0.2,
    )
    return (response_2,)


@app.cell
def _(response_2):
    model_2 = response_2.result.model
    return (model_2,)


@app.cell
def _(bounds_3, model_2, pd):
    x_to_predict_3 = pd.DataFrame(
        {"bill_length_mm": [bounds_3[0][0], bounds_3[1][0]], "body_mass_g": [bounds_3[0][1], bounds_3[1][1]]}
    )
    x_to_predict_3["predictions"] = model_2.predict(x_to_predict_3)
    x_to_predict_3


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Regression: Linear Regression
    """)


@app.cell
def _():
    feature_columns_4 = ["bill_length_mm"]
    target_columns_4 = ["bill_depth_mm"]
    return feature_columns_4, target_columns_4


@app.cell
def _(client):
    bl_min, bl_max = client.get_column_bounds("bill_length_mm")
    bd_min, bd_max = client.get_column_bounds("bill_depth_mm")
    return bd_max, bd_min, bl_max, bl_min


@app.cell
def _(Pipeline, bd_max, bd_min, bl_max, bl_min, models):
    dpl_pipeline_7 = Pipeline(
        [("lr", models.LinearRegression(epsilon=2.0, bounds_X=(bl_min, bl_max), bounds_y=(bd_min, bd_max)))]
    )
    return (dpl_pipeline_7,)


@app.cell
def _(client, dpl_pipeline_7, feature_columns_4, target_columns_4):
    dummy_response_8 = client.diffprivlib.query(
        pipeline=dpl_pipeline_7,
        feature_columns=feature_columns_4,
        target_columns=target_columns_4,
        dummy=True,
    )
    model_3 = dummy_response_8.result.model
    return (model_3,)


@app.cell
def _(bl_max, bl_min, model_3, pd):
    # Dummy model predictions
    x_to_predict_4 = pd.DataFrame({"bill_length_mm": [bl_min, bl_max]})
    x_to_predict_4["predictions"] = model_3.predict(x_to_predict_4)
    x_to_predict_4


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Clustering: K-Means
    """)


@app.cell
def _():
    feature_columns_5 = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
    return (feature_columns_5,)


@app.cell
def _(client, feature_columns_5):
    bounds_4 = client.get_diffprivlib_bounds(feature_columns_5)
    return (bounds_4,)


@app.cell
def _(Pipeline, bounds_4, models):
    dpl_pipeline_8 = Pipeline([("kmeans", models.KMeans(n_clusters=8, epsilon=2.0, bounds=bounds_4))])
    return (dpl_pipeline_8,)


@app.cell
def _(client, dpl_pipeline_8, feature_columns_5):
    dummy_response_9 = client.diffprivlib.query(
        pipeline=dpl_pipeline_8, feature_columns=feature_columns_5, dummy=True
    )
    model_4 = dummy_response_9.result.model
    model_4
    return (model_4,)


@app.cell
def _(bounds_4, model_4, pd):
    # Dummy model predictions
    x_to_predict_5 = pd.DataFrame(
        {
            "bill_length_mm": [bounds_4[0][0], bounds_4[1][0]],
            "bill_depth_mm": [bounds_4[0][1], bounds_4[1][1]],
            "flipper_length_mm": [bounds_4[0][2], bounds_4[1][2]],
            "body_mass_g": [bounds_4[0][3], bounds_4[1][3]],
        }
    )
    x_to_predict_5["predictions"] = model_4.predict(x_to_predict_5)
    x_to_predict_5


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Dimensionality Reduction: PCA
    """)


@app.cell
def _(client):
    feature_columns_6 = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
    bounds_5 = client.get_diffprivlib_bounds(feature_columns_6)
    return bounds_5, feature_columns_6


@app.cell
def _(Pipeline, bounds_5, models):
    dpl_pipeline_9 = Pipeline(
        [("pca", models.PCA(n_components=None, epsilon=1.0, bounds=bounds_5, data_norm=100, centered=False))]
    )
    return (dpl_pipeline_9,)


@app.cell
def _(client, dpl_pipeline_9, feature_columns_6):
    dummy_response_10 = client.diffprivlib.query(
        pipeline=dpl_pipeline_9, feature_columns=feature_columns_6, dummy=True
    )
    model_5 = dummy_response_10.result.model


@app.cell
def _(client, dpl_pipeline_9, feature_columns_6):
    response_3 = client.diffprivlib.query(pipeline=dpl_pipeline_9, feature_columns=feature_columns_6)
    model_6 = response_3.result.model
    return (model_6,)


@app.cell
def _(model_6):
    pca_model = model_6.steps[0][1]
    pca_model
    return (pca_model,)


@app.cell
def _(pca_model):
    pca_model.components_


@app.cell
def _(pca_model):
    pca_model.explained_variance_


@app.cell
def _(pca_model):
    pca_model.explained_variance_ratio_


@app.cell
def _(pca_model):
    pca_model.singular_values_


@app.cell
def _(pca_model):
    pca_model.mean_


@app.cell
def _(pca_model):
    pca_model.n_components_


@app.cell
def _(pca_model):
    pca_model.noise_variance_


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 6: See archives of queries
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    She now wants to verify all the queries that she did on the real data. It is possible because an archive of all queries is kept in a secure database. With a function call she can see her queries, budget and associated responses.
    """)


@app.cell
def _(client):
    previous_queries = client.get_previous_queries()
    return (previous_queries,)


@app.cell
def _(previous_queries):
    query_1 = previous_queries[0]
    query_1


@app.cell
def _(previous_queries):
    query_2 = previous_queries[1]
    query_2


@app.cell
def _(previous_queries):
    query_3 = previous_queries[2]
    query_3


if __name__ == "__main__":
    app.run()

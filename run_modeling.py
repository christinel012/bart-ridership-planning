"""Fit, validate, and test DBRK hourly exit forecasts on the prepared BART data."""

import json
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor

from prepare_data import select_fold


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUTPUT = ROOT / "modeling_outputs"
SCOPE = "staffing_hours"
SEED = 242
KEY = ["fold", "timestamp"]
CALENDAR_CATEGORIES = ["hour", "day_of_week", "month"]
PLANNING_COLUMNS = [
    "timestamp", "forecast_issue_time", "fold", "date", "shift", "planning_day_ready",
]
ESTIMATORS = {
    "linear_regression": LinearRegression,
    "cart": DecisionTreeRegressor,
    "random_forest": RandomForestRegressor,
    "gradient_boosting": GradientBoostingRegressor,
}


def model_candidates(features):
    redundant_calendar = {"hour_sin", "hour_cos", "dow_sin", "dow_cos", "is_weekend"}
    encoded_features = [feature for feature in features if feature not in redundant_calendar]
    return {
        "weekday_hour_mean": [{"features": ["day_of_week", "hour"], "params": {}}],
        "last_week": [{"features": ["lag_168h"], "params": {}}],
        "linear_regression": [
            {"features": features, "params": {"fit_intercept": True}},
            {
                "features": encoded_features,
                "params": {"fit_intercept": True},
                "one_hot": {
                    "columns": CALENDAR_CATEGORIES,
                    "drop": "first",
                    "handle_unknown": "ignore",
                },
            },
        ],
        "cart": [
            {
                "features": features,
                "params": {
                    "criterion": "squared_error", "max_depth": depth,
                    "min_samples_leaf": leaf, "random_state": SEED,
                },
            }
            for depth, leaf in product([4, 8, None], [5, 15, 35])
        ],
        "random_forest": [
            {
                "features": features,
                "params": {
                    "n_estimators": 150, "max_depth": depth, "min_samples_leaf": leaf,
                    "max_features": max_features, "random_state": SEED, "n_jobs": 1,
                },
            }
            for depth, leaf, max_features in product([10, None], [3, 12], [0.7, 1.0])
        ],
        "gradient_boosting": [
            {
                "features": features,
                "params": {
                    "n_estimators": trees, "learning_rate": rate, "max_depth": depth,
                    "min_samples_leaf": 10, "loss": loss, "random_state": SEED,
                },
            }
            for loss, depth, (trees, rate) in product(
                ["squared_error", "huber"], [2, 3], [(150, 0.07), (300, 0.03)]
            )
        ],
    }


def fit_and_predict(model, settings, train, inputs):
    feature_columns = settings["features"]
    x = inputs[feature_columns]
    if model == "weekday_hour_mean":
        means = train.groupby(feature_columns)["exits"].mean()
        prediction = means.reindex(pd.MultiIndex.from_frame(x)).to_numpy()
    elif model == "last_week":
        prediction = x["lag_168h"].to_numpy()
    else:
        estimator = ESTIMATORS[model](**settings["params"])
        if "one_hot" in settings:
            categories = settings["one_hot"]
            encoder = OneHotEncoder(
                drop=categories["drop"], handle_unknown=categories["handle_unknown"]
            )
            transform = ColumnTransformer(
                [("calendar", encoder, categories["columns"])], remainder="passthrough"
            )
            estimator = make_pipeline(transform, estimator)
        estimator.fit(train[feature_columns], train["exits"])
        prediction = estimator.predict(x)

    if not np.isfinite(prediction).all():
        raise ValueError(f"{model} produced a non-finite prediction.")
    return np.maximum(prediction, 0.0)


def metric_rows(model, stage, fold_errors):
    pooled = np.concatenate(list(fold_errors.values()))
    return [
        {
            "model": model,
            "stage": stage,
            "fold": fold,
            "n": len(errors),
            "mae": float(np.abs(errors).mean()),
            "rmse": float(np.sqrt(np.square(errors).mean())),
        }
        for fold, errors in [*fold_errors.items(), ("pooled", pooled)]
    ]


def metric_order(metrics):
    return metrics["mae"], metrics["rmse"]


def select_settings(hourly, validation_folds, features):
    development = hourly.loc[hourly.index < validation_folds["evaluation_end_exclusive"].max()]
    splits = {
        fold: select_fold(development, definition, scope=SCOPE)
        for fold, definition in validation_folds.iterrows()
    }
    selected, search, metrics = {}, {}, []
    for model, candidates in model_candidates(features).items():
        candidate_metrics = []
        for candidate in candidates:
            # Each candidate sees the exact same validation rows within each fold.
            errors = {
                fold: fit_and_predict(model, candidate, train, evaluation[features])
                - evaluation["exits"].to_numpy()
                for fold, (train, evaluation) in splits.items()
            }
            candidate_metrics.append(metric_rows(model, "validation", errors))

        # min preserves declared candidate order if both metrics tie exactly.
        best = min(range(len(candidates)), key=lambda n: metric_order(candidate_metrics[n][-1]))
        selected[model] = candidates[best]
        search[model] = [
            {
                **candidate,
                "mae": rows[-1]["mae"],
                "rmse": rows[-1]["rmse"],
                "n": rows[-1]["n"],
            }
            for candidate, rows in zip(candidates, candidate_metrics)
        ]
        metrics.extend(candidate_metrics[best])
        print(f"Selected {model} (pooled validation MAE {candidate_metrics[best][-1]['mae']:.2f})",
              flush=True)

    recommendation = min(
        (row for row in metrics if row["fold"] == "pooled"), key=metric_order
    )["model"]
    return {
        "target": "DBRK recorded exits per hour, 08:00–19:59",
        "scope": SCOPE,
        "approved_features": features,
        "validation_folds": list(splits),
        "selection_order": ["pooled validation MAE", "pooled validation RMSE", "declared order"],
        "recommended_model_by_validation": recommendation,
        "missing_data": "Shared complete-feature mask and positive observed labels for scoring. "
                        "No imputation. Forecast every test hour with all approved features.",
        "negative_predictions": "Clip to zero before scoring or export.",
        "models": selected,
        "validation_search": search,
    }, metrics


def check_prediction_grid(predictions, expected_hours, models):
    key = [*KEY, "model"]
    if predictions.duplicated(key).any():
        raise ValueError("Duplicate fold/timestamp/model predictions.")
    if set(predictions["model"]) != set(models):
        raise ValueError("The prediction file must contain every model.")
    expected = pd.MultiIndex.from_frame(expected_hours[KEY]).sort_values()
    for model, rows in predictions.groupby("model"):
        actual = pd.MultiIndex.from_frame(rows[KEY]).sort_values()
        if not actual.equals(expected):
            raise ValueError(f"{model} has a different set of forecast or scoring hours.")
    values = predictions["predicted_exits"].to_numpy()
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Predictions must be finite and nonnegative.")


def forecast_tests(hourly, planning, test_folds, frozen):
    features = frozen["approved_features"]
    models = frozen["models"]
    complete = planning[features].notna().all(axis=1)
    daily = planning.assign(complete=complete).groupby(["fold", "date"])["complete"]
    ready = daily.transform("size").eq(12) & daily.transform("all")
    if not complete.equals(planning["features_complete"]) or not ready.equals(
        planning["planning_day_ready"]
    ):
        raise ValueError("Planning flags disagree with the approved feature coverage.")
    if planning.duplicated(KEY).any() or set(planning["fold"]) != set(test_folds.index):
        raise ValueError("Planning inputs must have unique hours and span both test folds.")

    predictions = []
    for fold, definition in test_folds.iterrows():
        # Slice before selecting training rows so test-day eligibility cannot affect forecasts.
        history = hourly.loc[hourly.index < definition["fit_time"]]
        train, _ = select_fold(history, definition, scope=frozen["scope"])
        block = planning.loc[complete & planning["fold"].eq(fold)]
        for model, settings in models.items():
            values = fit_and_predict(model, settings, train, block[features])
            predictions.append(block[PLANNING_COLUMNS].assign(model=model, predicted_exits=values))
        print(f"Forecast {len(block)} hours for {fold} with all six methods", flush=True)

    result = pd.concat(predictions, ignore_index=True).sort_values([*KEY, "model"])
    check_prediction_grid(result, planning.loc[complete], models)
    return result


def score_tests(predictions, planning, outcomes, models):
    coverage = planning[KEY].merge(
        outcomes[KEY], on=KEY, how="outer", validate="one_to_one", indicator=True
    )
    if not coverage["_merge"].eq("both").all():
        raise ValueError("Planning and outcomes must cover the same test fold/timestamp keys.")
    observed = outcomes["actual_exits"].notna()
    actual = outcomes.loc[observed, "actual_exits"].to_numpy()
    if not np.isfinite(actual).all() or (actual <= 0).any():
        raise ValueError("Observed test exits must be finite and positive.")

    revealed = predictions.merge(
        outcomes[[*KEY, "actual_exits", "outcome_day_complete"]],
        on=KEY, how="left", validate="many_to_one",
    )
    revealed["eligible_staffing_day"] = (
        revealed["planning_day_ready"] & revealed.pop("outcome_day_complete")
    )
    scored = revealed.loc[revealed["actual_exits"].notna()]
    expected_keys = planning.loc[planning["features_complete"], KEY].merge(
        outcomes.loc[observed, KEY], on=KEY, validate="one_to_one"
    )
    check_prediction_grid(scored, expected_keys, models)

    metrics = []
    for model, rows in scored.groupby("model", sort=False):
        errors = {
            fold: (block["predicted_exits"] - block["actual_exits"]).to_numpy()
            for fold, block in rows.groupby("fold")
        }
        metrics.extend(metric_rows(model, "test", errors))
    return revealed, metrics


def main():
    features = json.loads((DATA / "feature_columns.json").read_text())
    folds = pd.read_csv(
        DATA / "folds.csv",
        parse_dates=["train_start", "train_end_exclusive", "evaluation_start",
                     "evaluation_end_exclusive", "fit_time"],
    ).set_index("fold")
    hourly = pd.read_csv(DATA / "hourly.csv", index_col="timestamp", parse_dates=["timestamp"])
    validation_folds = folds.loc[folds["evaluation_role"].eq("validation")]
    test_folds = folds.loc[folds["evaluation_role"].eq("test")]
    settings, validation_metrics = select_settings(hourly, validation_folds, features)

    OUTPUT.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as temporary:
        # Stage the outputs so an interrupted run does not replace completed files.
        staging = Path(temporary)
        settings_path = staging / "selected_settings.json"
        settings_path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        frozen = json.loads(settings_path.read_text(encoding="utf-8"))

        planning = pd.read_csv(
            DATA / "test_planning_inputs.csv", parse_dates=["timestamp", "forecast_issue_time"]
        )
        predictions = forecast_tests(hourly, planning, test_folds, frozen)
        timestamp_format = "%Y-%m-%d %H:%M:%S"
        predictions.to_csv(
            staging / "test_predictions_for_planning.csv", index=False, date_format=timestamp_format
        )

        # Reveal actual exits only after the planning forecasts are fixed and saved.
        outcomes = pd.read_csv(DATA / "test_outcomes.csv", parse_dates=["timestamp"])
        revealed, test_metrics = score_tests(predictions, planning, outcomes, frozen["models"])
        revealed.to_csv(staging / "test_predictions.csv", index=False, date_format=timestamp_format)
        pd.DataFrame(validation_metrics + test_metrics).to_csv(staging / "metrics.csv", index=False)
        for artifact in staging.iterdir():
            artifact.replace(OUTPUT / artifact.name)

    print(f"Saved modeling results in {OUTPUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()

import json
import os
from pathlib import Path

from pydantic import BaseModel, FiniteFloat


class Trial(BaseModel):
    baseline: dict[int, FiniteFloat]
    variant: dict[int, FiniteFloat]


def record(run, trial, folder="state", source="User supplied measurements"):
    if run.get("decision") != "approved":
        raise ValueError("Approval required")
    plan = run["plan"]
    seeds = set(plan["seeds"])
    if set(trial.baseline) != seeds or set(trial.variant) != seeds:
        raise ValueError("Provide both arms for every planned seed")
    diffs = [trial.variant[i] - trial.baseline[i] for i in sorted(seeds)]
    change = sum(diffs) / len(seeds)
    result = dict(
        thread=run["thread"],
        metric=plan["metric"],
        delta=change,
        improved=change > 0 if plan["direction"] == "higher" else change < 0,
        measurements=trial.model_dump(),
        source=source,
    )
    if os.getenv("MLFLOW_TRACKING_URI"):
        import mlflow

        with mlflow.start_run(run_name=run["thread"]):
            mlflow.log_params(plan)
            mlflow.log_metric("mean_change", change)
            mlflow.log_dict(result, "measurements.json")
    with (Path(folder) / "trials.jsonl").open("a") as f:
        f.write(json.dumps(result) + "\n")
    return result

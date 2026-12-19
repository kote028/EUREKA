"""Integration test of the approval gate, sandbox and MLflow file store."""

import json
import os
import tempfile
from pathlib import Path

from eureka.discovery import design
from eureka.sandbox import execute_trial


def check():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ENABLE_CORA"] = "1"
        os.environ["MLFLOW_TRACKING_URI"] = (Path(tmp) / "mlruns").as_uri()
        import mlflow

        test_run = dict(
            thread="integration-test",
            plan=design(dict(task="node classification", method="attention")),
            decision="approved",
        )
        try:
            execute_trial(test_run, False, tmp)
        except ValueError:
            pass
        else:
            raise AssertionError("missing execution permission")
        result = execute_trial(test_run, True, tmp)
        run = mlflow.last_active_run()
        assert (
            run.info.status == "FINISHED"
            and run.data.metrics["mean_change"] == result["delta"]
        )
        result.update(mlflow_status=run.info.status, protocol=test_run["plan"])
        Path("results/cora.json").write_text(json.dumps(result, indent=2))
        print(result)


if __name__ == "__main__":
    import subprocess

    try:
        check()
    except subprocess.CalledProcessError as e:
        print(e.stderr)
        raise

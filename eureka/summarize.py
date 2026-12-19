import json
import statistics
from pathlib import Path


def summarize():
    runs = json.load(open("results/links.json"))["runs"]
    cols = ["MRR", "Hits1", "Hits3", "Hits10", "AUROC", "AP"]
    lines = [
        "# Temporal results",
        "",
        f"Closed vocabulary of {runs[0]['nodes']} concepts, {runs[0]['train']} training pairs, {runs[0]['validation']['n']} validation and {runs[0]['test']['n']} test positives. Values are means ± sample SD across seeds for learned models.",
        "",
    ]
    for split in ("validation", "test"):
        lines.extend(
            [
                "## " + split.title(),
                "",
                "|Model|" + "|".join(cols) + "|",
                "|---|" + "---:|" * len(cols),
            ]
        )
        for model in dict.fromkeys(r["model"] for r in runs):
            row = [model]
            for key in cols:
                vals = [r[split][key] for r in runs if r["model"] == model]
                row.append(
                    f"{statistics.mean(vals):.3f}"
                    + (f" ± {statistics.stdev(vals):.3f}" if len(vals) > 1 else "")
                )
            lines.append("|" + "|".join(row) + "|")
        lines.append("")
    Path("results/links.md").write_text("\n".join(lines))


if __name__ == "__main__":
    summarize()

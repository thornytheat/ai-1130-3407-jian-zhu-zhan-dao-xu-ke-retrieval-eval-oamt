from .contracts import GradedGain
from math import log2


def calculate(request: GradedGain) -> dict:
    aligned = request.aligned
    depth = request.depth

    def gain(grades):
        return sum(
            (2**grade - 1) / log2(index + 2) for index, grade in enumerate(grades)
        )

    metrics = []
    for row in aligned:
        judgments = row["grades"]
        ideal = gain(sorted(judgments.values(), reverse=True)[:depth])
        docs = row["docs"][:depth]
        achieved = gain([judgments.get(doc, 0) for doc in docs])
        metrics.append(
            {
                "query": row["query"],
                "district": row["district"],
                "ndcg": round(achieved / ideal, 6) if ideal else None,
                "unknown": sum(doc not in judgments for doc in docs),
                "submitted": row["submitted"],
            }
        )
    return {"metrics": metrics}


def make_graded_gain_receipt(request: GradedGain, output: dict) -> dict:
    if not (all(r["ndcg"] is None or 0 <= r["ndcg"] <= 1 for r in output["metrics"])):
        raise ValueError("graded_gain 结果无法与业务输入对账")
    return {
        "measured": sum(r["ndcg"] is not None for r in output["metrics"]),
        "metric_at_k": request.depth,
        "no_positive_annotations": [
            r["query"] for r in output["metrics"] if r["ndcg"] is None
        ],
        "unjudged_returned_count": sum(r["unknown"] for r in output["metrics"]),
        "scored_zero_quality": [
            r["query"] for r in output["metrics"] if r["ndcg"] == 0
        ],
        "perfect_rankings": [r["query"] for r in output["metrics"] if r["ndcg"] == 1],
        "achieved_gain_floor": min(
            (r["ndcg"] for r in output["metrics"] if r["ndcg"] is not None),
            default=None,
        ),
    }

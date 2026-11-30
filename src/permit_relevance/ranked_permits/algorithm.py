from .contracts import RankedPermits


def calculate(request: RankedPermits) -> dict:
    rankings = request.rankings
    gold = request.gold
    depth = request.depth
    submitted = {row["query"]: row["docs"] for row in rankings}
    aligned = []
    for row in gold:
        query = row["query"]
        docs = list(dict.fromkeys(submitted.get(query, [])))[:depth]
        aligned.append(row | {"docs": docs, "submitted": query in submitted})
    missing = sorted(row["query"] for row in aligned if not row["submitted"])
    unknown = sorted(set(submitted) - {row["query"] for row in gold})
    return {
        "aligned": aligned,
        "missing_rankings": missing,
        "unknown_rankings": unknown,
    }


def make_ranked_permits_receipt(request: RankedPermits, output: dict) -> dict:
    if not (len(output["aligned"]) == len(request.gold)):
        raise ValueError("ranked_permits 结果无法与业务输入对账")
    return {
        "unranked": len(output["missing_rankings"]),
        "requested_at_k": request.depth,
        "projected_hits_by_query": {
            r["query"]: len(r["docs"]) for r in output["aligned"]
        },
        "submitted_empty_queries": [
            r["query"] for r in output["aligned"] if r["submitted"] and not r["docs"]
        ],
        "unregistered_searches": output["unknown_rankings"],
        "dropped_repeat_doc_refs": {
            r["query"]: len(r["docs"]) - len(set(r["docs"])) for r in request.rankings
        },
        "largest_raw_return_count": max(
            (len(r["docs"]) for r in request.rankings), default=0
        ),
    }

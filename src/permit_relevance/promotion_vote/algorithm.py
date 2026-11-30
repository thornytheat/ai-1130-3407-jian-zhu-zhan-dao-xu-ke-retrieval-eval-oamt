from .contracts import PromotionVote


def calculate(request: PromotionVote) -> dict:
    districts = request.districts
    disagreements = request.disagreements
    version = request.version
    blockers = [
        {"district": row["district"], "reason": row["status"]}
        for row in districts
        if row["status"] != "pass"
    ]
    if not districts:
        blockers.append({"district": None, "reason": "no-gold-slice"})
    if disagreements:
        blockers.append({"district": None, "reason": "unresolved-judgments"})
    approved = not blockers
    return {
        "decision": "promote" if approved else "hold-version",
        "reason": "all-districts-passed" if approved else blockers[0]["reason"],
        "blockers": blockers,
        "handoff": {
            "index_version": version,
            "keep_previous": not approved,
            "review_districts": districts,
            "disputes": disagreements,
        },
    }


def make_promotion_vote_receipt(request: PromotionVote, output: dict) -> dict:
    if not (
        (output["decision"] == "promote")
        == (bool(request.districts) and not output["blockers"])
    ):
        raise ValueError("promotion_vote 结果无法与业务输入对账")
    return {
        "blocked": len(output["blockers"]),
        "index_campaign": request.version,
        "release_reasons": output["blockers"],
        "verified_regions": [
            r["district"] for r in request.districts if r["status"] == "pass"
        ],
        "contested_ground_truths": len(request.disagreements),
        "ranked_query_inventory": sum(r["queries"] for r in request.districts),
        "falls_back_to_live_index": output["handoff"]["keep_previous"],
    }

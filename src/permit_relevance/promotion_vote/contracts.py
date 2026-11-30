from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import TypedDict


POLICY = "逐片区列举阻断原因，只签发完全有验收证据的索引版本。"
STAGE = "promotion_vote"


class DistrictsValueItem(TypedDict):
    district: StrictStr
    ndcg: float
    queries: StrictInt
    scored: StrictInt
    status: StrictStr


class DisagreementsValueItem(TypedDict):
    doc: StrictStr
    query: StrictStr


class PromotionVote(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    districts: list[DistrictsValueItem]
    disagreements: list[DisagreementsValueItem]
    version: StrictStr

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (bool(self.version.strip())):
            raise ValueError("索引版本必填")
        if not (all(row["scored"] <= row["queries"] for row in self.districts)):
            raise ValueError("分片有分查询不能超过总数")
        if not (
            len({row["district"] for row in self.districts}) == len(self.districts)
        ):
            raise ValueError("每个施工片区仅接受一张验收件")
        if not (
            all(
                slice_value["status"] in ("needs-labels", "below-floor", "pass")
                for slice_value in self.districts
            )
        ):
            raise ValueError("推广意见仅支持已验收的片区状态")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> PromotionVote:
    try:
        return PromotionVote.model_validate(values)
    except ValidationError as error:
        issues = [
            dict(
                field=".".join(map(str, item["loc"])) or "business_data",
                kind=item["type"],
            )
            for item in error.errors(
                include_input=False, include_context=False, include_url=False
            )
        ]
        for item, issue in zip(error.errors(include_input=False), issues, strict=True):
            if not item["loc"]:
                issue["detail"] = item["msg"]
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = PromotionVote.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )

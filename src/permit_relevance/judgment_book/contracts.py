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


POLICY = "整理盲标相关性，每一查询保持唯一片区，不一致的文档标为分歧。"
STAGE = "judgment_book"


class LabelsValueItem(TypedDict):
    district: StrictStr
    doc: StrictStr
    grade: StrictInt
    query: StrictStr


class JudgmentBook(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    labels: list[LabelsValueItem]

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (
            all(0 <= r["grade"] <= 3 and r["query"] and r["doc"] for r in self.labels)
        ):
            raise ValueError("相关性等级为零至三且查询和文档键不能为空")
        if not (all(x["district"].strip() for x in self.labels)):
            raise ValueError("盲标施工许可的片区必须填写")
        if not (all(l["doc"].strip() and l["query"].strip() for l in self.labels)):
            raise ValueError("评测查询和许可关键词不能全为空白")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> JudgmentBook:
    try:
        return JudgmentBook.model_validate(values)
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
    model = JudgmentBook.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )

# 建筑占道许可检索评测 · 业务规格

处理不完整标注、去重排序及多级相关性，并核对施工区切片的放行条件。

市政档案搜索质检员使用 `result.decision` 处理占道施工许可相关性定级记录。最终交付为受最弱片区阈值约束的索引推广意见。

有效请求的业务拒绝在结果体保留原因与交接动作。格式错误返回 422。输入时间使用样例所列业务日序或相对分钟，窗口结束点采用各阶段声明的比较方式。运行凭证按规范化 UTF-8 JSON 计算摘要，可用 `verify` 核对。

## 决策阶段

### judgment_book

整理盲标相关性，每一查询保持唯一片区，不一致的文档标为分歧。

输入字段 `labels`。
  
对账字段 `gold.0.grades.A`、`gold.1.district`、`disagreements`。

### ranked_permits

保留去重后的前 K 名，区分没有提交排序和提交空结果。

输入字段 `rankings`、`gold`、`depth`。
  
对账字段 `aligned.0.docs`、`missing_rankings`。

### graded_gain

按等级计算折损累计增益。无正等级的查询单列，不将缺判误作满分。

输入字段 `aligned`、`depth`。
  
对账字段 `metrics.0.ndcg`、`metrics.1.unknown`。

### district_slices

按施工片区独立聚合有分查询，小样本或缺交排序需要补评。

输入字段 `metrics`、`floor`、`min_queries`。
  
对账字段 `districts.0.status`、`districts.1.district`、`districts.1.ndcg`。

### promotion_vote

逐片区列举阻断原因，只签发完全有验收证据的索引版本。

输入字段 `districts`、`disagreements`、`version`。
  
对账字段 `decision`、`handoff.keep_previous`、`blockers`。

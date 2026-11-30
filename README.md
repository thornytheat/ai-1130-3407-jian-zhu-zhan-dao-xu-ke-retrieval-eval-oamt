> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 建筑占道许可检索评测

市政档案搜索质检员用它处理占道施工许可相关性定级记录，取得受最弱片区阈值约束的索引推广意见。处理不完整标注、去重排序及多级相关性，并核对施工区切片的放行条件。

## 启动与演示

```bash
docker compose up -d --build --wait
docker compose exec -T app python -m permit_relevance.cli judge-release --summary
docker compose exec -T app python -m permit_relevance.cli judge-release --case exception --summary
docker compose exec -T app python -m permit_relevance.cli inspect judgment_book
docker compose exec -T app pytest -q
```

- 接口文档 `http://127.0.0.1:18286/docs`


调用 `/api/scenarios/regular` 或 `/api/scenarios/exception` 取业务单据，将其中的 `values` 原样 POST 到 `/api/run`。单独执行阶段时，可在接口文档里查看阶段契约。

CLI 的 `--input` 支持 JSON 文件与标准输入 `-`。`--stop-at` 可以在任一阶段停算。可将完整输出保存到文件，再执行 `verify <决策单路径> --input <原单据路径>` 核对。

运行 `compare <原单据路径> <修订单据路径>` 可以得到变更阶段和业务交接动作。HTTP 可将两份单据作为 `original` 和 `amendment` 提交给 `/api/compare`。

[业务规格](docs/SPEC.md)

# risk-draw-live 架构说明

## 模块分层与依赖方向

```
app.py / draw_router.py (HTTP 适配层，FastAPI)
          │
          ▼
     service.py (DrawService 领域状态机，零框架依赖)
          │
          ▼
     store.py (JsonStateStore 线程安全原子持久化)
          ▲
          │
     config.py (DrawSettings 唯一配置权威源)
```

## 状态所有权
- **状态真源**：`JsonStateStore` 管理的 JSON 状态文件（默认 `/data/risk_draw_nov_state.json`，可通过 `RISK_DRAW_DATA_DIR` 覆盖）。
- **损坏保护**：遇到损坏 JSON 时备份为 `.corrupt.<ts>` 并记录告警日志，绝不静默丢数据。
- **静态资源路径**：`DrawSettings` 自动兼容 `static/risk_draw/` 与仓库根目录。

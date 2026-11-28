# risk-draw-live 架构决策记录 (ADR)

## ADR-001: 领域状态机与 FastAPI 路由解耦
- **背景**：原 `draw_router.py` 将配置、文件锁存储、抽签规则与 FastAPI 路由耦合于单文件，且 `except Exception: pass` 会在文件损坏时静默丢失状态。
- **决策**：拆分为 `config.py`、`store.py`、`service.py`、`draw_router.py`（保留 `router` 及所有既有路径与响应契约）与 `app.py`。
- **防回归**：`scripts/arch_check.py` 强制检查单向依赖与零静默吞错。

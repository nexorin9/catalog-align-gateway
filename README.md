# 医保目录版本对齐引擎（Catalog Alignment Gateway）

## 产品定位

**面向医技系统的目录-字典协同追踪网关**

本产品为医院信息科、医保办和医务部提供医保目录版本与院内信息系统（HIS 药品字典、LIS 检验项目关联表）之间的版本对齐监控、漂移预警与审计追溯能力。在医保局发布新版本、月度对账或飞行检查时，提供可核对的举证材料。

## 目标用户

- **信息科（Primary）**：负责维护 HIS 药品字典与 LIS 关联表的版本同步
- **医保办（Secondary）**：负责医保对账、申诉与追回
- **医务部（Tertiary）**：负责监管合规与等级评审材料准备

## 核心功能

### M1 目录解析器
- 解析国家医保局目录 JSON，提取版本号、生效日期、品种列表
- 处理多版本并存（历史版+当前版+待生效版）
- 检测版本冲突并输出冲突清单

### M2 HIS 字典映射引擎
- 构建 HIS 药品字典 → 目录版本的映射关系
- 检测版本漂移（超前/滞后/未同步）
- 输出映射质量报告（覆盖率、未知率、冲突率）

### M3 LIS 检验项目关联映射
- 将 LIS 检验项目关联表映射到目录版本
- 跨系统漂移报告（哪些检验项目的药品关联版本滞后）

### M4 对齐监控引擎
- 四态状态机：ALIGNED / DRIFTED / UNKNOWN / SYNCING
- 漂移检测规则与严重度评分（1–5）
- 轮询调度器 + 紧急检查模式

### M5 预警与审计链
- 预警生成器：按科室/严重度过滤，写入 JSONL
- HMAC-SHA256 防篡改审计链
- 结构化审计日志归档（JSONL），支持按时间/版本范围查询

### M6 REST API（M5a）
- `GET /health` — 存活探针
- `GET /ready` — 就绪探针（SQLite 可写 + 目录可读 + HMAC 已配置）
- `GET /align/status` — 当前对齐状态
- `POST /align/check` — 触发立即对齐检查
- `GET /align/alerts` — 预警查询
- `GET /align/audit` — 审计时间线（飞检举证）
- `GET /align/config` — 当前配置查询
- `PATCH /align/config` — 运行时配置更新

### M7 CLI 工具（M5b）
- `align-cli check` — 触发立即对齐检查
- `align-cli status` — 查询当前对齐状态（不触发新检查）
- `align-cli report` — 生成 HTML/JSON 报告

### M8 报告生成器
- HTML 可视化报告（面向医务部/医保办）
- JSON 结构化报告（供 OA 系统集成）

## 技术栈

- **Python 3.11+**
- **FastAPI** — REST API
- **Typer** — CLI 工具
- **SQLite** — 持久化状态
- **cryptography** — HMAC-SHA256 审计链
- **Pydantic** — 数据模型
- **Jinja2** — HTML 报告模板
- **Docker** — 容器化部署

## 快速开始

### 方式一：Docker 部署（推荐）

```bash
# 构建镜像
docker build -t catalog-align-gateway .

# 启动服务
docker-compose up -d

# 检查服务状态
curl http://127.0.0.1:8000/health
```

### 方式二：本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 复制并配置环境变量
cp config/.env.example .env
# 编辑 .env，填入真实路径和密钥

# 启动 API 服务
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# 或使用 CLI
align-cli --config config/catalog_config.yaml check --catalog data/sample_catalog.json --his-dict data/sample_his_dict.json
```

## 目录结构

```
catalog-align-gateway/
├── src/
│   ├── models/          # Pydantic 数据模型（M1/M2）
│   ├── parsers/          # 目录解析器（M1）
│   ├── mappers/          # HIS/LIS 映射引擎（M2）
│   ├── engine/           # 对齐监控引擎（M3）
│   ├── audit/            # 预警生成器 + HMAC 审计链（M4）
│   ├── api/              # FastAPI 主应用 + 路由（M5a）
│   ├── cli/              # Typer CLI（M5b）
│   └── reports/          # 报告生成器（M8）
├── config/
│   ├── .env.example      # 环境变量模板
│   └── catalog_config.yaml  # 应用配置
├── data/                 # 样例数据
│   ├── sample_catalog.json
│   ├── sample_his_dict.json
│   └── sample_lis_mapping.json
├── tests/                # 测试套件
├── templates/            # Jinja2 报告模板
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## API 文档

启动服务后访问：`http://<host>:8000/docs` 查看 Swagger UI。

## 配置说明

### 环境变量（.env）

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `CATALOG_JSON_PATH` | 国家医保局目录 JSON 路径 | `/data/catalog.json` |
| `HIS_DICT_PATH` | HIS 药品字典快照路径 | `/data/his_dict.json` |
| `LIS_MAPPING_PATH` | LIS 检验项目关联表路径 | `/data/lis_mapping.json` |
| `SQLITE_PATH` | SQLite 数据库路径 | `/data/align.db` |
| `HMAC_KEY` | HMAC 签名密钥（生产环境请替换） | `changeme` |
| `API_KEY` | API 鉴权密钥（生产环境请替换） | `changeme` |
| `JWT_SECRET` | JWT 鉴权密钥（生产环境请替换） | `changeme` |

### 应用配置（catalog_config.yaml）

```yaml
alert_thresholds:
  drift_severity_mapping:
    1: info
    2: warning
    3: warning
    4: error
    5: critical

polling_interval_seconds: 3600   # 默认轮询间隔（秒）
default_catalog_version: "v2026a"  # 默认目录版本
```

## 最小数据契约

**输入：**
- 国家医保局目录 JSON（含版本号、品种编码、适应症限制、报销比例）
- HIS 药品字典快照（含 drug_id、drug_name、catalog_version_tag）
- LIS 检验项目关联表（含 test_code、drug_code、mapping_version）

**输出：**
- 对齐状态报告（JSON）
- 预警记录（JSONL）
- 审计链路（JSONL）
- HTML 可视化报告

## 合规与安全

- API 鉴权支持 API Key 或 JWT 模式（stub 实现，生产环境请替换真实密钥）
- HMAC-SHA256 审计链确保版本切换操作不可篡改
- 审计日志支持飞检举证

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
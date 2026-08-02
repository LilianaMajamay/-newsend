# 🎯 新闻推送系统 v2.1 (模块化版本)

一个高性能、模块化的新闻爬取、分析和推送系统，支持即时推送和定时推送，使用 AI 智能分析新闻影响。

系统自动从新浪财经 7x24 抓取最新财经资讯，通过关键词分类与多维度评分（1-5星）评估新闻重要性：4星及以上的重要新闻即时推送到微信，其余新闻每 5 分钟汇总推送；AI（DeepSeek）分析每条新闻对 A股市场的影响，并将结果持久化到本地 SQLite 数据库。

## ✨ 主要特性

- 🏗️ **模块化架构**: 清晰的代码结构，易于维护和扩展
- ⚡ **即时推送**: 检测并推送重要新闻（4星及以上）
- ⏰ **定时推送**: 每5分钟汇总推送新闻（从数据库读取，链路完整）
- 🤖 **AI智能分析**: 使用 DeepSeek（deepseek-v4-flash）分析新闻对A股市场的影响
- 📊 **新闻分类**: 自动分类为政治、经济、社会、文化、科技新闻
- ⭐ **重要性评级**: 1-5星重要性评级系统
- 💾 **智能缓存**: 内存缓存 + 数据库唯一键双重去重
- 🗄️ **轻量数据库**: SQLite 单文件存储，零外部依赖，自动建表
- 🛡️ **容错处理**: 进程自动重启、AI 失败降级本地分析
- 📝 **统一日志**: 控制台 + 每日滚动文件，带进程信息
- 🔐 **密钥管理**: 所有密钥支持环境变量 / `.env` 覆盖

## 🧰 技术栈

- **Python 3.11+**，`multiprocessing` 多进程 + 队列流水线
- **SQLite**（标准库 `sqlite3`，WAL 并发模式），单文件零依赖
- **DeepSeek AI**（HTTP 直连，`deepseek-v4-flash`）
- **WxPusher** 微信推送
- **requests / jieba / uv / pytest / ruff**

## 🏗️ 模块化架构

```
newssend/
├── src/                    # 源代码目录
│   ├── core/              # 核心功能模块
│   │   ├── news_classifier.py    # 新闻分类和重要性评估
│   │   └── cache_manager.py      # 缓存管理
│   ├── analyzers/         # 新闻分析模块
│   │   ├── ai_analyzer.py        # DeepSeek AI 分析器（HTTP直连）
│   │   └── local_analyzer.py     # 本地分析器（降级备用）
│   ├── pushers/           # 消息推送模块
│   │   ├── wxpusher_client.py    # WxPusher客户端
│   │   └── push_manager.py       # 推送管理器
│   ├── database/          # 数据库操作模块
│   │   └── db_manager.py         # 数据库管理器
│   ├── utils/             # 工具函数模块
│   │   ├── text_utils.py         # 文本处理工具
│   │   ├── time_utils.py         # 时间处理工具
│   │   └── logger.py             # 统一日志
│   ├── workers/           # 工作进程模块
│   │   ├── base_worker.py        # 工作进程基类
│   │   ├── news_crawler_worker.py
│   │   ├── news_processor_worker.py
│   │   ├── ai_analysis_worker.py
│   │   └── scheduled_push_worker.py
│   └── crawlers/          # 新闻爬取模块
│       ├── base_crawler.py       # 爬虫基类
│       └── news_crawler.py       # 新浪财经7x24 爬虫
├── tests/                 # pytest 单元测试
├── config.py              # 配置文件（支持环境变量覆盖）
├── data/                  # SQLite 数据库文件（自动生成，已忽略）
├── main.py               # 主程序入口
└── start.py              # 启动脚本
```

## 🔄 数据流

```
┌────────────┐  队列  ┌──────────────┐        ┌───────────┐
│ 爬虫进程    │───────▶│ 处理进程       │──4星+──▶│ AI分析/推送 │──▶ 微信
│ 即时10s    │        │ 分类+评级+去重  │        └───────────┘
│ 定时5min   │        └──────┬───────┘
└────────────┘               │ 2星+ 入队
                             ▼
                    ┌────────────────┐
                    │ AI分析进程(批量) │──▶ 定时推送进程 ──▶ 微信
                    └────────────────┘
                         所有结果落库 SQLite（data/news.db）
```

## 🚀 快速开始

### 1. 环境准备

确保你的系统已安装 Python 3.11+，然后安装依赖：

```bash
# 使用uv（推荐）
uv sync

# 或使用pip
pip install -r requirements.txt
```

### 2. 配置设置

编辑 `config.py` 或复制 `.env.example` 为 `.env` 后修改（`.env` 优先级更高）：

```bash
cp .env.example .env
```

```ini
# .env 示例
WXPUSHER_TOKEN=你的WxPusher Token
WXPUSHER_UID=你的WxPusher UID
DEEPSEEK_API_KEY=你的DeepSeek API Key
AI_MODEL=deepseek-v4-flash
SQLITE_DB_PATH=data/news.db
```

所有密钥类配置均可通过环境变量覆盖，`config.py` 中的默认值仅作兜底。

### 3. 系统测试

```bash
# 运行全部单元测试（39 个用例）
python -m pytest

# 静态检查
ruff check .

# 运行系统功能冒烟测试
python start.py --test
```

### 4. 运行系统

```bash
# 方式1：使用启动脚本（推荐）
python start.py

# 方式2：直接运行主程序
python main.py

# 查看配置信息
python start.py --config
```

## 📊 功能模块说明

### 核心模块 (src/core/)
- **新闻分类器**: 自动识别新闻类型（政治、经济、社会、文化、科技）
- **重要性评估**: 基于多维度算法评估新闻重要性（1-5星）
- **缓存管理器**: 统一管理推送缓存、AI分析缓存、推送冷却

### 分析模块 (src/analyzers/)
- **AI分析器**: 通过 HTTP 直连 DeepSeek（deepseek-v4-flash），分析新闻对 A股市场的影响，带缓存、超时和本地降级
- **本地分析器**: 关键词分析，作为 AI 失败的备选方案

### 推送模块 (src/pushers/)
- **WxPusher客户端**: 封装微信推送（文本/HTML/Markdown）
- **推送管理器**: 处理即时推送和定时推送逻辑

### 数据库模块 (src/database/)
- **数据库管理器**: SQLite 单文件存储（默认 `data/news.db`），首次连接自动建表
- 提供新闻存取、板块数据、跨进程去重（`is_news_exists`）、时段查询（`get_news_in_timerange`）
- WAL 模式 + 自动提交，支持多进程并发读写

### 工作进程 (src/workers/)
- **BaseWorker**: `multiprocessing.Process` 基类，支持优雅停止
- **NewsCrawlerWorker**: 即时（默认10秒）/ 定时（默认5分钟）爬取
- **NewsProcessorWorker**: 分类评级、去重、即时推送、AI 队列投递
- **AIAnalysisWorker**: 批量/单条 AI 分析，结果实时落库
- **ScheduledPushWorker**: 每5分钟从数据库汇总推送
- 主进程会监控各进程健康状态，异常退出时自动重启（默认最多5次）

### 日志 (src/utils/logger.py)
- 统一输出到控制台和 `logs/newssend.log`（每日轮转，保留14天）
- 每条日志带时间戳、级别、进程名与 PID，便于多进程排查

## 📋 新闻分类和评级

### 新闻分类
- 🏛️ **政治新闻**: 政府政策、外交事务、政治事件
- 💰 **经济新闻**: 股市、金融、企业、经济政策
- 👥 **社会新闻**: 民生、教育、医疗、社会事件
- 🎭 **文化新闻**: 娱乐、艺术、体育、文化活动
- 🔬 **科技新闻**: 科技创新、产品发布、技术突破
- 📄 **其他新闻**: 未分类的其他新闻

### 重要性评级
- ⭐ **1星**: 普通新闻
- ⭐⭐ **2星**: 一般重要新闻
- ⭐⭐⭐ **3星**: 重要新闻
- ⭐⭐⭐⭐ **4星**: 非常重要新闻（触发即时推送）
- ⭐⭐⭐⭐⭐ **5星**: 极其重要新闻（触发即时推送）

## 🔧 配置参数

所有参数均支持环境变量覆盖（见 `.env.example`）：

```python
# 推送控制
INSTANT_PUSH_COOLDOWN = 30      # 即时推送冷却时间（秒）
INSTANT_PUSH_THRESHOLD = 4      # 即时推送的重要性阈值
SCHEDULED_PUSH_THRESHOLD = 2    # 定时推送的重要性阈值
CACHE_EXPIRE_TIME = 3600        # 推送去重缓存过期时间（秒）

# AI分析
AI_MODEL = "deepseek-v4-flash"  # DeepSeek 模型
AI_MAX_TOKENS = 300             # 限制输出长度
AI_TIMEOUT = 10                 # 单次请求超时（秒）
AI_BATCH_SIZE = 5               # 批量分析大小
AI_BATCH_TIMEOUT = 30           # 批量分析超时（秒）
AI_ANALYSIS_THREADS = 3         # AI分析并发线程数
AI_CACHE_EXPIRE_TIME = 7200     # AI缓存过期时间（秒）

# 功能开关
ENABLE_AI_CACHE = True          # 启用AI分析缓存
ENABLE_LOCAL_ANALYSIS = True    # 启用本地分析降级
ENABLE_BATCH_ANALYSIS = True    # 启用批量分析
ENABLE_FAST_PUSH = False        # True=即时推送不等待AI（更快）；False=等待AI（默认）

# 进程守护
WORKER_MAX_RESTARTS = 5         # 单个进程最大自动重启次数
WORKER_CHECK_INTERVAL = 10      # 健康检查间隔（秒）

# 日志
LOG_DIR = "logs"                # 日志目录
LOG_LEVEL = "INFO"              # 日志级别
```

## 🧪 测试和验证

```bash
# 运行全部单元测试
python -m pytest

# 运行系统冒烟测试（爬虫/分类/数据库）
python start.py --test

# 单独测试新浪7x24爬虫
python test_sina_7x24.py
```

## 🔧 故障排除

### 常见问题

1. **模块导入失败**
   ```bash
   # 确保在项目根目录运行
   cd /path/to/newssend
   python main.py
   ```

2. **数据库连接失败**
   - 确认 `data/` 目录可写，或通过 `SQLITE_DB_PATH` 指定其他路径
   - 检查磁盘空间与文件权限
   - 首次连接会自动建库建表，无需手工初始化

3. **AI分析失败**
   - 检查 `DEEPSEEK_API_KEY` 与 `AI_MODEL` 是否正确
   - 确认网络连接正常
   - 查看 API 配额是否充足
   - 启用 `ENABLE_LOCAL_ANALYSIS` 可保证降级可用

4. **推送失败**
   - 检查 WxPusher Token 和 UID
   - 确认网络连接正常

### 日志监控

运行日志输出到控制台与 `logs/newssend.log`：
- 系统状态统计（每 `STATS_INTERVAL` 秒）
- 工作进程异常与自动重启记录
- 队列状态与处理成功/失败信息

## 📈 性能优化

### 硬件建议
- **CPU**: 4核及以上
- **内存**: 4GB及以上
- **存储**: SSD推荐
- **网络**: 稳定的互联网连接

### 参数调优
- 根据 CPU 核数调整 `AI_ANALYSIS_THREADS`
- 根据网络状况调整 `AI_TIMEOUT` 与 `CRAWL_TIMEOUT`
- 新闻量大时增大 `AI_BATCH_SIZE`

## 🔮 开发计划

- [x] 完善工作进程模块（自动重启与健康监控）
- [x] 实现具体的新闻爬虫（新浪财经7x24）
- [x] AI分析结果落库
- [x] 数据库唯一键跨进程去重
- [x] 数据库轻量化（MySQL → SQLite）
- [ ] 添加 Web 管理界面
- [ ] 支持更多推送渠道
- [ ] 增加监控和告警功能
- [ ] 支持分布式部署

## 📄 许可证

本项目采用 MIT 许可证。

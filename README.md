# py-tiny-claw

AI 智能体开发基础课程项目：一个带工具调用能力的轻量级 Agent，支持飞书机器人和终端两种运行模式。

## 功能

- **ReAct 推理循环**：思考 → 调工具 → 再推理
- **四种原语工具**：read_file、write_file、edit_file、bash
- **并发执行**：只读工具自动并发，涉写工具串行执行
- **双模式运行**：
  - `terminal` — 终端对话，适合本地调试
  - `feishu` — 飞书机器人，多人实时协作

## 项目结构

```
py-tiny-claw/
├── cmd/claw/main.py              # 入口（RUN_MODE 切换）
├── internal/
│   ├── engine/
│   │   ├── reporter.py           # Reporter 抽象基类
│   │   ├── terminal_reporter.py  # 终端汇报员
│   │   └── loop.py               # Agent 引擎核心
│   ├── feishu/bot.py             # 飞书机器人 + FeishuReporter
│   ├── provider/                 # 大模型适配层
│   ├── schema/                   # 消息格式
│   └── tools/                    # read / write / edit / bash
└── requirements.txt
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 终端模式（默认）

```powershell
$env:DEEPSEEK_API_KEY="你的API Key"
python cmd/claw/main.py
```

### 飞书模式

1. 在 [飞书开放平台](https://open.feishu.cn/) 创建机器人，开通 `im:message`、`im:message:send_as_bot`、`im:message.p2p_msg:readonly`、`im:message.group_at_msg:readonly` 四个权限
2. 配置环境变量，把 `main.py` 里的 `RUN_MODE` 改成 `"feishu"`

```powershell
$env:DEEPSEEK_API_KEY="你的API Key"
$env:FEISHU_APP_ID="你的App ID"
$env:FEISHU_APP_SECRET="你的App Secret"
python cmd/claw/main.py
```

## 实验报告

| 实验 | 报告 |
|------|------|
| 飞书集成 | [飞书集成实验报告.md](飞书集成实验报告.md) |
| 终端模式 | [Terminal终端模式实验报告.md](Terminal终端模式实验报告.md) |

## 环境变量

| 变量 | terminal | feishu |
|------|----------|--------|
| `DEEPSEEK_API_KEY` | ✅ | ✅ |
| `FEISHU_APP_ID` | — | ✅ |
| `FEISHU_APP_SECRET` | — | ✅ |

> 密钥只配置在环境变量里，不要写进代码。

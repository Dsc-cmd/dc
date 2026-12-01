# AI 智能体开发基础实验报告要求

> **课程名称：** AI 智能体开发基础
> **实验名称：** 终端模式：换个汇报员 TerminalReporter
> **建议时长：** 2 课时

---

## 一、实验目的

1. 理解 **I/O 解耦**：引擎只认 `Reporter` 规定的 4 个方法，换一个汇报员就换一种用法，引擎代码一行不用改。
2. 能够按 `Reporter` 抽象类的 4 个方法实现 `TerminalReporter`，把引擎的运行过程打印到终端。
3. 掌握终端显示的处理：参数中的换行符转义成一行显示、参数超过 150 个字符时截断、空内容不打印。
4. 掌握 `run_terminal` 的对话循环：`input()` 读入问题、空输入跳过、`exit` / `quit` 退出、引擎出错时不中断程序。
5. 能用 `RUN_MODE` 在飞书模式和终端模式之间切换，并对比两种模式。

---

## 二、实验环境

| 项目 | 要求 |
|------|------|
| 操作系统 | Windows 10/11、macOS 或 Linux |
| Python 版本 | Python 3.10 及以上 |
| 开发工具 | PyCharm（Community / Professional）**或** Visual Studio Code |
| 主要依赖 | `openai`、`lark-oapi`（飞书集成实验已安装） |
| 环境变量 | `DEEPSEEK_API_KEY`（终端模式不需要飞书的 App ID / App Secret） |
| 版本管理 | Git + GitHub 账号 |
| MD编辑器 | Typora、Obsidian 或其他 Markdown 编辑器 |

### 环境搭建步骤

1. **进入项目目录**，在**飞书集成实验完成的代码**基础上继续（`reporter.py`、`loop.py`、`bot.py` 都已完成）。
2. **确认依赖已安装**：

   ```bash
   pip install -r requirements.txt
   ```

3. **确认已配置 DeepSeek API Key**（只配置在环境变量里，不要写进代码）。

   macOS / Linux：

   ```bash
   export DEEPSEEK_API_KEY="你的API Key"
   ```

   Windows PowerShell：

   ```powershell
   $env:DEEPSEEK_API_KEY="你的API Key"
   ```

4. **确认项目中已经存在以下结构**：

   ```text
   py-tiny-claw/
   ├── .gitignore               # 已忽略 .env、workspace/ 等文件
   ├── test_terminal.py         # 离线验证脚本（不消耗 token）
   ├── cmd/
   │   └── claw/
   │       └── main.py          # 任务二
   └── internal/
       ├── engine/
       │   ├── reporter.py      # 飞书集成实验已完成
       │   ├── terminal_reporter.py  # 任务一
       │   └── loop.py          # 飞书集成实验已完成
       ├── feishu/
       │   └── bot.py           # 飞书集成实验已完成
       ├── provider/
       │   ├── interface.py
       │   └── openai.py
       ├── schema/
       │   └── message.py
       └── tools/               # 实验四完成的四大原语工具
   ```

---

## 三、实验题目

### 题目名称：实现 TerminalReporter 与终端对话模式，并完成离线验证和一次终端对话

### 题目背景

飞书集成实验中，引擎不再自己 print，而是在关键时刻通知汇报员 `FeishuReporter`，由它把内容发到飞书。但每次调试都要开飞书，有点麻烦。能不能像以前一样，直接在终端里用？

可以。只要再写一个汇报员 `TerminalReporter`，按 `reporter.py` 这份"岗位说明书"实现同样的 4 个方法，只是把 `send_msg` 换成 `print`。**引擎一行都不用改。**

```text
                 ┌──> FeishuReporter   ──send_msg──> 飞书聊天窗口
引擎（一行不改）──┤
                 └──> TerminalReporter ──print─────> 终端
```

两种模式只差一个汇报员：

| RUN_MODE | 问题从哪里来 | 交给引擎的汇报员 | 汇报发到哪里 |
|----------|-------------|-----------------|-------------|
| `"feishu"` | 飞书消息 | `FeishuReporter` | 飞书聊天窗口 |
| `"terminal"` | 终端输入 | `TerminalReporter` | 终端 |

本实验分两部分：

- **离线验证**：用 `test_terminal.py` 测试 `TerminalReporter` 和 `run_terminal`，**不调用大模型、不消耗 token**；
- **联网验证**：在终端里**只问 1 个问题**。

---

### 任务一：完成 `TerminalReporter`

文件位置：

```text
internal/engine/terminal_reporter.py
```

`on_thinking` 和 `new_terminal_reporter()` 已经给出，请完成另外 3 个方法。

```python
from internal.engine.reporter import Reporter


class TerminalReporter(Reporter):
    """把引擎的关键事件打印到终端（实现 engine.Reporter 接口）。
    和 FeishuReporter 的区别只在"发到哪"：一个 print，一个调用飞书 API。"""

    def on_thinking(self):
        """引擎进入慢思考阶段 -> 打印"思考中"提示。"""
        print("\n[🤔 思考中] 模型正在推理...")

    def on_tool_call(self, tool_name: str, args: str):
        """引擎即将执行工具 -> 打印工具名和参数。"""
        print(f"[🛠️ 调用工具] {tool_name}")
        # 清理参数中的换行符，让参数在终端里保持一行显示
        display_args = args.replace("\n", "\\n").replace("\r", "\\r")
        # 参数超过 150 个字符时截断
        if len(display_args) > 150:
            display_args = display_args[:150] + "... (已截断)"
        print(f"    参数: {display_args}")

    def on_tool_result(self, tool_name: str, result: str, is_error: bool):
        """工具执行完毕 -> 失败时打印错误内容；成功时只打印"成功"。"""
        if is_error:
            print(f"[❌ 执行失败] {tool_name}")
            if result != "":
                print(f"    错误: {result}")
        else:
            print(f"[✅ 执行成功] {tool_name}")

    def on_message(self, content: str):
        """模型给出了文字回复 -> 打印出来。"""
        if content == "":
            return
        print(f"\n🤖 Agent 回复:\n{content}\n")


def new_terminal_reporter() -> TerminalReporter:
    return TerminalReporter()
```

对照飞书集成实验中的 `FeishuReporter`，同一个方法 `on_message`：

```python
# FeishuReporter：发到飞书
def on_message(self, content: str):
    self.send_msg(content)

# TerminalReporter：打印到终端
def on_message(self, content: str):
    if content == "":
        return
    print(f"\n🤖 Agent 回复:\n{content}\n")
```

---

### 任务二：在 `main.py` 中加入终端模式

文件位置：

```text
cmd/claw/main.py
```

`run_feishu()` 和装配引擎的代码在飞书集成实验中已经给出，请完成下面 3 处。

```python
from internal.engine.terminal_reporter import new_terminal_reporter   # 文件开头新增这一行导入

# 运行模式：
#   "feishu"   —— 启动飞书机器人，在飞书里对话（需要 FEISHU_APP_ID / FEISHU_APP_SECRET）
#   "terminal" —— 不连飞书，直接在终端里输入问题，过程用 TerminalReporter 打印
RUN_MODE = "terminal"


def run_terminal(eng: AgentEngine):
    """终端对话模式：循环读取输入，每句话跑一次引擎，输入 exit 退出。"""
    # 1. 创建终端汇报员
    reporter = new_terminal_reporter()
    # 2. 打印提示
    print("💻 终端模式已启动，输入你的问题（输入 exit 退出）")

    # 3. while True 循环读取输入
    while True:
        try:
            prompt = input("\n👤 你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见！")
            break

        # b. prompt 是 "exit" 或 "quit" 时 break
        if prompt in ("exit", "quit"):
            print("👋 再见！")
            break

        # c. prompt 为空字符串时 continue
        if prompt == "":
            continue

        # d. 调用引擎（同一个引擎，换了一个汇报员）
        try:
            eng.run(prompt, reporter)
        except Exception as e:
            print(f"❌ Agent 运行崩溃: {e}")
            # 出错时继续下一轮，不中断程序


def run_feishu(eng: AgentEngine):
    ...  # 已给出


def main():
    ...  # 装配引擎的代码已给出
    eng = AgentEngine(llm_provider, registry, str(work_dir), False)

    # RUN_MODE 为 "terminal" 时调用 run_terminal(eng)，否则调用 run_feishu(eng)
    if RUN_MODE == "terminal":
        run_terminal(eng)
    else:
        run_feishu(eng)
```

---

### 任务三：终端对话（只需问 1 个问题）

**请确认任务一已经全部通过后再运行**，否则只是在浪费 token。

确认 `RUN_MODE = "terminal"`，在 `workspace/` 目录里放一个 `README.md`（可以直接用飞书集成实验里放的那个），然后在 `py-tiny-claw` 目录下运行：

```bash
python cmd/claw/main.py
```

看到 `💻 终端模式已启动` 后，输入和飞书集成实验**消息 1 相同**的问题，等 Agent 回复后输入 `exit` 退出：

```text
👤 你: 帮我看一下当前工作目录下的 README.md 里面写了什么？
...
👤 你: exit
```

> **提示：** 这个问题大约 2 个 Turn，消耗几千 token。只问这 1 个问题即可。

#### 实验记录

请记录终端中的主要输出。

```text
请在此处填写运行日志：

💻 终端模式已启动，输入你的问题（输入 exit 退出）

👤 你: 帮我看一下当前工作目录下的 README.md 里面写了什么？

[🛠️ 调用工具] read_file
    参数: {"path": "README.md"}
[✅ 执行成功] read_file

🤖 Agent 回复:
README.md 的内容是：这是一个 py-tiny-claw 智能体项目，支持飞书和终端两种运行模式。


👤 你: exit
👋 再见！
```

---

## 四、实验要求

1. **<span style="color: blue;">提交内容1：纸质版实验报告，需包含：</span>**
   - 实验内容：抄写本次实验题目
2. **<span style="color: blue;">提交内容2：电子版代码：</span>**
   - 将本次实验修改后的项目代码上传到自己的 GitHub 仓库，提交 **GitHub 代码仓库链接**。
   - 提交的代码，包含任务四、思考题，可以写入一个MarkDown/Doc文件
   - 上传前请确认待提交的文件列表中**没有** `.env` 文件。
   - https://mcn5ro1o25bz.feishu.cn/wiki/QDwewlYQdivgUZkiI7qckkNGncb

---

## 五、思考与总结

### 第 1 题

和飞书集成实验中消息 1 的结果对比：同一个问题，两次的汇报分别出现在哪里？为了切换到终端模式，你改了哪些文件？

```text
请在此处填写：

一、同一个问题，汇报位置不同：

飞书模式：汇报出现在飞书聊天窗口。同一个 chat_id 内依次收到
  on_tool_call    → 🛠️ 正在执行工具: read_file + 参数
  on_tool_result  → ✅ 执行成功 (read_file)
  on_message      → Agent 的完整文字回复
总共 3 条飞书消息。

终端模式：汇报直接打印在本地终端。依次看到
  [🛠️ 调用工具] read_file + 参数
  [✅ 执行成功] read_file
  🤖 Agent 回复 + 完整文字
是同一台机器的同一个终端窗口里的 print 输出。

二、为了切换到终端模式，改动了 2 个文件：

  (1) 新建 internal/engine/terminal_reporter.py
      实现 TerminalReporter 类，同样的 4 个方法：
      on_tool_call / on_tool_result / on_message / on_thinking
      全部用 print() 替代飞书的 send_msg()。

  (2) 修改 cmd/claw/main.py
      RUN_MODE 改成 "terminal"（原来是 "feishu"）
      新增 run_terminal() 函数（对话循环：input → 调引擎 → 打印汇报）
      main() 里根据 RUN_MODE 调用 run_terminal(eng) 或 run_feishu(eng)

三、没有改动的文件：

  loop.py、reporter.py、bot.py —— 引擎核心和飞书代码一行都没动。
  这就是 I/O 解耦的威力：引擎只认 Reporter 接口，
  换一个实现就换一种用法，引擎代码完全不需要改。
```

### 第 2 题

如果以后想把 py-tiny-claw 接入钉钉，需要新写哪些代码？`loop.py`、`reporter.py`、`terminal_reporter.py`、`bot.py` 中哪些文件不用改？

```text
请在此处填写：

一、需要新写的代码（2 处）：

  (1) 新建 internal/dingtalk/bot.py
      类似 feishu/bot.py 的 FeishuBot：实现"收消息"
      - 定义 DingTalkBot 类，用钉钉 SDK 接收消息事件
      - 在 on_message_receive 里取出文字、去掉 @ 标记、记下 session_id
      - 每条消息开新线程跑 Agent（和飞书一样的模式）
      - 在 handle_agent_run 里用 DingTalkReporter 交引擎执行

      这个新文件里同时写 DingTalkReporter 类：
      实现 Reporter 接口的 4 个 on_xxx 方法
      每个方法调用钉钉 SDK 的 send_text 或 send_action_card

  (2) 修改 cmd/claw/main.py（新增分支）
      RUN_MODE = "dingtalk"
      新增 run_dingtalk() 函数（类似 run_feishu）
      main() 里加一个 elif RUN_MODE == "dingtalk": run_dingtalk(eng)

二、完全不用改的文件：

  loop.py           引擎核心，只依赖 Reporter 抽象接口
  reporter.py       Reporter 接口定义，稳定不变
  terminal_reporter.py 终端模式实现，和钉钉无关
  feishu/bot.py     飞书模式实现，和钉钉无关

三、本质原因：

  引擎（loop.py）依赖 Reporter 抽象接口，不依赖任何具体实现。
  每新增一个平台只需：
  1. 新建一个 Reporter 子类（发消息到那个平台）
  2. 新建一个 Bot 子类（从那个平台收消息）
  3. main.py 加一个分支

  这是经典的策略模式 + 依赖倒置原则：
  上层模块依赖抽象，不依赖具体实现。
```

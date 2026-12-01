# cmd/claw/main.py
# 运行方式（在 py-tiny-claw 目录下）: python cmd/claw/main.py
import logging
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)

from internal.engine.loop import AgentEngine
from internal.engine.terminal_reporter import new_terminal_reporter
from internal.provider.openai import new_deepseek_provider
from internal.tools.bash import BashTool
from internal.tools.edit_file import EditFileTool
from internal.tools.read_file import ReadFileTool
from internal.tools.registry import new_registry
from internal.tools.write_file import WriteFileTool

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(message)s",
                    datefmt="%Y/%m/%d %H:%M:%S")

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
    """启动飞书机器人，通过长连接接收消息。"""
    import lark_oapi as lark_sdk
    from internal.feishu.bot import FeishuBot

    bot = FeishuBot(eng)
    handler = bot.get_event_dispatcher()

    print("🚀 py-tiny-claw 飞书机器人已启动，正在通过长连接接收事件...")

    # 长连接方式：主动连上飞书，一直听消息
    ws_client = (
        lark_sdk.ws.Client.builder()
        .app_id(os.getenv("FEISHU_APP_ID", ""))
        .app_secret(os.getenv("FEISHU_APP_SECRET", ""))
        .event_handler(handler)
        .build()
    )
    ws_client.start()


def main():
    if not os.getenv("DEEPSEEK_API_KEY"):
        sys.exit("请先配置 DEEPSEEK_API_KEY 环境变量")

    work_dir = PROJECT_ROOT / "workspace"
    work_dir.mkdir(exist_ok=True)

    llm_provider = new_deepseek_provider("deepseek-v4-flash")
    registry = new_registry()
    registry.register(ReadFileTool(str(work_dir)))
    registry.register(WriteFileTool(str(work_dir)))
    registry.register(BashTool(str(work_dir)))
    registry.register(EditFileTool(str(work_dir)))

    # 为节省 token 关闭慢思考
    eng = AgentEngine(llm_provider, registry, str(work_dir), False)

    # 根据 RUN_MODE 选择运行模式
    if RUN_MODE == "terminal":
        run_terminal(eng)
    else:
        run_feishu(eng)


if __name__ == "__main__":
    main()

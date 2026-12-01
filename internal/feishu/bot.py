# internal/feishu/bot.py
import json
import logging
import os
import re
import threading

import lark_oapi as lark
from lark_oapi.api.im.v1 import P2ImMessageReceiveV1

from internal.engine.reporter import Reporter

log = logging.getLogger(__name__)


class FeishuReporter(Reporter):
    """FeishuReporter：把引擎的运行内容发回飞书聊天窗口。"""

    def __init__(self, client: lark.Client, chat_id: str):
        self.client = client
        self.chat_id = chat_id

    def send_msg(self, text: str):
        """把文字包装成飞书消息格式，按 chat_id 发出去。"""
        import lark_oapi as lark_sdk
        request = (
            lark_sdk.api.im.v1.CreateMessageRequest.builder()
            .receive_id_type("chat_id")
            .request_body(
                lark_sdk.api.im.v1.CreateMessageRequestBody.builder()
                .receive_id(self.chat_id)
                .msg_type("text")
                .content(json.dumps({"text": text}))
                .build()
            )
            .build()
        )
        self.client.im.v1.message.create(request)

    def on_thinking(self):
        self.send_msg("🤔 模型正在慢思考 (Thinking)...")

    def on_tool_call(self, tool_name: str, args: str):
        self.send_msg(f"🛠️ 正在执行工具: {tool_name}\n参数: {args}")

    def on_tool_result(self, tool_name: str, result: str, is_error: bool):
        if is_error:
            self.send_msg(f"⚠️ 执行报错 ({tool_name}): \n{result}")
        else:
            self.send_msg(f"✅ 执行成功 ({tool_name})")

    def on_message(self, content: str):
        self.send_msg(content)


class FeishuBot:
    """FeishuBot：收飞书消息，交给引擎处理。"""

    def __init__(self, engine):
        self.engine = engine
        app_id = os.getenv("FEISHU_APP_ID")
        app_secret = os.getenv("FEISHU_APP_SECRET")
        if not app_id or not app_secret:
            raise RuntimeError(
                "请设置 FEISHU_APP_ID 和 FEISHU_APP_SECRET 环境变量"
            )
        self.client = lark.Client.builder().app_id(
            app_id
        ).app_secret(app_secret).build()
        # 全局锁：同一时刻只允许一个 Agent 运行，
        # 避免多条消息并发写同一个 workspace 造成文件互相覆盖。
        self._run_lock = threading.Lock()

    def get_event_dispatcher(self) -> lark.EventDispatcherHandler:
        """注册飞书消息事件回调。"""
        handler = lark.EventDispatcherHandler.builder("", "").register_p2_im_message_receive_v1(
            self.on_message_receive
        ).build()
        return handler

    def on_message_receive(self, event: P2ImMessageReceiveV1) -> None:
        """每当有人给机器人发消息（私聊或群里 @ 它），SDK 就会调用这个函数。"""
        message = event.event.message

        # 1. 只处理文本消息
        if message.message_type != "text":
            log.info("[Feishu] 忽略非文本消息: %s", message.message_type)
            return

        # 2. 取出文字内容
        try:
            text = json.loads(message.content).get("text", "")
        except json.JSONDecodeError:
            log.info("[Feishu] 消息内容解析失败: %s", message.content)
            return

        # 3. 去掉群里 @机器人 留下的标记
        prompt = re.sub(r"@_user_\d+", "", text).strip()

        # 4. 记下 chat_id（消息来自哪个聊天窗口）
        chat_id = message.chat_id

        log.info("[Feishu] 收到消息 chat_id=%s, prompt=%s", chat_id, prompt)

        # 5. 开一个新线程，在后台运行 Agent
        threading.Thread(
            target=self.handle_agent_run,
            args=(chat_id, prompt),
            daemon=True,
        ).start()

    def handle_agent_run(self, chat_id: str, prompt: str):
        """运行在新线程里，是真正干活的地方。"""
        # 1. 新建一个飞书汇报员，告诉它发回哪个聊天窗口
        reporter = FeishuReporter(client=self.client, chat_id=chat_id)

        try:
            # 2. 加锁后把汇报员交给引擎：同一时刻只有一个任务在跑，
            #    后来的消息排队等待，不会同时改 workspace 里的文件。
            with self._run_lock:
                self.engine.run(prompt, reporter)
        except Exception as e:
            # 3. 出错时把错误也发到飞书
            log.exception("[Feishu] Agent 运行崩溃")
            try:
                reporter.send_msg(f"❌ Agent 运行崩溃: {e}")
            except Exception:
                pass

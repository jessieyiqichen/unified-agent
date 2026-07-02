"""
华为 WeLink 平台适配器插件

通过 WeLink 开放 API 接收/发送消息，使 AstrBot 能接入 WeLink 平台。
WeLink 开放平台文档: https://open.welink.huaweicloud.com
"""

import asyncio
import hashlib
import hmac
import json
import logging
from dataclasses import dataclass

import aiohttp
from aiohttp import web

from astrbot.api.event import AstrMessageEvent, MessageChain, Plain
from astrbot.api.platform import Platform, PlatformMetadata
from astrbot.api.star import Context, Star, register

logger = logging.getLogger("welink-adapter")


@dataclass
class WeLinkConfig:
    client_id: str = ""
    client_secret: str = ""
    callback_port: int = 6196
    callback_path: str = "/welink/callback"
    token: str = ""
    encoding_aes_key: str = ""


class WeLinkClient:
    """WeLink API 客户端，负责认证和消息收发。"""

    BASE_URL = "https://open.welink.huaweicloud.com"
    TOKEN_URL = f"{BASE_URL}/api/auth/v2/tickets"
    SEND_MSG_URL = f"{BASE_URL}/api/messages/v1/send"

    def __init__(self, config: WeLinkConfig):
        self.config = config
        self._access_token = ""
        self._session: aiohttp.ClientSession | None = None

    async def _ensure_session(self):
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()

    async def refresh_token(self):
        await self._ensure_session()
        payload = {
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
        }
        async with self._session.post(self.TOKEN_URL, json=payload) as resp:
            data = await resp.json()
            if resp.status == 200 and "access_token" in data:
                self._access_token = data["access_token"]
                logger.info("WeLink access_token 刷新成功")
            else:
                logger.error("WeLink 认证失败: %s", data)
                raise RuntimeError(f"WeLink auth failed: {data}")

    async def send_text(self, user_id: str, content: str):
        await self._ensure_session()
        headers = {
            "x-wlk-Authorization": self._access_token,
            "Content-Type": "application/json",
        }
        payload = {
            "msgRange": "0",
            "toUserList": [user_id],
            "msgType": "text",
            "msgContent": content,
        }
        async with self._session.post(
            self.SEND_MSG_URL, json=payload, headers=headers
        ) as resp:
            if resp.status != 200:
                body = await resp.text()
                logger.error("WeLink 发送消息失败: %s", body)
                # token 过期自动刷新重试一次
                if resp.status == 401:
                    await self.refresh_token()
                    headers["x-wlk-Authorization"] = self._access_token
                    async with self._session.post(
                        self.SEND_MSG_URL, json=payload, headers=headers
                    ) as retry_resp:
                        if retry_resp.status != 200:
                            logger.error(
                                "WeLink 重试发送失败: %s", await retry_resp.text()
                            )

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    def verify_signature(self, timestamp: str, nonce: str, body: str, signature: str) -> bool:
        if not self.config.token:
            return True
        raw = "".join(sorted([self.config.token, timestamp, nonce, body]))
        computed = hashlib.sha256(raw.encode()).hexdigest()
        return hmac.compare_digest(computed, signature)


class WeLinkMessageEvent(AstrMessageEvent):
    """WeLink 消息事件封装。"""

    def __init__(self, message_chain, user_id, user_name, platform_meta, client):
        super().__init__(
            message_str=message_chain.to_str(),
            message_obj=message_chain,
            raw_message=message_chain.to_str(),
            sender={"user_id": user_id, "nickname": user_name},
            role="member",
            platform_meta=platform_meta,
            session_id=f"welink_{user_id}",
            unified_msg_origin=f"welink_{user_id}",
        )
        self._client = client
        self._user_id = user_id

    async def send(self, message_chain: MessageChain):
        text = message_chain.to_str()
        await self._client.send_text(self._user_id, text)


@register("welink_adapter", "unified-agent", "0.1.0", "华为 WeLink 平台适配器")
class WeLinkAdapter(Star):
    def __init__(self, context: Context, config: dict):
        super().__init__(context, config)
        self.welink_config = WeLinkConfig(
            client_id=config.get("client_id", ""),
            client_secret=config.get("client_secret", ""),
            callback_port=config.get("callback_port", 6196),
            token=config.get("token", ""),
            encoding_aes_key=config.get("encoding_aes_key", ""),
        )
        self.client = WeLinkClient(self.welink_config)
        self.platform_meta = PlatformMetadata(
            name="welink",
            description="华为 WeLink",
        )
        self._runner = None
        self._site = None

    async def _handle_callback(self, request: web.Request):
        """处理 WeLink 回调消息。"""
        try:
            body_text = await request.text()
            data = json.loads(body_text) if body_text else {}

            # URL 验证（首次配置回调时 WeLink 会发验证请求）
            if "challenge" in data:
                return web.json_response({"challenge": data["challenge"]})

            # 签名校验
            timestamp = request.headers.get("X-Timestamp", "")
            nonce = request.headers.get("X-Nonce", "")
            signature = request.headers.get("X-Signature", "")
            if not self.client.verify_signature(timestamp, nonce, body_text, signature):
                logger.warning("WeLink 签名校验失败")
                return web.Response(status=403)

            # 解析消息
            msg_type = data.get("msgType", "")
            if msg_type == "text":
                content = data.get("content", "")
                user_id = data.get("userId", "")
                user_name = data.get("userName", user_id)

                chain = MessageChain([Plain(content)])
                event = WeLinkMessageEvent(
                    message_chain=chain,
                    user_id=user_id,
                    user_name=user_name,
                    platform_meta=self.platform_meta,
                    client=self.client,
                )
                asyncio.create_task(self.context.event_queue.put(event))

            return web.Response(text="ok")

        except Exception:
            logger.exception("WeLink 回调处理异常")
            return web.Response(status=500)

    async def initialize(self):
        """启动 WeLink 适配器。"""
        if not self.welink_config.client_id or not self.welink_config.client_secret:
            logger.warning(
                "WeLink adapter 未配置 client_id/client_secret，跳过启动。"
                "请在插件配置中填写。"
            )
            return

        await self.client.refresh_token()

        # 启动 HTTP 回调服务器
        app = web.Application()
        app.router.add_post(
            self.welink_config.callback_path, self._handle_callback
        )
        runner = web.AppRunner(app)
        await runner.setup()
        self._runner = runner
        site = web.TCPSite(runner, "0.0.0.0", self.welink_config.callback_port)
        await site.start()
        self._site = site
        logger.info(
            "WeLink adapter 已启动，回调地址: http://0.0.0.0:%d%s",
            self.welink_config.callback_port,
            self.welink_config.callback_path,
        )

        # 定时刷新 token（每 1.5 小时）
        asyncio.create_task(self._token_refresh_loop())

    async def _token_refresh_loop(self):
        while True:
            await asyncio.sleep(5400)
            try:
                await self.client.refresh_token()
            except Exception:
                logger.exception("WeLink token 刷新失败")

    async def terminate(self):
        await self.client.close()
        if self._runner:
            await self._runner.cleanup()

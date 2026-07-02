# 统一 Agent 部署指南

一个 Agent，三个平台（企业微信 + 飞书 + WeLink），共享记忆。

## 前置要求

- Docker Desktop 已安装并运行
- 一台有公网 IP 的服务器（用于接收平台回调），或使用 ngrok/cpolar 内网穿透
- 通义千问 API Key（[申请地址](https://dashscope.console.aliyun.com/)）

## 第一步：启动 AstrBot

```bash
cd unified-agent
./setup.sh
```

启动后访问 http://localhost:6185 ，用默认账号 `astrbot` / `astrbot` 登录，**立即改密码**。

## 第二步：配置通义千问

1. 登录管理面板 → 左侧菜单「大语言模型」→「新增」
2. 填写：
   - 模型名称：`qwen-plus`（或 `qwen-max`）
   - API Key：你的通义千问 API Key
   - API Base URL：`https://dashscope.aliyuncs.com/compatible-mode/v1`
   - 模型类型：OpenAI 兼容
3. 保存并设为默认模型

## 第三步：接入企业微信

### 3.1 创建企业微信应用

1. 登录 [企业微信管理后台](https://work.weixin.qq.com/wework_admin/frame)
2. 「应用管理」→「自建」→「创建应用」
3. 填写应用名称（如 "AI助手"），选择可见范围
4. 记录 **AgentId** 和 **Secret**
5. 进入「企业信息」，记录 **企业 ID (CorpId)**

### 3.2 配置回调

1. 应用详情 → 「接收消息」→ 「设置 API 接收」
2. URL 填写：`http://你的公网IP:6195/callback/command`
3. Token 和 EncodingAESKey 自动生成，**记录下来**
4. 点击保存（此时 AstrBot 需要已启动才能验证通过）

### 3.3 在 AstrBot 中配置

1. 管理面板 → 「消息平台」→「新增」→ 选择「企业微信」
2. 填写 CorpId、AgentId、Secret、Token、EncodingAESKey
3. 保存并启用

## 第四步：接入飞书

### 4.1 创建飞书应用

1. 登录 [飞书开发者后台](https://open.feishu.cn/app)
2. 「创建企业自建应用」
3. 「添加应用能力」→ 勾选「机器人」
4. 「凭证与基础信息」→ 记录 **App ID** 和 **App Secret**

### 4.2 配置事件订阅

1. 「事件订阅」→ 请求地址填写：`http://你的公网IP:6190/callback/lark`
2. 添加事件：`im.message.receive_v1`（接收消息）
3. 「权限管理」→ 开通：
   - `im:message`（获取与发送单聊、群组消息）
   - `im:message:send_as_bot`（以应用身份发消息）

### 4.3 在 AstrBot 中配置

1. 管理面板 → 「消息平台」→「新增」→ 选择「飞书」
2. 填写 App ID 和 App Secret
3. 保存并启用

### 4.4 发布应用

1. 飞书开发者后台 →「版本管理与发布」→ 创建版本 → 发布
2. 管理员审核通过后，在飞书中搜索你的机器人即可使用

## 第五步：接入 WeLink

### 5.1 创建 WeLink 应用

1. 登录 [WeLink 开放平台](https://open.welink.huaweicloud.com/wecode-site/index.html)
2. 「We码小程序」或「企业内部应用」→ 创建应用
3. 添加「机器人」能力
4. 记录 **Client ID** 和 **Client Secret**

### 5.2 配置消息回调

1. 应用设置 → 消息回调地址：`http://你的公网IP:6196/welink/callback`
2. 如果有 Token 验证，记录 Token

### 5.3 在 AstrBot 中配置

WeLink 使用自定义插件适配器（已包含在 `plugins/welink-adapter/` 中）：

1. 管理面板 →「插件」→ 应该能看到 `welink-adapter`
2. 点击配置，填写：
   - `client_id`：WeLink Client ID
   - `client_secret`：WeLink Client Secret
   - `callback_port`：6196（默认）
   - `token`：回调验证 Token（如有）
3. 保存并启用

> 如果插件未自动识别，重启容器：`docker restart unified-agent`

## 第六步：配置跨平台共享记忆（关键！）

这是让三个平台"共享大脑"的核心配置。

### 6.1 安装记忆插件

管理面板 →「插件市场」→ 搜索 `Mnemosyne`（或其他长期记忆插件）→ 安装

### 6.2 配置记忆共享

在 Mnemosyne 插件配置中：
- 关闭「会话 ID 隔离」（默认是开启的，关闭后不同平台的对话共享记忆）
- 或者使用「用户 ID 映射」：把同一个人在三个平台的 ID 映射为同一个身份

### 6.3 手动用户映射（推荐）

在 `data/` 目录下创建 `user_mapping.json`：

```json
{
  "users": [
    {
      "name": "陈晓文",
      "ids": {
        "wecom": "chenxiaowen_wecom_id",
        "lark": "chenxiaowen_feishu_id",
        "welink": "chenxiaowen_welink_id"
      }
    },
    {
      "name": "吴老师",
      "ids": {
        "wecom": "wulaoshi_wecom_id",
        "lark": "wulaoshi_feishu_id",
        "welink": "wulaoshi_welink_id"
      }
    }
  ]
}
```

> 具体的平台用户 ID 可以在各平台管理后台查看，或者让用户给 bot 发一条消息后在 AstrBot 日志中找到。

### 6.4 设置系统人设

管理面板 →「人格 / Persona」→ 设置统一人设：

```
你是一个跨平台工作助手。你同时接入了企业微信、飞书和 WeLink。
无论用户从哪个平台跟你对话，你都记得之前所有的交流内容。
如果用户在飞书跟你说了什么，他在企业微信问你的时候你也应该记得。
回答时请简洁直接。
```

## 第七步：验证

1. 在企业微信给 bot 发："记住，下周三开会讨论 Q3 预算"
2. 切到飞书给 bot 发："我之前跟你说的开会是什么时候？"
3. bot 应该回答："下周三，讨论 Q3 预算"
4. 再到 WeLink 发："会议安排有什么？"
5. bot 同样应该知道

## 内网穿透（如果没有公网 IP）

用 cpolar 或 ngrok 把本地端口暴露到公网：

```bash
# 安装 cpolar（国内推荐）
# https://www.cpolar.com/

# 分别为三个平台创建隧道
cpolar http 6195    # 企业微信回调
cpolar http 6190    # 飞书回调
cpolar http 6196    # WeLink 回调
```

把 cpolar 给的公网地址填到各平台的回调配置中。

## 常用命令

```bash
# 启动
docker compose up -d

# 查看日志
docker logs -f unified-agent

# 重启
docker restart unified-agent

# 停止
docker compose down

# 更新 AstrBot
docker compose pull && docker compose up -d
```

## 故障排查

| 问题 | 解决 |
|------|------|
| 回调验证失败 | 确认 AstrBot 已启动，公网地址正确，端口已开放 |
| 消息收不到 | 检查 `docker logs unified-agent`，看是否有回调请求 |
| 记忆不共享 | 检查 Mnemosyne 配置，确认会话隔离已关闭 |
| WeLink 认证失败 | 检查 client_id/secret 是否正确，API 权限是否开通 |
| 通义千问报错 | 检查 API Key 是否有效，余额是否充足 |

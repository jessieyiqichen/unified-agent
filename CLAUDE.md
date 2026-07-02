# Unified Agent

跨平台统一 AI 助手：一个 Agent + 共享记忆，接入企业微信、飞书、WeLink。

## 技术栈
- **框架**: AstrBot（Docker 部署）
- **LLM**: 通义千问（OpenAI 兼容模式）
- **平台**: 企业微信（内置）、飞书（内置）、WeLink（自定义 adapter 插件）
- **记忆**: Mnemosyne 插件（跨平台共享）

## 目录结构
```
unified-agent/
├── docker-compose.yml       # Docker 部署配置
├── setup.sh                 # 一键启动脚本
├── SETUP_GUIDE.md           # 完整配置指南
├── .env.example             # 环境变量模板
├── data/                    # AstrBot 数据（运行时生成）
└── plugins/
    └── welink-adapter/      # WeLink 自定义适配器
        ├── metadata.yaml
        ├── main.py
        └── _conf_schema.json
```

## 快速启动
```bash
./setup.sh
```
然后按 SETUP_GUIDE.md 配置三个平台。

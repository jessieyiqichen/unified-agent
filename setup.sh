#!/bin/bash
set -e

echo "========================================="
echo "  统一 Agent 部署脚本"
echo "  AstrBot + 通义千问 + 企微/飞书/WeLink"
echo "========================================="

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "错误: 请先安装 Docker"
    echo "  macOS: brew install --cask docker"
    exit 1
fi

if ! docker info &> /dev/null 2>&1; then
    echo "错误: Docker 未运行，请先启动 Docker Desktop"
    exit 1
fi

# 创建数据目录
mkdir -p data
mkdir -p plugins/welink-adapter

# 启动 AstrBot
echo ""
echo ">>> 正在拉取并启动 AstrBot..."
docker compose up -d

echo ""
echo ">>> 等待 AstrBot 启动..."
sleep 5

# 检查状态
if docker ps | grep -q unified-agent; then
    echo ""
    echo "========================================="
    echo "  部署成功！"
    echo "========================================="
    echo ""
    echo "  管理面板: http://localhost:6185"
    echo "  默认账号: astrbot"
    echo "  默认密码: astrbot"
    echo ""
    echo "  >>> 请立即修改默认密码！"
    echo ""
    echo "  接下来请按 SETUP_GUIDE.md 完成："
    echo "  1. 配置通义千问 API Key"
    echo "  2. 接入企业微信"
    echo "  3. 接入飞书"
    echo "  4. 安装 WeLink 适配器插件"
    echo "  5. 配置跨平台共享记忆"
    echo "========================================="
else
    echo "错误: AstrBot 启动失败，请检查 docker logs unified-agent"
    exit 1
fi

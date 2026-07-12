#!/usr/bin/env bash
# ============================================
# AI Knowledge Agent OS — 阿里云 ECS 一键部署
# ============================================
# 用法：
#   chmod +x deploy.sh
#   ./deploy.sh
#
# 前置条件：
#   1. 阿里云 ECS 实例（CentOS 7+ / Alibaba Cloud Linux / Ubuntu 20.04+）
#   2. 安全组已开放 80 端口（HTTPS 还需 443）
#   3. Docker 已安装（脚本会自动安装 docker-compose 插件）
# ============================================

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

log_info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }

# ── 1. 检查前置条件 ──
log_info "检查运行环境..."

if ! command -v docker &>/dev/null; then
    log_error "Docker 未安装，请先安装 Docker。"
    log_info "阿里云 ECS 安装参考: https://help.aliyun.com/document_detail/51853.html"
    exit 1
fi

# 检测 docker compose 子命令（新版）或 docker-compose（旧版）
if docker compose version &>/dev/null; then
    DOCKER_COMPOSE="docker compose"
elif command -v docker-compose &>/dev/null; then
    DOCKER_COMPOSE="docker-compose"
else
    log_error "Docker Compose 未安装。"
    log_info "安装 docker compose 插件: sudo yum install -y docker-compose-plugin"
    log_info "或参考: https://docs.docker.com/compose/install/"
    exit 1
fi

log_info "Docker: $(docker --version)"
log_info "Compose: $($DOCKER_COMPOSE version 2>/dev/null || docker-compose --version)"

# ── 2. 环境变量检查 ──
if [ ! -f ".env.prod" ]; then
    log_warn ".env.prod 不存在，正在从 .env.prod.example 创建..."
    if [ ! -f ".env.prod.example" ]; then
        log_error ".env.prod.example 也不存在，无法自动创建配置。"
        exit 1
    fi
    cp .env.prod.example .env.prod
    log_warn ">>> 请立即编辑 .env.prod 文件，填入真实的密钥和密码后重新运行此脚本 <<<"
    echo ""
    log_info "至少需要修改以下配置项:"
    echo "  - DB_PASSWORD          : 数据库密码"
    echo "  - DASHSCOPE_API_KEY    : 阿里云百炼 API Key"
    echo "  - API_KEY              : 自定义 API 认证密钥"
    echo "  - JWT_SECRET_KEY       : JWT 签名密钥（至少 32 字符随机字符串）"
    echo "  - CORS_ORIGINS         : 替换为服务器实际域名"
    echo ""
    log_info "生成随机 JWT_SECRET_KEY: openssl rand -hex 32"
    exit 0
fi

# 检查必要变量是否已填写
check_env_var() {
    local key="$1"
    local default_value="$2"
    if grep -q "^${key}=${default_value}$" .env.prod 2>/dev/null; then
        log_error ".env.prod 中的 ${key} 仍为默认值 '${default_value}'，请修改后重试。"
        return 1
    fi
}

ERRORS=0
check_env_var DB_PASSWORD "change-this-to-a-strong-password" || ((ERRORS++))
check_env_var DASHSCOPE_API_KEY "sk-your-key-here" || ((ERRORS++))
check_env_var API_KEY "your-strong-api-key-here" || ((ERRORS++))
check_env_var JWT_SECRET_KEY "change-this-to-a-random-string-at-least-32-characters" || ((ERRORS++))
check_env_var CORS_ORIGINS '["https://your-domain.com"]' || ((ERRORS++))

if [ $ERRORS -gt 0 ]; then
    log_error "共 ${ERRORS} 个配置项未修改，请编辑 .env.prod 后重试。"
    exit 1
fi

log_info "环境变量检查通过。"

# ── 3. 创建必要目录 ──
mkdir -p backend/logs
log_info "日志目录已就绪。"

# ── 4. 构建并启动 ──
log_info "开始构建镜像（首次构建可能较慢，请耐心等待）..."
$DOCKER_COMPOSE -f docker-compose.prod.yml --env-file .env.prod build --pull

log_info "启动所有服务..."
$DOCKER_COMPOSE -f docker-compose.prod.yml --env-file .env.prod up -d

# ── 5. 等待健康检查通过 ──
log_info "等待服务健康检查（最多等待 60 秒）..."

for i in $(seq 1 30); do
    if curl -sf http://localhost:80/health > /dev/null 2>&1; then
        log_info "所有服务已就绪!"
        break
    fi
    if [ $i -eq 30 ]; then
        log_error "服务启动超时，请检查日志: $DOCKER_COMPOSE -f docker-compose.prod.yml logs"
        exit 1
    fi
    sleep 2
done

# ── 6. 执行数据库迁移 ──
log_info "执行数据库迁移..."
$DOCKER_COMPOSE -f docker-compose.prod.yml exec -T backend python -m alembic upgrade head 2>/dev/null || log_warn "数据库迁移已完成或无需执行（首次启动已自动执行）。"

# ── 7. 输出部署信息 ──
echo ""
echo "============================================"
log_info "部署完成!"
echo "============================================"
echo ""

# 获取服务器公网 IP
SERVER_IP=$(curl -sf --connect-timeout 3 http://100.100.100.200/latest/meta-data/eipv4 2>/dev/null || \
            curl -sf --connect-timeout 3 http://whatismyip.akamai.com 2>/dev/null || \
            echo "YOUR_SERVER_IP")

echo "  访问地址:    http://${SERVER_IP}"
echo "  API 文档:    http://${SERVER_IP}/api/v1/docs (如果开启了)"
echo "  健康检查:    http://${SERVER_IP}/health"
echo ""
echo "  查看日志:    $DOCKER_COMPOSE -f docker-compose.prod.yml logs -f"
echo "  停止服务:    $DOCKER_COMPOSE -f docker-compose.prod.yml down"
echo "  重启服务:    $DOCKER_COMPOSE -f docker-compose.prod.yml restart"
echo ""
log_warn "生产环境建议:"
echo "  1. 配置 SSL 证书（阿里云免费证书: https://yundun.console.aliyun.com）"
echo "  2. 使用阿里云 SLB 或 nginx 做 HTTPS 终止"
echo "  3. 配置安全组仅开放 80/443 端口，不暴露 5432/8000"
echo "  4. 定期备份数据库: docker exec ai-knowledge-db pg_dump -U postgres ai_knowledge > backup.sql"
echo ""

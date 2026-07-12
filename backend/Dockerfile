# ============================================
# AI Knowledge Agent OS — 生产 Dockerfile
# ============================================
FROM python:3.10-slim

# 设置时区和编码
ENV TZ=Asia/Shanghai \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# ── 安装依赖（使用阿里云 pip 镜像）──
COPY requirements.txt .
RUN pip install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt

# ── 复制源代码 ──
COPY . .

# ── 创建日志目录 ──
RUN mkdir -p logs

# 健康检查 — 每 30 秒检查一次，失败 3 次标记为 unhealthy
HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

EXPOSE 8000

# ── 启动（无 --reload，生产模式）──
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-access-log"]

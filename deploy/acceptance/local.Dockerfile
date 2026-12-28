# 仅本机验收，避免 Debian 图形、音频依赖下载失败使测试阻塞。
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt asyncpg
RUN pip install --only-binary=:all: --timeout 100 --retries 3 --no-cache-dir imageio-ffmpeg==0.6.0 \
    && python -c "import imageio_ffmpeg,os; os.symlink(imageio_ffmpeg.get_ffmpeg_exe(), '/usr/local/bin/ffmpeg')" \
    && ffmpeg -version
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "python -m app.core.bootstrap && uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2 --proxy-headers --forwarded-allow-ips='*'"]

# マルチステージビルド
FROM --platform=linux/arm64 python:3.11-slim as builder

WORKDIR /app

# 依存関係のインストール
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# 本番イメージ
FROM --platform=linux/arm64 python:3.11-slim

WORKDIR /app

# ビルダーから依存関係をコピー
COPY --from=builder /root/.local /root/.local

# アプリケーションコードをコピー
COPY agent/ ./agent/

# PATHの設定
ENV PATH=/root/.local/bin:$PATH

# ポートの公開
EXPOSE 8080

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/ping')"

# アプリケーションの実行
CMD ["python", "-m", "agent.agent"]
# Cloud Run Job 运行环境。镜像只装依赖和入口脚本，项目代码在运行时从 GitHub 现拉。
FROM python:3.12-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt tzdata setuptools wheel
COPY scripts/cloud_run_entry.sh /usr/local/bin/radar-entry
RUN chmod +x /usr/local/bin/radar-entry
CMD ["radar-entry"]

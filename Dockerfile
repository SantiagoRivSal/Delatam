FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
WORKDIR /app
COPY back/requirements.txt /app/back/requirements.txt
RUN pip install --no-cache-dir -r back/requirements.txt \
 && python -m playwright install --with-deps chromium \
 && apt-get clean && rm -rf /var/lib/apt/lists/*
COPY back/ back/
COPY front/src/ front/src/
COPY data/seed_v2.json data/seed_v2.json
COPY scripts/build_front.py scripts/build_front.py
COPY sql/ sql/
RUN python scripts/build_front.py \
 && groupadd --system --gid 10001 delatam \
 && useradd --system --uid 10001 --gid 10001 --create-home delatam \
 && mkdir -p /var/lib/delatam \
 && chown -R delatam:delatam /var/lib/delatam \
 && chmod -R a+rX /ms-playwright
ENV DELATAM_HOST=0.0.0.0 PORT=8765 DELATAM_DB_PATH=/var/lib/delatam/delatam_v23.sqlite
USER delatam
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=8s --start-period=30s CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8765')+'/healthz',timeout=5).read()"
CMD ["python","back/server.py"]

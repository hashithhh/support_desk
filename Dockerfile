FROM python:3.11.12-slim-bookworm

WORKDIR /app

COPY pyproject.toml README.md /app/
COPY supportdesk_openenv /app/supportdesk_openenv
COPY server /app/server
COPY main.py baseline.py inference.py openenv.yaml uv.lock /app/

RUN pip install --no-cache-dir .

EXPOSE 7860

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7860"]

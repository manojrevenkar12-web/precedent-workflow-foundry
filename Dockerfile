FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PWF_ROOT=/app
WORKDIR /app
COPY pyproject.toml constraints.txt ./
COPY src ./src
COPY configs ./configs
RUN pip install --no-cache-dir -c constraints.txt ".[service]" && useradd --uid 10001 --no-create-home app
USER 10001
EXPOSE 8080
CMD ["uvicorn", "pwf.service.app:app", "--host", "0.0.0.0", "--port", "8080"]

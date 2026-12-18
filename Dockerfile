FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 HOST=0.0.0.0 PORT=8080
COPY planner.py service.py sample.json schema.sql demo.html ./
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=3s --timeout=2s --retries=10 CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/health',timeout=1).read()"]
CMD ["python", "service.py"]

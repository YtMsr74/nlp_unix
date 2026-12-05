FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir redis
COPY manager.py .
CMD ["python", "manager.py"]
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pymodbus==3.8.3
COPY historian_app.py .
CMD ["python3", "-u", "historian_app.py"]

FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pymodbus==3.8.3
COPY hmi_app.py .
CMD ["python3", "-u", "hmi_app.py"]

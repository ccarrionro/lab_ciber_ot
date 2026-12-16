FROM python:3.12-slim
RUN pip install --no-cache-dir pymodbus==3.8.3
WORKDIR /app
COPY *.py /app/
CMD ["python3", "-u", "n1_plc_sim.py"]

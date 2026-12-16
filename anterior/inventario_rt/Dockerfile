FROM docker:27-cli
RUN apk add --no-cache python3
WORKDIR /app
COPY inventario_rt.py /app/inventario_rt.py
CMD ["python3", "-u", "/app/inventario_rt.py"]

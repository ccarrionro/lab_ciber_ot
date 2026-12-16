cat << 'EOF' > /mnt/c/tmp/CS_OT/LAB/inventario_rt/Dockerfile
FROM docker:27-cli
RUN apk add --no-cache python3
WORKDIR /app
COPY inventario_rt.py /app/inventario_rt.py
CMD ["python3", "-u", "/app/inventario_rt.py"]
EOF

docker build -t lab-inventario-rt /mnt/c/tmp/CS_OT/LAB/inventario_rt
docker rm -f inventario-web-rt 2>/dev/null || true
docker run -d --name inventario-web-rt --restart unless-stopped \
  -p 8090:8090 \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  lab-inventario-rt

sleep 2
docker ps --filter "name=inventario-web-rt"
docker logs --tail 15 inventario-web-rt
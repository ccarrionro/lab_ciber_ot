import re
import shutil
import subprocess
import sys
from pathlib import Path

compose_file = Path("")
backup_file = Path("docker-compose.yml.bak")

if not compose_file.exists():
    print("ERROR: No se encuentra docker-compose.yml en el directorio actual.")
    sys.exit(1)

shutil.copy2(compose_file, backup_file)
lines = compose_file.read_text(encoding="utf-8").splitlines(keepends=True)

ot_idx = None
svc_indent = "  "
for i, line in enumerate(lines):
    m = re.match(r"^(\s+)ot-firewall:\s*(#.*)?$", line)
    if m:
        ot_idx = i
        svc_indent = m.group(1)
        break

if ot_idx is None:
    print("ERROR: No se encontró el servicio 'ot-firewall' en docker-compose.yml.")
    sys.exit(1)

ports_idx = None
has_3000 = False
prop_indent = svc_indent + "  "

for j in range(ot_idx + 1, len(lines)):
    stripped = lines[j].strip()
    if not stripped or stripped.startswith("#"):
        continue
    curr_indent = len(lines[j]) - len(lines[j].lstrip(" "))
    if curr_indent <= len(svc_indent):
        break
    if re.match(r"^\s+ports:\s*(#.*)?$", lines[j]):
        ports_idx = j
        prop_indent = lines[j][:curr_indent]
    if "3000:3000" in lines[j]:
        has_3000 = True

if not has_3000:
    if ports_idx is not None:
        lines.insert(ports_idx + 1, f'{prop_indent}  - "3000:3000"\n')
    else:
        lines.insert(ot_idx + 1, f'{prop_indent}ports:\n{prop_indent}  - "3000:3000"\n')

full_text = "".join(lines)
if not re.search(r"^\s+ntopng:\s*$", full_text, re.MULTILINE):
    ntopng_block = (
        f"\n{svc_indent}ntopng:\n"
        f"{svc_indent}  image: ntop/ntopng:latest\n"
        f"{svc_indent}  container_name: ntopng-ot\n"
        f'{svc_indent}  network_mode: "service:ot-firewall"\n'
        f"{svc_indent}  depends_on:\n"
        f"{svc_indent}    - ot-firewall\n"
        f"{svc_indent}  cap_add:\n"
        f"{svc_indent}    - NET_ADMIN\n"
        f"{svc_indent}    - NET_RAW\n"
        f"{svc_indent}  command:\n"
        f'{svc_indent}    - "--community"\n'
        f'{svc_indent}    - "-i"\n'
        f'{svc_indent}    - "any"\n'
        f'{svc_indent}    - "-m"\n'
        f'{svc_indent}    - "10.10.0.0/16"\n'
        f'{svc_indent}    - "--http-port"\n'
        f'{svc_indent}    - "3000"\n'
        f"{svc_indent}  restart: unless-stopped\n"
    )

    insert_at = len(lines)
    in_services = False
    for i, line in enumerate(lines):
        if re.match(r"^services:\s*(#.*)?$", line):
            in_services = True
            continue
        if in_services and line.strip() and not line.startswith((" ", "\t", "#")):
            insert_at = i
            break
    lines.insert(insert_at, ntopng_block)

compose_file.write_text("".join(lines), encoding="utf-8")

res = subprocess.run(["docker", "compose", "config", "-q"], capture_output=True, text=True)
if res.returncode != 0:
    print("ERROR de sintaxis en docker-compose.yml. Restaurando copia de seguridad...")
    print(res.stderr)
    shutil.copy2(backup_file, compose_file)
    sys.exit(1)

print("OK: docker-compose.yml actualizado y validado (backup en docker-compose.yml.bak).")

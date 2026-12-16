cd /mnt/c/tmp/CS_OT/LAB
mkdir -p scripts

# 1. Evitar que el log interno de sincronización genere cambios infinitos
grep -qxF '.auto_sync.log' .gitignore 2>/dev/null || echo '.auto_sync.log' >> .gitignore

# 2. Crear el script de sincronización y documentación automática
cat << 'EOF_SCRIPT' > scripts/auto_sync_lab.sh
#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="/mnt/c/tmp/CS_OT/LAB"
LOG_FILE="$REPO_DIR/.auto_sync.log"
CHANGELOG_FILE="$REPO_DIR/CHANGELOG.md"
README_FILE="$REPO_DIR/README.md"
FECHA=$(date +"%Y-%m-%d")
HORA=$(date +"%H:%M")

# Usar clave SSH directamente en ejecuciones desatendidas
export GIT_SSH_COMMAND="ssh -i $HOME/.ssh/id_ed25519 -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"

cd "$REPO_DIR"

# Verificar si existen cambios pendientes
CAMBIOS=$(git status --porcelain)
if [ -z "$CAMBIOS" ]; then
  echo "[$FECHA $HORA] Sin cambios pendientes en el laboratorio." >> "$LOG_FILE"
  exit 0
fi

# Generar listado formateado de cambios detectados
RESUMEN_ARCHIVOS=$(git status --porcelain | awk '{
  estado=$1;
  $1="";
  sub(/^ +/, "");
  archivo=$0;
  if (estado ~ /M/) tag="Modificado";
  else if (estado ~ /\?\?|A/) tag="Nuevo";
  else if (estado ~ /D/) tag="Eliminado";
  else tag="Actualizado";
  print "- **" tag ":** `" archivo "`"
}')

# 1. Registrar detalle en CHANGELOG.md
if [ ! -f "$CHANGELOG_FILE" ]; then
  cat << 'EOF_CH' > "$CHANGELOG_FILE"
# Registro Diario de Actividad — Laboratorio OT

Bitácora automatizada de avances, configuraciones y pruebas realizadas en `lab_ciber_ot`.
EOF_CH
fi

{
  echo ""
  echo "### $FECHA ($HORA)"
  echo "$RESUMEN_ARCHIVOS"
} >> "$CHANGELOG_FILE"

# 2. Añadir resumen en el README.md
if ! grep -q "## 6. Registro de Actividad Diaria" "$README_FILE" 2>/dev/null; then
  cat << 'EOF_RM' >> "$README_FILE"

---

## 6. Registro de Actividad Diaria

Resumen actualizado automáticamente al finalizar cada jornada con cambios en el laboratorio (historial completo en [`CHANGELOG.md`](CHANGELOG.md)):
EOF_RM
fi

{
  echo ""
  echo "**$FECHA ($HORA):**"
  echo "$RESUMEN_ARCHIVOS"
} >> "$README_FILE"

# 3. Guardar commit y sincronizar con GitHub
git add .
git commit -m "Auto-sync diario [$FECHA]: actualización de laboratorio y documentación"
git pull --rebase origin main || true
git push origin main

echo "[$FECHA $HORA] Sincronización completada correctamente." >> "$LOG_FILE"
EOF_SCRIPT

chmod +x scripts/auto_sync_lab.sh

# 3. Programar ejecución automática diaria a las 22:00 desde el Programador de Tareas de Windows
schtasks.exe /Create /TN "LabCiberOT_AutoSync" /TR "wsl.exe -e bash /mnt/c/tmp/CS_OT/LAB/scripts/auto_sync_lab.sh" /SC DAILY /ST 22:00 /F

# 4. Ejecutar una primera sincronización ahora mismo para dejar todo subido a GitHub
bash /mnt/c/tmp/CS_OT/LAB/scripts/auto_sync_lab.sh
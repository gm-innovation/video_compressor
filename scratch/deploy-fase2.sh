#!/usr/bin/env bash
# Fase 2 (a resposta do bordo e por maquina) no ar na VPS. Backup do banco ANTES da migracao.
set -u
cd "C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video" || exit 1
K="$HOME/.ssh/lecsor_vps"
AP="root@187.127.60.250:/opt/pipeline/app"
SSH="ssh -i $K -o StrictHostKeyChecking=no root@187.127.60.250"
SCP="scp -i $K -o StrictHostKeyChecking=no"

echo "== 1) backup do banco (antes da migracao) =="
$SSH "cp -a /opt/pipeline/app/db/pipeline.db /opt/pipeline/app/db/pipeline.db.bak-\$(date +%Y%m%d-%H%M%S) && ls -l /opt/pipeline/app/db/ | tail -4"

echo "== 2) os arquivos =="
$SCP ground/api.py "$AP/ground/api.py" || exit 1
$SCP ground/agente_de_ordens.py "$AP/ground/agente_de_ordens.py" || exit 1
$SCP db/schema-transmissao.sql "$AP/db/schema-transmissao.sql" || exit 1
$SCP db/migracao-config-aplicada-maquina.sql "$AP/db/migracao-config-aplicada-maquina.sql" || exit 1
$SCP admin/admin.js "$AP/admin/admin.js" || exit 1
echo "   enviados: api.py, agente_de_ordens.py, schema, migracao, admin.js"

echo "== 3) restart do servico =="
$SSH "systemctl restart pipeline-api; sleep 5; systemctl is-active pipeline-api; journalctl -u pipeline-api --no-pager -n 40 | grep -iE 'migracao|erro|traceback|\[api\]' | tail -10"

echo "== 4) a tabela no VPS (a coluna \`maquina\` entrou?) =="
$SSH "cd /opt/pipeline/app && python3 -c \"
import sqlite3
c=sqlite3.connect('db/pipeline.db')
print([x[1] for x in c.execute('PRAGMA table_info(config_aplicada_bordo)')])
print('linhas:', c.execute('select count(*) from config_aplicada_bordo').fetchone()[0])
for r in c.execute('select embarcacao_id,camera_id,chave,maquina,substr(motivo,1,45) from config_aplicada_bordo order by chave'):
    print('  ', r)
\""
echo "== 5) as paginas web respondem? =="
$SSH "curl -s -o /dev/null -w 'admin=%{http_code} ' http://127.0.0.1:8085/admin && curl -s -o /dev/null -w 'app=%{http_code} ' http://127.0.0.1:8085/app && curl -s -o /dev/null -w 'saude=%{http_code}\n' http://127.0.0.1:8085/api/saude"

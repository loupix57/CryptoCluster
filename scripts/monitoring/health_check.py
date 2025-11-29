#!/usr/bin/env python3
"""
Health checks pour CryptoCluster
- Vérifie Redis/RedisTimeSeries
- Vérifie InfluxDB
- Vérifie chaque worker Dispy (SSH + dispynode)

Retourne un code de sortie non nul si un composant critique est KO.
"""

import sys
import os
import socket
import subprocess
from datetime import datetime

# PYTHONPATH projet (2 niveaux au-dessus)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

try:
    import redis  # type: ignore
except Exception:
    redis = None

try:
    from influxdb import InfluxDBClient  # type: ignore
except Exception:
    InfluxDBClient = None

from config.storage_config import (
    REDIS_HOST, REDIS_PORT, REDIS_DB,
    INFLUX_HOST, INFLUX_PORT, INFLUX_DATABASE, INFLUX_USER, INFLUX_PASSWORD,
)

# helpers
def section(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def check_redis():
    # Retourne (bool, message)
    if not redis:
        return False, "Module python 'redis' manquant (pip install redis)"
    try:
        r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True, socket_timeout=4)
        r.ping()
        # Vérifier RedisTimeSeries
        try:
            modules = r.execute_command('MODULE', 'LIST')
            if not any('timeseries' in str(m).lower() for m in modules):
                return False, "RedisTimeSeries non chargé (TS.* indisponible)"
        except Exception:
            # Si on ne peut pas lister les modules, on tente une commande TS.GET sur une clé fictive
            try:
                r.execute_command('TS.GET', 'health:dummy')
            except Exception:
                return False, "Impossible de confirmer RedisTimeSeries (MODULE LIST/TS.GET)"
        return True, "OK"
    except Exception as e:
        return False, f"Connexion Redis échouée: {e}"


def check_influx():
    # Retourne (bool, message)
    if not InfluxDBClient:
        return False, "Module python 'influxdb' manquant (pip install influxdb)"
    try:
        client = InfluxDBClient(
            host=INFLUX_HOST,
            port=INFLUX_PORT,
            database=INFLUX_DATABASE,
            username=INFLUX_USER or None,
            password=INFLUX_PASSWORD or None,
            timeout=4,
        )
        client.ping()
        return True, "OK"
    except Exception as e:
        return False, f"Connexion InfluxDB échouée: {e}"


def check_worker(hostname):
    # hostname: chaîne, retourne (bool, message)
    try:
        ip = socket.gethostbyname(hostname)
    except Exception as e:
        return False, f"DNS: {e}"

    # Vérifier SSH et dispynode via pgrep
    if sys.platform == 'win32':
        cmd = f'ssh -o ConnectTimeout=4 -o BatchMode=yes pi@{hostname} "pgrep -f dispynode" 2>$null'
    else:
        cmd = f"ssh -o ConnectTimeout=4 -o BatchMode=yes pi@{hostname} 'pgrep -f dispynode' 2>/dev/null"

    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=6)
        if res.returncode == 0 and res.stdout.strip():
            pid = res.stdout.strip().split('\n')[0]
            return True, f"{ip} PID {pid}"
        return False, f"{ip} dispynode inactif"
    except Exception as e:
        return False, f"SSH: {e}"


def main():
    print("CryptoCluster - Health Checks")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Redis
    section("Redis")
    redis_ok, redis_msg = check_redis()
    print(f"{('✓' if redis_ok else '✗')} Redis: {redis_msg} (host={REDIS_HOST}:{REDIS_PORT})")

    # InfluxDB
    section("InfluxDB")
    influx_ok, influx_msg = check_influx()
    print(f"{('✓' if influx_ok else '✗')} InfluxDB: {influx_msg} (host={INFLUX_HOST}:{INFLUX_PORT}, db={INFLUX_DATABASE})")

    # Workers
    section("Workers Dispy")
    # lecture simple de inventory/nodes.yaml (sans dépendance yaml)
    workers = []
    inv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'inventory', 'nodes.yaml')
    try:
        with open(inv_path, 'r', encoding='utf-8') as f:
            lines = f.read().splitlines()
        in_workers = False
        for line in lines:
            s = line.strip()
            if s.startswith('workers:'):
                in_workers = True
                continue
            if in_workers:
                if s.startswith('- '):
                    workers.append(s[2:].strip())
                elif s and not s.startswith('#'):
                    # fin de la section
                    in_workers = False
    except Exception as e:
        print(f"⚠ Impossible de lire inventory/nodes.yaml: {e}")

    ok_count = 0
    for w in workers:
        ok, msg = check_worker(w)
        print(f"{('✓' if ok else '✗')} {w}: {msg}")
        if ok:
            ok_count += 1

    print("\nRésumé")
    print(f"- Redis: {'OK' if redis_ok else 'KO'}")
    print(f"- InfluxDB: {'OK' if influx_ok else 'KO'}")
    print(f"- Workers: {ok_count}/{len(workers)} OK")

    # code de sortie: 0 si tout va bien, 1 sinon
    if not redis_ok or not influx_ok or ok_count == 0:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())



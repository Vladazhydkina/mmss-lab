#!/usr/bin/env bash
set -e
export COMPOSE_FILE=smart/docker-compose.yml
STEP=30
export MAX_ROWS=10000
export UPLINK_KBPS=${UPLINK_KBPS:-500}
HZ_LIST=${HZ_LIST:-"10 50 100 130 150 180 220 270 310"}
docker compose down -v
docker compose build
docker compose up -d edge-broker gateway cloud-broker collector
for HZ in $HZ_LIST; do
  echo "$(date +%T) HZ=$HZ: $((3*HZ)) повідомлень/с"
  HZ=$HZ DURATION=$STEP docker compose up -d sensors
  sleep $((STEP + 5))
  until docker compose logs --tail 1 gateway | grep -q "буфер=0 "; do
    sleep 2
  done
done
docker compose exec -T collector python stats.py --csv > results/load.csv
cat results/load.csv

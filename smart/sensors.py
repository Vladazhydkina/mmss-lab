import json
import math
import os
import random
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt

BROKER = os.environ.get("BROKER", "localhost")
HZ = float(os.environ.get("HZ", "1"))
DURATION = float(os.environ.get("DURATION", "0"))
DROP = float(os.environ.get("DROP", "0"))
DUP = float(os.environ.get("DUP", "0"))
LATE = float(os.environ.get("LATE", "0"))
BAD = float(os.environ.get("BAD", "0"))
BOOT_FILE = Path(os.environ.get("BOOT_FILE", "data/boot.txt"))

SITE, ROOM = "fittrack", "u101"

SENSORS = [
    ("weight-1", "weight", "kg", 0.5, lambda t: 60 + 20 * math.sin(t / 300)),
    ("reps-1", "reps", "rep", 0.8, lambda t: 10 + 4 * math.sin(t / 600)),
    ("haptic-1", "haptic", "state", 0, lambda t: 1 if (t % 4) < 1 else 0),
]


def sample_val(qty, noise, model, t):
    if qty == "haptic":
        return int(model(t))
    if qty == "reps":
        return max(0, int(round(model(t) + random.gauss(0, noise))))
    return round(max(0.0, model(t) + random.gauss(0, noise)), 1)


def next_boot():
    boot = int(BOOT_FILE.read_text()) + 1 if BOOT_FILE.exists() else 1
    BOOT_FILE.parent.mkdir(parents=True, exist_ok=True)
    BOOT_FILE.write_text(str(boot))
    return boot


def connect(name):
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"{ROOM}-{name}",
    )
    state = f"{SITE}/{ROOM}/{name}/state"
    client.will_set(state, "offline", qos=1, retain=True)
    client.connect_async(BROKER, 1883, keepalive=30)
    client.loop_start()
    while not client.is_connected():
        time.sleep(0.1)
    client.publish(state, "online", qos=1, retain=True)
    return client


def main():
    boot = next_boot()
    print(f"Підключення до {BROKER}...", flush=True)
    clients = [connect(s[0]) for s in SENSORS]
    seq = [0] * len(SENSORS)
    stats = dict(published=0, drop=0, dup=0, late=0, bad=0)
    held = None
    period = 1 / (HZ * len(SENSORS))
    start = next_t = time.monotonic()
    print(f"boot={boot}, HZ={HZ}, сенсорів: {len(SENSORS)}", flush=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    i = 0
    try:
        while not DURATION or time.monotonic() - start < DURATION:
            k = i % len(SENSORS)
            name, qty, unit, noise, model = SENSORS[k]
            now = time.time()
            msg = {
                "dev": f"{ROOM}-{name}",
                "boot": boot,
                "seq": seq[k],
                "ts": datetime.now(timezone.utc)
                .isoformat(timespec="milliseconds")
                .replace("+00:00", "Z"),
                "qty": qty,
                "val": sample_val(qty, noise, model, now),
                "unit": unit,
            }
            seq[k] += 1
            topic = f"{SITE}/{ROOM}/{name}/tele"
            body = json.dumps(msg, separators=(",", ":"))
            faults = i >= len(SENSORS)
            r = random.random()
            if faults and r < DROP:
                stats["drop"] += 1
            elif faults and r < DROP + LATE and held is None:
                held = (k, topic, body)
                stats["late"] += 1
            else:
                clients[k].publish(topic, body)
                stats["published"] += 1
                if faults and random.random() < DUP:
                    clients[k].publish(topic, body)
                    stats["dup"] += 1
                if held and held[0] == k:
                    clients[k].publish(held[1], held[2])
                    held = None
                    stats["published"] += 1
            if faults and random.random() < BAD:
                clients[k].publish(topic, body[: len(body) // 2])
                stats["bad"] += 1
            i += 1
            next_t += period
            time.sleep(max(0.0, next_t - time.monotonic()))
    except KeyboardInterrupt:
        pass
    finally:
        if held:
            clients[held[0]].publish(held[1], held[2])
            stats["published"] += 1
        for (name, *_), client in zip(SENSORS, clients):
            client.publish(
                f"{SITE}/{ROOM}/{name}/state",
                "offline",
                qos=1,
                retain=True,
            ).wait_for_publish(2)
            client.disconnect()
            client.loop_stop()
        print(f"Підсумок: {stats}", flush=True)


if __name__ == "__main__":
    main()

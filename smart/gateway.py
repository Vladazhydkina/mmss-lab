import os
import queue
import sqlite3
import time

import paho.mqtt.client as mqtt

EDGE = os.environ.get("EDGE_BROKER", "edge-broker")
CLOUD = os.environ.get("CLOUD_BROKER", "cloud-broker")
DB = os.environ.get("DB", "data/outbox.db")
MAX_ROWS = int(os.environ.get("MAX_ROWS", "50000"))
UPLINK = 1000 * float(os.environ.get("UPLINK_KBPS", "0"))
BATCH = 100
TOPIC = "fittrack/+/+/tele"

inbox = queue.Queue()


def main():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    db = sqlite3.connect(DB)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    db.execute(
        "CREATE TABLE IF NOT EXISTS outbox ("
        "id INTEGER PRIMARY KEY, topic TEXT, payload BLOB)"
    )

    edge = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="u101-gw-edge",
    )
    edge.on_connect = lambda c, *_: c.subscribe(TOPIC, qos=0)
    edge.on_message = lambda c, u, msg: inbox.put((msg.topic, msg.payload))

    cloud = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="u101-gw-cloud",
    )
    cloud.max_queued_messages_set(BATCH)

    for client, host in ((edge, EDGE), (cloud, CLOUD)):
        client.reconnect_delay_set(1, 5)
        client.connect_async(host, 1883, keepalive=10)
        client.loop_start()

    dropped, idle, report = 0, False, time.monotonic()
    while True:
        rows = []
        if idle:
            try:
                rows.append(inbox.get(timeout=0.5))
            except queue.Empty:
                pass
        while not inbox.empty():
            rows.append(inbox.get())
        if rows:
            with db:
                db.executemany(
                    "INSERT INTO outbox (topic, payload) VALUES (?, ?)",
                    rows,
                )

        first, last = db.execute(
            "SELECT MIN(id), MAX(id) FROM outbox"
        ).fetchone()
        backlog = last - first + 1 if first is not None else 0
        if backlog > MAX_ROWS:
            with db:
                db.execute(
                    "DELETE FROM outbox WHERE id <= ?",
                    (last - MAX_ROWS,),
                )
            dropped += backlog - MAX_ROWS
            backlog = MAX_ROWS

        done, start = [], time.monotonic()
        if cloud.is_connected():
            batch = db.execute(
                "SELECT id, topic, payload FROM outbox ORDER BY id LIMIT ?",
                (BATCH,),
            ).fetchall()
            sent = [
                (rid, cloud.publish(topic, payload, qos=1))
                for rid, topic, payload in batch
            ]
            for rid, info in sent:
                try:
                    info.wait_for_publish(timeout=2)
                except (ValueError, RuntimeError):
                    break
                if not info.is_published():
                    break
                done.append(rid)
            if done:
                with db:
                    db.execute("DELETE FROM outbox WHERE id <= ?", (done[-1],))
            if done and UPLINK:
                size = sum(len(t) + len(p) for _, t, p in batch[: len(done)])
                time.sleep(max(0.0, start + 8 * size / UPLINK - time.monotonic()))

        idle = not done
        if time.monotonic() - report >= 2:
            link = "так" if cloud.is_connected() else "ні"
            print(
                f"буфер={backlog} відкинуто={dropped} зв'язок={link}",
                flush=True,
            )
            report = time.monotonic()


if __name__ == "__main__":
    main()

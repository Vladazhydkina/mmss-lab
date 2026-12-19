# FitTrack — архітектурний опис і прототипи системи (ЛР1–ЛР4)

Навчальний репозиторій із дисципліни «Архітектури мультимедійних та смартсистем» (КПІ ім. Ігоря Сікорського, кафедра ПЗКС). **FitTrack** — кросплатформна мобільна смартсистема (React Native + Supabase) для фіксації метрик підходів, таймера відпочинку з Haptics, адаптивної доставки відеоінструкцій і локального інтелектуального аналізу кадрів.

Підсумковий архітектурний опис (усі 7 розділів, реєстр `ADR-0001`–`0007`, матриця вимог і сценарій доповіді): **`docs/architecture.md`**.

## Структура репозиторію

* `docs/` — специфікація вимог і звіти:
  * `architecture.md` — підсумковий архітектурний опис (ЛР1–ЛР4);
  * `requirements.md`, `quality-scenarios.md` — вимоги (`FR-01`–`08`, `NFR-01`–`05`) і сценарії (`QS-01`, `QS-02`);
  * `pipeline.md`, `streaming.md` — конвеєр кодування відео та адаптивний потік HLS (ЛР2);
  * `telemetry.md`, `deployment.md` — телеметрія MQTT, шаблони, розрив зв'язку й навантаження (ЛР3);
  * `inference.md` — ONNX-модель у конвеєрі, квантування, точність і вибір розміщення (ЛР4);
  * `diagrams/` — `context`, `components`, `deployment` (`.mmd` і `.svg`);
  * `adr/` — архітектурні рішення `0001`–`0007`.
* `pipeline/` — `pipeline.py` (еталон із рамками ONNX, порівняння H.264 і AV1) та `requirements.txt`.
* `stream/` — `package.sh` (HLS `720p/480p/360p`, сегменти `2` с), `player.html` і `vendor/hls.min.js`.
* `smart/` — Docker-стенд `edge-cloud`: `docker-compose.yml`, `Dockerfile`, `broker/mosquitto.conf`, `sensors.py`, `gateway.py`, `collector.py`, `stats.py`, `loadtest.sh`, `plot.py`, `requirements.txt`.
* `ai/` — інтелектуальний модуль: `detect.py`, `quantize.py`, `bench.py`, `accuracy.py`, `summary.py`, `requirements.txt` і паспорт моделі `models/README.md`.
* `results/` — числові результати (`encoding.csv`, `qoe.csv`, `load.csv`, `latency.png`, `people.csv`, `inference.csv`, `labels.csv`, `accuracy.csv`, `placement.csv`).

*Великі файли (відео `data/`, сегменти `.ts`/`.m4s`, моделі `ai/models/*.onnx`) у Git не зберігаються.*

## Установлення залежностей і моделі

1. Створити й активувати віртуальне середовище Python 3.12+:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r pipeline/requirements.txt -r smart/requirements.txt -r ai/requirements.txt
```

2. Помістити тестове відео (`1920×1080`, `30` кадр/с, `60` с) у `data/source.mp4` (джерело й ліцензія — у `docs/pipeline.md`).
3. Завантажити модель `SSD-MobileNet v1` і звірити SHA-256 (`b8fba5e404077d4048d27fcd1667e85e27e192eb9bf51e696c46a3acd7d21058`, див. `ai/models/README.md`):

```bash
mkdir -p ai/models
curl -L -o ai/models/ssd_mobilenet_v1_12.onnx \
  https://github.com/onnx/models/raw/main/validated/vision/object_detection_segmentation/ssd-mobilenetv1/model/ssd_mobilenet_v1_12.onnx
python -c "import hashlib; print(hashlib.sha256(open('ai/models/ssd_mobilenet_v1_12.onnx','rb').read()).hexdigest())"
```

## Запуск складників

* **ЛР2 — конвеєр, HLS і плеєр:**

```bash
python pipeline/pipeline.py
bash stream/package.sh
python -m http.server 8000 --directory stream
```

  Відкрийте `http://localhost:8000/player.html` у браузері.

* **ЛР3 — розподілений контур телеметрії (`Docker Compose`):**

```bash
docker compose -f smart/docker-compose.yml up -d
python smart/stats.py
bash smart/loadtest.sh
python smart/plot.py
```

* **ЛР4 — модель ONNX, квантування, вимірювання і зведена таблиця:**

```bash
python ai/detect.py
python ai/quantize.py
EDGE_THREADS=1 UPLINK_KBPS=1000 RTT_MS=20 python ai/bench.py edge float32
python ai/accuracy.py
python ai/summary.py
```

* **Повторна генерація SVG-діаграм:**

```bash
cd docs/diagrams
for f in context components deployment; do
  npx -y @mermaid-js/mermaid-cli -i "$f.mmd" -o "$f.svg"
done
```

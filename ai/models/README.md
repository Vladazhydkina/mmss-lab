# Модель SSD-MobileNet v1 (ONNX)

* **Файл (локально, не в Git):** `ai/models/ssd_mobilenet_v1_12.onnx` (28 MiB / ~29,5 МБ)
* **Джерело:** репозиторій `onnx/models`, каталог `validated/vision/object_detection_segmentation/ssd-mobilenetv1/model`
* **Адреса завантаження:** `https://github.com/onnx/models/raw/main/validated/vision/object_detection_segmentation/ssd-mobilenetv1/model/ssd_mobilenet_v1_12.onnx`
* **Ліцензія:** MIT
* **SHA-256:** `b8fba5e404077d4048d27fcd1667e85e27e192eb9bf51e696c46a3acd7d21058`
* **Версія набору операторів (opset):** 12
* **Набір даних:** COCO

## Вхід і виходи

* **Вхід:**
  * `inputs`: `['unk__6578', 'unk__6579', 'unk__6580', 3]`, `tensor(uint8)` — батч кадрів RGB (у `ai/detect.py` використовується форма `1×300×300×3`).
* **Виходи:**
  * `detection_boxes`: `['unk__6581', 'unk__6582', 4]`, `tensor(float)` — нормалізовані координати рамок `(y0, x0, y1, x1)`.
  * `detection_classes`: `['unk__6583', 'unk__6584']`, `tensor(float)` — ідентифікатори класів COCO.
  * `detection_scores`: `['unk__6585', 'unk__6586']`, `tensor(float)` — оцінки впевненості.
  * `num_detections`: `['unk__6587']`, `tensor(float)` — кількість виявлень.

## Використання в FitTrack та обмеження

* **Клас:** `1` (`person` у COCO), поріг упевненості `THRESHOLD = 0.45` (підібрано на зміщеній вибірці `shift=0.5`, окремій від `data/eval/`).
* **Функція:** контроль присутності та кількості людей у кадрі відеоінструкції вправи `Bulgarian Split Squat` із допустимою похибкою 1 особа.
* **Обмеження:** модель знає лише класи COCO, тому не розпізнає спеціалізований спортінвентар (наприклад, гантелі чи лаву) і не виконує оцінювання пози для автоматичного підрахунку повторень.

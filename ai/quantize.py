import os

from onnxruntime.quantization import (
    CalibrationDataReader,
    QuantFormat,
    quantize_static,
)

from detect import MODELS, Detector, sample


class Reader(CalibrationDataReader):
    def __init__(self, det, frames):
        self.name = det.name
        self.data = iter([det.pre(f) for f in frames])

    def get_next(self):
        x = next(self.data, None)
        return None if x is None else {self.name: x}


det = Detector("float32")
quantize_static(
    MODELS["float32"],
    MODELS["int8"],
    Reader(det, sample(100, shift=0.5)),
    quant_format=QuantFormat.QDQ,
    op_types_to_quantize=["Conv"],
)
for variant, path in MODELS.items():
    print(f"{variant}: {os.path.getsize(path) / 1e6:.1f} МБ")

import cv2
import numpy as np
import onnxruntime as ort

SRC = "data/source.mp4"
MODELS = {
    "float32": "ai/models/ssd_mobilenet_v1_12.onnx",
    "int8": "ai/models/ssd_mobilenet_v1_12_int8.onnx",
}
SIZE = 300
CLASS_ID = 1
THRESHOLD = 0.45


class Detector:
    def __init__(self, variant="float32", threads=0):
        so = ort.SessionOptions()
        so.intra_op_num_threads = threads
        self.sess = ort.InferenceSession(
            MODELS[variant], so, providers=["CPUExecutionProvider"]
        )
        self.name = self.sess.get_inputs()[0].name

    def pre(self, frame):
        small = cv2.resize(frame, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        return cv2.cvtColor(small, cv2.COLOR_BGR2RGB)[np.newaxis]

    def infer(self, x):
        return self.sess.run(None, {self.name: x})

    def post(self, out):
        boxes, classes, scores = out[0][0], out[1][0], out[2][0]
        keep = (classes == CLASS_ID) & (scores >= THRESHOLD)
        return boxes[keep].tolist()

    def __call__(self, frame):
        return self.post(self.infer(self.pre(frame)))


def sample(count, shift=0.0):
    cap = cv2.VideoCapture(SRC)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = []
    for i in range(count):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int((i + shift) * total / count))
        ok, frame = cap.read()
        if ok:
            frames.append(frame)
    cap.release()
    return frames


if __name__ == "__main__":
    det = Detector()
    for t in det.sess.get_inputs() + det.sess.get_outputs():
        print(t.name, t.shape, t.type)
    print("Людей у кадрах:", [len(det(f)) for f in sample(10)])

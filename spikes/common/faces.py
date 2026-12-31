import cv2, numpy as np
MODELS = "/models"

class Faces:
    def __init__(self, score=0.8):
        self.det = cv2.FaceDetectorYN.create(f"{MODELS}/yunet.onnx", "", (320, 320), score, 0.3, 50)
        self.rec = cv2.FaceRecognizerSF.create(f"{MODELS}/sface.onnx", "")
    def detect(self, img, side=960):
        """Boxes in img pixels; detection runs on a copy at most `side` long."""
        s = min(1.0, side / max(img.shape[:2]))
        small = cv2.resize(img, None, fx=s, fy=s) if s < 1 else img
        self.det.setInputSize((small.shape[1], small.shape[0]))
        _, f = self.det.detect(small)
        if f is None: return np.zeros((0, 15), np.float32)
        f = f.copy(); f[:, :14] /= s
        return f
    def embed(self, img, face):
        v = self.rec.feature(self.rec.alignCrop(img, face)).ravel()
        return v / np.linalg.norm(v)

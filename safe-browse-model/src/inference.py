"""API dự đoán dùng lại sau khi huấn luyện, để giai đoạn sau gắn vào extension."""

from __future__ import annotations

from src.preprocess import preprocess

LABELS = {0: "CLEAN", 1: "OFFENSIVE", 2: "HATE"}


class ToxicTextClassifier:
    """Phân loại một đoạn chữ và quyết định có nên làm mờ hay không.

    Extension trình duyệt chưa chạy trong giai đoạn này. Hợp đồng đầu ra cố định
    để phần lọc/làm mờ gọi lại mà không phụ thuộc cách huấn luyện.
    """

    def __init__(self, pipeline, threshold: float = 0.5):
        self.pipeline = pipeline
        self.threshold = threshold
        self.labels = dict(LABELS)

    def predict(self, text: str) -> dict:
        cleaned = preprocess(text)
        clf = self.pipeline.named_steps["clf"]
        proba = self.pipeline.predict_proba([cleaned])[0]
        classes = [int(c) for c in clf.classes_]
        proba_map = {label: float(score) for label, score in zip(classes, proba)}
        label_id = max(proba_map, key=proba_map.get)
        harmful_score = float(1.0 - proba_map.get(0, 0.0))
        return {
            "text": text,
            
            "cleaned": cleaned,
            "label_id": label_id,
            "label": self.labels[label_id],
            "probabilities": {
                self.labels[label]: round(proba_map.get(label, 0.0), 4)
                for label in self.labels
            },
            "harmful_score": round(harmful_score, 4),
            "should_blur": bool(label_id != 0 and harmful_score >= self.threshold),
        }

"""Tiền xử lý câu tiếng Việt trên mạng xã hội trước khi đưa vào mô hình."""

from __future__ import annotations

import re

_URL = re.compile(r"https?://\S+|www\.\S+", flags=re.IGNORECASE)
_MENTION = re.compile(r"@\w+")
_ELONG = re.compile(r"(.)\1{2,}", flags=re.UNICODE)
_NON_WORD = re.compile(r"[^\w\s]", flags=re.UNICODE)
_SPACE = re.compile(r"\s+")


def preprocess(text: str) -> str:
    """Chuẩn hóa bình luận: chữ thường, bỏ link/mention, gom ký tự lặp, bỏ ký tự nhiễu."""
    text = "" if text is None else str(text)
    text = text.lower()
    text = _URL.sub(" ", text)
    text = _MENTION.sub(" ", text)
    text = _ELONG.sub(r"\1\1", text)
    text = _NON_WORD.sub(" ", text)
    text = _SPACE.sub(" ", text).strip()
    return text

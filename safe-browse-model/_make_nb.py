# -*- coding: utf-8 -*-
"""Tạo buildModel.ipynb. Chạy một lần rồi có thể xóa file này."""

import nbformat as nbf

nb = nbf.v4.new_notebook()
nb.metadata["kernelspec"] = {
    "display_name": "Python (safeBrowse)",
    "language": "python",
    "name": "python3",
}
nb.metadata["language_info"] = {"name": "python", "pygments_lexer": "ipython3"}

cells = []


def md(source: str) -> None:
    cells.append(nbf.v4.new_markdown_cell(source.strip() + "\n"))


def code(source: str) -> None:
    cells.append(nbf.v4.new_code_cell(source.strip() + "\n"))


md(
    """
# Xây dựng mô hình nhận diện ngôn từ thô tục / độc hại

**Đề tài:** Nghiên cứu và phát triển tiện ích mở rộng trên trình duyệt hỗ trợ lọc và làm mờ nội dung độc hại sử dụng trí tuệ nhân tạo.

**Mốc này làm gì:** huấn luyện mô hình phân loại *văn bản tiếng Việt* thành ba mức `CLEAN` (bình thường), `OFFENSIVE` (thô tục), `HATE` (thù ghét). Extension trình duyệt làm mờ nội dung là giai đoạn sau; notebook này chốt bài toán, dữ liệu, baseline và file mô hình để extension gọi lại.

**Cách chạy:** mở notebook bằng kernel của thư mục `myvenv`, chạy lần lượt từ trên xuống (Run All). Cài thư viện trước đó:

```text
myvenv\\Scripts\\python.exe -m pip install -r requirements.txt
```
"""
)

md(
    """
## 1. Bài toán

Đầu vào là một đoạn chữ (bình luận, tiêu đề, nội dung bài trên trang). Đầu ra gồm:

| Nhãn | Ý nghĩa | Việc extension sẽ làm sau |
| --- | --- | --- |
| CLEAN (0) | Không có ngôn từ độc hại | Giữ nguyên |
| OFFENSIVE (1) | Chửi tục, xúc phạm | Làm mờ |
| HATE (2) | Công kích, thù ghét | Làm mờ |

Ba lớp giữ đúng bộ dữ liệu chuẩn, để còn phân tích được mức độ. Quyết định làm mờ ở giai đoạn tích hợp là quyết định nhị phân: khác `CLEAN` thì che.

Vì lớp `CLEAN` chiếm phần lớn, accuracy dễ cao dù mô hình bỏ sót câu độc hại. Thước đo chính khi báo cáo là **macro-F1** (trung bình F1 ba lớp, không thiên về lớp đông).
"""
)

code(
    """
from pathlib import Path
import os
import sys
import json
import platform

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import sklearn

ROOT = Path.cwd().resolve()
if not (ROOT / "src" / "preprocess.py").exists():
    raise FileNotFoundError(
        "Hãy chạy notebook tại thư mục gốc safeBrowse, nơi có thư mục src."
    )
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.preprocess import preprocess

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
LABELS = {0: "CLEAN", 1: "OFFENSIVE", 2: "HATE"}
LABEL_ORDER = [0, 1, 2]

DATA_DIR = ROOT / "data" / "raw"
REPORT_DIR = ROOT / "reports"
MODEL_DIR = ROOT / "models"
for folder in (DATA_DIR, REPORT_DIR, MODEL_DIR):
    folder.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 120

try:
    get_ipython().run_line_magic("matplotlib", "inline")
except Exception:
    pass

print("python", platform.python_version())
print("pandas", pd.__version__)
print("scikit-learn", sklearn.__version__)
print("Thư mục dự án:", ROOT)
"""
)

md(
    """
## 2. Dữ liệu UIT-ViHSD

Dùng bộ **UIT-ViHSD** (Luu, Nguyen, Nguyen, 2021, *A Large-Scale Dataset for Hate Speech Detection on Vietnamese Social Media Texts*): khoảng 33 nghìn bình luận mạng xã hội, đã chia sẵn train / validation / test. Nhãn do người annotator gán, trùng schema ở mục 1.

Notebook tải bản CSV công khai trên Hugging Face (`ura-hcmut/UIT-ViHSD`). Nếu file đã có trong `data/raw` thì không tải lại.
"""
)

code(
    """
import urllib.request

FILES = {
    "train": "https://huggingface.co/datasets/ura-hcmut/UIT-ViHSD/resolve/main/ViHSD_train.csv",
    "validation": "https://huggingface.co/datasets/ura-hcmut/UIT-ViHSD/resolve/main/ViHSD_validation.csv",
    "test": "https://huggingface.co/datasets/ura-hcmut/UIT-ViHSD/resolve/main/ViHSD_test.csv",
}


def download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        print(f"Đã có sẵn {dest.name}")
        return
    request = urllib.request.Request(url, headers={"User-Agent": "safeBrowse-student-project"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            dest.write_bytes(response.read())
    except Exception as exc:
        raise RuntimeError(f"Không tải được dữ liệu từ {url}") from exc
    print(f"Đã tải {dest.name} ({dest.stat().st_size:,} byte)")


def load_split(name: str) -> pd.DataFrame:
    path = DATA_DIR / f"ViHSD_{name}.csv"
    download(FILES[name], path)
    frame = pd.read_csv(path)
    missing = {"free_text", "label_id"} - set(frame.columns)
    if missing:
        raise ValueError(f"{path.name} thiếu cột {missing}")
    frame = frame.dropna(subset=["free_text", "label_id"]).copy()
    frame["free_text"] = frame["free_text"].astype(str)
    frame["label_id"] = frame["label_id"].astype(int)
    unknown = sorted(set(frame["label_id"]) - set(LABELS))
    if unknown:
        raise ValueError(f"{path.name} có nhãn lạ: {unknown}")
    return frame


train_df = load_split("train")
val_df = load_split("validation")
test_df = load_split("test")

sizes = pd.DataFrame(
    {
        "tập": ["train", "validation", "test"],
        "số câu": [len(train_df), len(val_df), len(test_df)],
    }
)
display(sizes)
print("Tổng số câu:", int(sizes["số câu"].sum()))
"""
)

code(
    """
records = []
for split_name, frame in [("Train", train_df), ("Validation", val_df), ("Test", test_df)]:
    for label_id in LABEL_ORDER:
        count = int((frame["label_id"] == label_id).sum())
        records.append(
            {
                "Tập": split_name,
                "Nhãn": LABELS[label_id],
                "Số câu": count,
                "Tỷ lệ (%)": round(100 * count / len(frame), 2),
            }
        )
distribution = pd.DataFrame(records)
display(distribution)

fig, ax = plt.subplots(figsize=(8, 4.5))
sns.barplot(data=distribution, x="Nhãn", y="Tỷ lệ (%)", hue="Tập", ax=ax)
ax.set_title("Phân bố nhãn UIT-ViHSD — lớp CLEAN chiếm đa số")
ax.set_xlabel("")
fig.tight_layout()
fig.savefig(REPORT_DIR / "phan_bo_nhan.png", dpi=150, bbox_inches="tight")
plt.show()

lengths = train_df["free_text"].str.len()
fig, ax = plt.subplots(figsize=(8, 4))
ax.hist(lengths.clip(upper=400), bins=40, color="#4C78A8", edgecolor="white")
ax.set_title("Độ dài bình luận tập train (cắt trục ngang tại 400 ký tự)")
ax.set_xlabel("Số ký tự")
ax.set_ylabel("Số bình luận")
fig.tight_layout()
fig.savefig(REPORT_DIR / "do_dai_binh_luan.png", dpi=150, bbox_inches="tight")
plt.show()

overlap = len(set(train_df["free_text"]) & set(test_df["free_text"]))
print(f"Độ dài train: trung bình {lengths.mean():.0f} ký tự, trung vị {lengths.median():.0f}, tối đa {lengths.max()}.")
print(f"Số câu trùng nguyên văn giữa train và test: {overlap}.")
"""
)

md(
    """
## 3. Tiền xử lý

Bình luận mạng xã hội lẫn link, mention, emoji và ký tự kéo dài (`nguuu`). Hàm `preprocess` đưa về chữ thường, bỏ URL và mention, gom ký tự lặp quá 2 lần, bỏ ký tự không phải chữ/số.

Chưa tách từ tiếng Việt. Word n-gram bắt cụm viết đúng, character n-gram bắt teencode và lỗi gõ. Bước PhoBERT sau này mới cần bộ tách từ.
"""
)

code(
    """
for frame in (train_df, val_df, test_df):
    frame["text"] = frame["free_text"].map(preprocess)

preview = train_df.loc[train_df["label_id"].eq(0), ["free_text", "text"]].head(4)
preview = preview.rename(columns={"free_text": "gốc", "text": "sau tiền xử lý"})
display(preview)

empty = int((train_df["text"].str.len() == 0).sum())
print(f"Số câu train rỗng sau tiền xử lý: {empty}")
"""
)

md(
    """
## 4. Mô hình baseline

Baseline để có số liệu đối chứng trước khi fine-tune PhoBERT:

1. TF-IDF word n-gram (1–2), tối đa 30.000 đặc trưng.
2. TF-IDF character n-gram (3–5), tối đa 20.000 đặc trưng.
3. Logistic Regression, `class_weight="balanced"` để lớp `OFFENSIVE` và `HATE` không bị bỏ qua, `solver="lbfgs"`.

`C` chọn trên tập **validation** theo macro-F1. Tập **test** chỉ chấm một lần, sau khi đã chốt `C`. Mô hình báo cáo được huấn luyện trên train, không trộn validation vào, để con số test còn ý nghĩa.
"""
)

code(
    """
import time

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline

X_train, y_train = train_df["text"], train_df["label_id"]
X_val, y_val = val_df["text"], val_df["label_id"]
X_test, y_test = test_df["text"], test_df["label_id"]


def build_pipeline(C: float) -> Pipeline:
    features = FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    max_features=30_000,
                    min_df=2,
                    sublinear_tf=True,
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    max_features=20_000,
                    min_df=2,
                    sublinear_tf=True,
                ),
            ),
        ]
    )
    classifier = LogisticRegression(
        C=C,
        class_weight="balanced",
        solver="lbfgs",
        max_iter=400,
        n_jobs=1,
        random_state=RANDOM_STATE,
    )
    return Pipeline([("features", features), ("clf", classifier)])


val_rows = []
best_pipeline = None
best_C = None
best_val_f1 = -1.0

for C in (0.5, 1.0, 4.0):
    pipeline = build_pipeline(C)
    started = time.perf_counter()
    pipeline.fit(X_train, y_train)
    elapsed = time.perf_counter() - started
    val_pred = pipeline.predict(X_val)
    val_f1 = f1_score(y_val, val_pred, average="macro", zero_division=0)
    val_acc = accuracy_score(y_val, val_pred)
    val_rows.append(
        {
            "C": C,
            "macro-F1 validation": round(float(val_f1), 4),
            "accuracy validation": round(float(val_acc), 4),
            "thời gian train (giây)": round(elapsed, 1),
        }
    )
    print(f"C={C:<3}  val macro-F1={val_f1:.4f}  ({elapsed:.1f}s)")
    if val_f1 > best_val_f1:
        best_val_f1 = float(val_f1)
        best_C = C
        best_pipeline = pipeline

val_results = pd.DataFrame(val_rows)
display(val_results)
print(f"Chọn C = {best_C} vì macro-F1 validation cao nhất ({best_val_f1:.4f}).")
"""
)

md(
    """
## 5. Đánh giá trên tập test

Macro-F1 là số chính. Accuracy để tham khảo, vì dữ liệu lệch về `CLEAN`. Thêm chỉ số nhị phân "có độc hại hay không" (`label != CLEAN`): đây là quyết định mà extension dùng để làm mờ.
"""
)

code(
    """
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_fscore_support

names = [LABELS[i] for i in LABEL_ORDER]
y_pred = best_pipeline.predict(X_test)
report_text = classification_report(y_test, y_pred, labels=LABEL_ORDER, target_names=names, digits=3, zero_division=0)
report = classification_report(
    y_test,
    y_pred,
    labels=LABEL_ORDER,
    target_names=names,
    digits=4,
    output_dict=True,
    zero_division=0,
)
print(report_text)
(REPORT_DIR / "classification_report.txt").write_text(report_text, encoding="utf-8")

test_macro_f1 = float(report["macro avg"]["f1-score"])
test_accuracy = float(report["accuracy"])
test_weighted_f1 = float(report["weighted avg"]["f1-score"])

y_true_bin = (y_test.to_numpy() != 0).astype(int)
y_pred_bin = (np.asarray(y_pred) != 0).astype(int)
bin_p, bin_r, bin_f, _ = precision_recall_fscore_support(
    y_true_bin, y_pred_bin, average="binary", zero_division=0
)
print(
    "Nhị phân (độc hại = OFFENSIVE hoặc HATE) trên test: "
    f"precision={bin_p:.3f}  recall={bin_r:.3f}  F1={bin_f:.3f}"
)

cm = confusion_matrix(y_test, y_pred, labels=LABEL_ORDER)
cm_norm = confusion_matrix(y_test, y_pred, labels=LABEL_ORDER, normalize="true")
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=names, yticklabels=names, ax=axes[0], cbar=False)
axes[0].set_title("Số câu")
axes[0].set_xlabel("Dự đoán")
axes[0].set_ylabel("Nhãn đúng")
sns.heatmap(cm_norm, annot=True, fmt=".2f", cmap="Blues", xticklabels=names, yticklabels=names, ax=axes[1], cbar=False)
axes[1].set_title("Tỷ lệ theo hàng (nhãn đúng)")
axes[1].set_xlabel("Dự đoán")
axes[1].set_ylabel("")
fig.suptitle("Ma trận nhầm trên tập test")
fig.tight_layout()
fig.savefig(REPORT_DIR / "confusion_matrix.png", dpi=150, bbox_inches="tight")
plt.show()
"""
)

code(
    """
# Ngưỡng làm mờ xem trên validation, chưa dùng để sửa điểm test.
proba_val = best_pipeline.predict_proba(X_val)
class_list = [int(c) for c in best_pipeline.named_steps["clf"].classes_]
clean_col = class_list.index(0)
harmful_score_val = 1.0 - proba_val[:, clean_col]
y_val_bin = (y_val.to_numpy() != 0).astype(int)

threshold_rows = []
for threshold in (0.50, 0.60, 0.70, 0.80):
    pred_bin = (harmful_score_val >= threshold).astype(int)
    p, r, f, _ = precision_recall_fscore_support(y_val_bin, pred_bin, average="binary", zero_division=0)
    threshold_rows.append(
        {
            "ngưỡng harmful_score": threshold,
            "precision": round(float(p), 3),
            "recall": round(float(r), 3),
            "F1": round(float(f), 3),
        }
    )
threshold_table = pd.DataFrame(threshold_rows)
display(threshold_table)
print("Tăng ngưỡng thì ít làm mờ nhầm câu sạch hơn, và cũng bỏ sót nhiều câu độc hại hơn.")
"""
)

md(
    """
## 6. Từ nào kéo mô hình về từng lớp

Hệ số dương lớn là n-gram nghiêng về lớp đó. Đây là cách kiểm tra mô hình có bám ngôn từ thô tục thật, hay chỉ học lệch chủ đề. Bảng dưới đây có từ tục vì đó là tín hiệu của bài toán.
"""
)

code(
    """
vectorizer = best_pipeline.named_steps["features"]
classifier = best_pipeline.named_steps["clf"]
feature_names = vectorizer.get_feature_names_out()

for row, class_id in enumerate(classifier.classes_):
    weights = classifier.coef_[row]
    top_index = np.argsort(weights)[-8:][::-1]
    print(f"\\n{LABELS[int(class_id)]}")
    for index in top_index:
        kind, token = feature_names[index].split("__", 1)
        print(f"  {weights[index]:6.3f}  [{kind}] {token}")
"""
)

md(
    """
## 7. Vài câu test bị gán sai

In tối đa 4 câu độc hại bị cho là sạch (bỏ sót) và 4 câu sạch bị cho là độc hại (làm mờ nhầm). Nội dung lấy từ tập test, có ngôn từ thô tục. Khi chiếu slide có thể chỉ nêu số liệu, không cần đọc to các câu này.
"""
)

code(
    """
proba_test = best_pipeline.predict_proba(X_test)
view = test_df.copy()
view["pred"] = np.asarray(y_pred)
view["p_clean"] = proba_test[:, clean_col]
view["câu"] = view["free_text"].str.replace("\\n", " ", regex=True).str.slice(0, 140)
view["nhãn đúng"] = view["label_id"].map(LABELS)
view["dự đoán"] = view["pred"].map(LABELS)

missed = view[(view["label_id"] != 0) & (view["pred"] == 0)].sort_values("p_clean", ascending=False).head(4)
false_blur = view[(view["label_id"] == 0) & (view["pred"] != 0)].sort_values("p_clean", ascending=True).head(4)

print("Bỏ sót — độc hại nhưng gán CLEAN:")
display(missed[["câu", "nhãn đúng", "dự đoán", "p_clean"]])
print("Làm mờ nhầm — CLEAN nhưng gán độc hại:")
display(false_blur[["câu", "nhãn đúng", "dự đoán", "p_clean"]])
"""
)

md(
    """
## 8. Lưu mô hình cho giai đoạn extension

File `models/toxic_clf.joblib` gói pipeline và hàm `predict`. Extension **không** nhúng scikit-learn vào Chrome. Giai đoạn sau chạy một API nội bộ, content script gửi đoạn chữ lên, nhận JSON rồi quyết định làm mờ.

Hợp đồng một câu:

- `label`: `CLEAN` / `OFFENSIVE` / `HATE`
- `harmful_score`: `1 - P(CLEAN)`, trong khoảng 0–1
- `should_blur`: đúng khi nhãn khác `CLEAN` và `harmful_score` đạt ngưỡng (mặc định 0.5)
"""
)

code(
    """
import joblib

from src.inference import ToxicTextClassifier

artifact = ToxicTextClassifier(pipeline=best_pipeline, threshold=0.5)
model_path = MODEL_DIR / "toxic_clf.joblib"
joblib.dump(artifact, model_path)
print("Đã lưu", model_path, f"({model_path.stat().st_size / 1_048_576:.1f} MB)")

loaded = joblib.load(model_path)
demo_texts = [
    "Hôm nay trời đẹp, đi học vui quá",
    "Cảm ơn bạn, bài viết này rất hữu ích",
    "Mình không đồng ý với ý kiến trên",
    "Mày nói chuyện ngu quá",
    "Đồ khốn nạn, cút đi cho khuất mắt",
    "dm m nói năng nghe phát ghét",
]
print()
for item in (loaded.predict(text) for text in demo_texts):
    probs = "  ".join(f"{name}={score:.2f}" for name, score in item["probabilities"].items())
    action = "LÀM MỜ" if item["should_blur"] else "giữ nguyên"
    print(f"[{item['label']:9}] {action:10}  score={item['harmful_score']:.2f}  {item['text']}")
    print(f"           {probs}")
"""
)

code(
    """
metrics = {
    "dataset": "UIT-ViHSD",
    "source": "https://huggingface.co/datasets/ura-hcmut/UIT-ViHSD",
    "n_train": int(len(train_df)),
    "n_validation": int(len(val_df)),
    "n_test": int(len(test_df)),
    "best_C": best_C,
    "validation_macro_f1": round(best_val_f1, 4),
    "test_accuracy": round(test_accuracy, 4),
    "test_macro_f1": round(test_macro_f1, 4),
    "test_weighted_f1": round(test_weighted_f1, 4),
    "test_f1_per_class": {name: round(float(report[name]["f1-score"]), 4) for name in names},
    "test_binary_harmful": {
        "precision": round(float(bin_p), 4),
        "recall": round(float(bin_r), 4),
        "f1": round(float(bin_f), 4),
    },
    "train_test_exact_overlap": int(overlap),
    "model_path": "models/toxic_clf.joblib",
}
(REPORT_DIR / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

per_class = ", ".join(f"{name} {report[name]['f1-score']:.3f}" for name in names)
script = "\\n".join(
    [
        "TÓM TẮT ĐỂ BÁO CÁO TIẾN ĐỘ",
        "",
        "Nhóm đã làm xong mô hình nền cho phần nhận diện chữ, chưa làm extension.",
        "",
        "Bài toán: phân loại một đoạn tiếng Việt thành CLEAN (bình thường), OFFENSIVE (thô tục), HATE (thù ghét). Extension sau này làm mờ khi kết quả khác CLEAN.",
        f"Dữ liệu: UIT-ViHSD, train {len(train_df):,} câu, validation {len(val_df):,}, test {len(test_df):,}.",
        f"Mô hình: TF-IDF (word 1-2 gram + char 3-5 gram) và Logistic Regression, class_weight=balanced. C={best_C} chọn theo macro-F1 validation.",
        f"Kết quả trên test (chấm một lần): macro-F1 {test_macro_f1:.3f}, accuracy {test_accuracy:.3f}.",
        f"F1 từng lớp: {per_class}.",
        f"Phát hiện độc hại dạng nhị phân trên test: precision {bin_p:.3f}, recall {bin_r:.3f}, F1 {bin_f:.3f}.",
        "Mô hình lưu tại models/toxic_clf.joblib. Hàm predict trả label, harmful_score và should_blur.",
        "",
        "Việc tiếp theo: fine-tune PhoBERT để vượt baseline này, viết API nội bộ, rồi content script trên trình duyệt mới gọi API để làm mờ.",
        "Ước lượng tiến độ cả đồ án: khoảng 15% (đã chốt bài toán, dữ liệu, baseline và hợp đồng đầu ra). Phần extension và mô hình transformer vẫn chưa làm.",
    ]
)
print(script)
(REPORT_DIR / "tom_tat_tien_do.txt").write_text(script, encoding="utf-8")
"""
)

md(
    """
## 9. Việc còn lại

| Hạng mục | Trạng thái ở mốc này |
| --- | --- |
| Chốt bài toán và nhãn làm mờ | Xong |
| Dữ liệu UIT-ViHSD, tiền xử lý, thống kê | Xong |
| Baseline TF-IDF + Logistic Regression, có macro-F1 trên test | Xong |
| Lưu mô hình và hợp đồng `should_blur` | Xong |
| Fine-tune PhoBERT (hoặc mô hình tiếng Việt tương đương) và so với baseline | Chưa |
| API nội bộ để extension gọi | Chưa |
| Extension: bắt text trên trang, làm mờ, cho người dùng mở lại | Chưa |
| Đánh giá trên trình duyệt / báo cáo cuối | Chưa |

Khi nói chuyện với giảng viên, đưa **macro-F1** trước, rồi mới nói accuracy. Lớp `OFFENSIVE` yếu hơn hai lớp kia vì ít mẫu và dễ lẫn với `HATE`; đó là lý do giai đoạn sau cần mô hình ngữ cảnh, không chỉ đếm từ.

Ước lượng cả đồ án khoảng **15%**. Nếu thầy tính phần extension nặng hơn, nói **khoảng 10–15%** vẫn đúng: mới xong lõi nhận diện chữ mức baseline.
"""
)

nb.cells = cells
path = nbf.writes(nb)
out = __import__("pathlib").Path("buildModel.ipynb")
out.write_text(path, encoding="utf-8")
print(f"wrote {out} with {len(cells)} cells")

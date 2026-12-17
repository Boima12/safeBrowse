## Run the SafeBrowse model APIs

The browser extension does not load the Python models directly. Run each model as a local HTTP API. Start the text and image APIs in separate terminals from the `safe-browse-model` directory.

## Install dependencies

```cmd
myvenv\Scripts\activate
python -m pip install -r requirements.txt
```

PyTorch and torchvision wheels are platform-specific. If installation fails, use the install command recommended by the official PyTorch selector for your OS/Python/CUDA, then install the remaining packages from `requirements.txt`.

## Text model (port 8000)

```cmd
python -m uvicorn src.api_toxicText:app --host 127.0.0.1 --port 8000
```

This loads `models\toxicTextFilter_clf.joblib`. The previous command `python -m uvicorn src.api:app --host 127.0.0.1 --port 8000` remains supported.

## Image model (port 8001)

First prepare the data and run `imageFilterModel.ipynb` from this project directory. Put reviewed images under `data\image_filter\raw\Safe`, `Sensitive`, `Violence`, and `Gore`; complete `data\image_filter\image_manifest.csv` with each image's source and license/terms. The notebook checks the files and labels, trains MobileNetV2, and writes `models\toxicImageFilter.pth` plus metrics and a confusion matrix under `reports\imageFilterModel\`. It can optionally export `models\toxicImageFilter.onnx`.

Once the checkpoint exists, start the image API in another terminal:

```cmd
python -m uvicorn src.api_toxicImage:app --host 127.0.0.1 --port 8001
```

If the checkpoint does not exist or is incompatible, the image API fails at startup with an explicit error. The API accepts multipart image uploads at `POST /predict`, supports JPEG, PNG, WebP, and BMP up to 10 MB, and returns a class, per-class probabilities, and `should_blur`. It listens on loopback only.

## Check the APIs

```cmd
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d "{\"texts\":[\"Hôm nay trời đẹp\",\"nội dung cần kiểm tra\"]}"
curl http://127.0.0.1:8001/health
curl -X POST http://127.0.0.1:8001/predict -F "file=@D:\path\to\sample.jpg"
```

Both APIs bind to `127.0.0.1`; uploaded page text/images stay on the local machine. This change adds the image inference backend only; scanning images in web pages from the extension is a separate integration step.
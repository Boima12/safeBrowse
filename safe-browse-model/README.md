## Connect the Chrome extension to the model

The extension does not load the scikit-learn model directly. Run the model as a local HTTP API, then let the extension service worker send page text to it.

1. Open a terminal in `safe-browse-model` and install the requirements:

   ```cmd
   myvenv\Scripts\activate
   python -m pip install -r requirements.txt
   ```

2. Start the API from the `safe-browse-model` directory:

   ```cmd
   python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
   ```

   The API loads `models\toxic_clf.joblib` at startup and listens only on this computer.

3. Check that the API is ready:

   ```cmd
   curl http://127.0.0.1:8000/health
   ```

   Expected response: `{"status":"ok"}`.

4. In Chrome, open `chrome://extensions`, enable Developer mode, choose **Load unpacked**, and select the `safe-browse-extension` folder. Reload the extension after changing its files.

The content script batches up to 32 page elements per request. The service worker forwards those texts to `POST http://127.0.0.1:8000/predict`; the API returns one prediction per text, including `label`, `harmful_score`, and `should_blur`. The extension blurs only elements where `should_blur` is `true`. If the local API is unavailable or rejects a request, the extension reports the error in the browser console.

To try the API directly:

```cmd
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d "{\"texts\":[\"Hôm nay trời đẹp\",\"nội dung cần kiểm tra\"]}"
```

Page text stays on the local machine; the API is not exposed on the network.
# Тах: сайт (үндсэн хувилбар)

Дэлгэц нь Next.js (`web/`), үнэ тооцох нь Python (`api/server.py` → `src/predict.py`). Загвар, өгөгдөл нь Streamlit хувилбартай нэг.

## Компьютер дээрээ ажиллуулах

Төслийн үндсэн хавтаснаас хоёр терминал дээр:

```bash
pip install -r api/requirements.txt
uvicorn server:app --app-dir api --port 8000
```

```bash
cd web
npm install
npm run dev        # http://localhost:3000
```

API өөр хаягт байвал `API_URL=https://...` гэж build хийхээс өмнө өгнө.

## Тест

```bash
pytest tests/test_api.py
cd web && API_URL=http://127.0.0.1:8100 npm run build && npm test   # Chrome шаардлагатай
```

## Загвар, өгөгдөл шинэчилсний дараа

`python api/export.py` ажиллуулна: машины жагсаалт, хямд зар, хэмжүүрийг `web/data/meta.json` руу гаргана.

## Streamlit хувилбар руу буцах

Streamlit апп `app/` хавтаст байгаа: `streamlit run app/app.py`.
Next.js нэмэгдэхээс өмнөх төлөв `streamlit-v1` нэртэй tag-д хадгалагдсан.

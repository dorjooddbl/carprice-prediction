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

Интернэтэд гаргахдаа build хийхээс өмнө хоёр хувьсагч өгнө:

- `API_URL` — Python API-ийн хаяг
- `SITE_URL` — сайтын өөрийн хаяг (`https://...`). Хуваалцах зураг, `sitemap.xml`-д хэрэгтэй. Vercel дээр автоматаар олдоно.

## Хуудсууд

| Хаяг | Юу |
|---|---|
| `/` | Үнэ мэдэх, харьцуулах, хямд зар, хадгалсан машин (`?tab=compare`, `deals`, `about`, `saved`) |
| `/toyota-prius-41` | Машин бүрийн хуудас: он бүрийн үнэ, бодит зарууд |
| `/cars` | Бүх машины жагсаалт |
| `/og` | Facebook, Messenger-т харагдах зураг |

Хадгалсан машинууд зөвхөн тухайн хөтчид (`localStorage`) үлдэнэ.

## Тест

```bash
pytest tests/test_api.py
cd web && API_URL=http://127.0.0.1:8100 npm run build && npm test   # Chrome шаардлагатай
```

## Загвар, өгөгдөл шинэчилсний дараа

`python api/export.py` ажиллуулна: машины жагсаалт, хямд зар, хэмжүүрийг `web/data/meta.json`, машин бүрийн хуудасны үнийг `web/data/pages.json` руу гаргана.

## Streamlit хувилбар руу буцах

Streamlit апп `app/` хавтаст байгаа: `streamlit run app/app.py`.
Next.js нэмэгдэхээс өмнөх төлөв `streamlit-v1` нэртэй tag-д хадгалагдсан.

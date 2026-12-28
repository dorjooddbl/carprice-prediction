# Авто машины үнэ таамаглах систем

«Өгөгдлийн ухааны төсөл» хичээлийн бие даалтын ажил. unegui.mn сайтаас цуглуулсан
1,484 автомашины зарын өгөгдөл дээр машины үнийг таамаглах загвар бүтээж, вэб апп болгосон.

## Төслийн бүтэц

```
car_price_project/
├── data/unegui_cars.xlsx              # Цуглуулсан түүхий өгөгдөл
├── notebooks/
│   ├── car_price_prediction.ipynb     # Бүрэн шинжилгээ (EDA → загвар → үнэлгээ), үр дүнтэйгээ
│   └── build_notebook.py              # Notebook-ийг үүсгэх скрипт
├── src/
│   ├── preprocess.py                  # Цэвэрлэгээ, шинж чанар үүсгэх, preprocessing pipeline
│   ├── modeling.py                    # Monotonic загварууд, repeated CV, conformal интервал, SHAP
│   ├── predict.py                     # Таамаглах, интервал, SHAP тайлбар, ижил төстэй зар
│   ├── ad_parser.py                   # unegui.mn зарын холбоос / текстээс мэдээлэл задлах
│   └── train.py                       # Эцсийн загварыг notebook-гүйгээр дахин сургах
├── tests/                             # pytest тестүүд (цэвэрлэгээ, monotonic, SHAP, зар задлах)
├── models/
│   ├── car_price_model.joblib         # Сургасан эцсийн загвар
│   └── metrics.json                   # Бүх үнэлгээний үр дүн
├── app/
│   ├── app.py                         # Streamlit вэб апп (4 таб)
│   ├── ui.py                          # Харагдах байдал: CSS, хөдөлгөөн, зураг, графикийн загвар
│   └── static/                        # Golos Text фонт (OFL лиценз)
├── launch/                            # launchpad.mn-д гаргах текст, лого, дэлгэцийн зураг
├── .streamlit/config.toml             # Аппын өнгө, загвар
├── reports/
│   ├── figures/                       # Бүх график
│   ├── make_report.py                 # Тайлан (.docx) үүсгэх скрипт
│   ├── report_figures.py              # Тайлангийн нэмэлт шинжилгээ, графикууд
│   ├── export_pdf.py                  # Тайланг PDF болгох, агуулгын хуудас бөглөх (macOS)
│   ├── Тайлан_Машины_үнэ_таамаглал.docx
│   └── Тайлан_Машины_үнэ_таамаглал.pdf
├── requirements.txt                   # Апп-д (хувилбар тогтоосон, Streamlit Cloud ашиглана)
├── requirements-dev.txt               # Notebook, тайлан, тест
└── packages.txt                       # Streamlit Cloud-д LightGBM-д хэрэгтэй libgomp1
```

## Суулгах, ажиллуулах

Python 3.12 шаардлагатай. Сангуудын хувилбар `requirements.txt`-д яг тогтоогдсон, учир нь хадгалсан
загвар (`.joblib`) өөр хувилбар дээр ачаалагдахгүй байж болно.

```bash
pip install -r requirements.txt        # зөвхөн апп
pip install -r requirements-dev.txt    # notebook, тайлан, тест
```

Эцсийн загварыг notebook-гүйгээр, тааруулсан параметрээр (`models/metrics.json`) хурдан дахин сургах (≈1 мин):

```bash
python src/train.py                    # models/car_price_model.joblib-г шинэчилнэ
python src/train.py --out other.joblib # өөр газар хадгалах
```

Тест ажиллуулах:

```bash
pytest -q
```

Гиперпараметрийн хайлт, EDA, график бүгдийг дахин гаргахын тулд notebook-ийг ажиллуулна (≈10–15 мин):

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/car_price_prediction.ipynb --ExecutePreprocessor.timeout=3600
```

Вэб апп ажиллуулах:

```bash
streamlit run app/app.py
```

Python кодоос шууд таамаглах:

```python
import sys; sys.path.insert(0, "src")
from predict import predict_price
predict_price({"brand": "Toyota", "model": "Prius 41", "year": 2014,
               "import_year": 2020, "mileage": 150000})
```

## Арга зүй

1. **Цэвэрлэгээ** — марк тодорхойгүй зар хасах, гүйлтийн алдаатай утгууд (>1 сая км, мянгаар бичсэн) засах, цахилгаан машины моторыг 0 болгох, хоосон ангиллыг «Тодорхойгүй» болгох.
2. **Шинж чанар** — нас, Монголд байгаа жил, log(гүйлт), Марк+Загвар (Target Encoding / CatBoost-д шууд), бусад ангиллууд (One-Hot).
3. **Зорилтот хувьсагч** — log(үнэ) (үнийн тархалт хүчтэй хазайлттай).
4. **Repeated 5×3 K-Fold** — 7 алгоритмыг 15 удаагийн үнэлгээний дундаж ± хазайлтаар харьцуулсан.
5. **Monotonic хязгаарлалт** — нас, гүйлт өсөхөд үнэ заавал буурна (хязгаарлалтгүй XGBoost тест машинуудын ~1/3-д энэ дүрмийг зөрчиж байсан).
6. **Ансамбль** — RandomizedSearchCV-ээр тааруулсан XGBoost + LightGBM + CatBoost-ийн дундаж.
7. **Conformal prediction** — үнийн сегмент бүрт тохирсон 80%-ийн хамралттай интервал.
8. **SHAP** — таамаглал бүрийг шинж чанарын хувь нэмэрт задална (апп дээр «Энэ үнэ яаж гарсан бэ?» хэсэг).

## Аппын боломжууд

- **Зар оруулах** — unegui.mn зарын холбоосыг буулгахад марк, загвар, он автоматаар бөглөгдөнө
  (зар өгөгдөлд байгаа бол бүх талбар). Зарын текстийг хуулж буулгавал гүйлт, мотор, үнэ зэргийг ч уншина.
  Сайт автомат хүсэлтийг хаадаг тул хуудсыг татахгүй.
- **Монгол, англи хэл; өдөр, шөнийн горим** — баруун дээд товчоор солино, холбоост хадгалагдана (`?lang=en&theme=dark`)
- **Үнэ мэдэх** — гурван алхам: машинаа сонгох → он, гүйлт → үнэ. Зарын үнэ оруулбал «хямд / зах зээлийн үнэд / үнэтэй»
  гэж дүгнэж, замын зураг дээр машины байрлалаар харуулна. Үнэ яаж гарсан (SHAP), төстэй зарууд, найдвартай байдал
- **Харьцуулах** — хоёр машины үнийн зөрүүг шинж чанар бүрд задална
- **Хямд зар** — тооцсон үнээсээ доогуур зарууд, төсөв ба маркаар шүүнэ
- **Тухай** — нарийвчлал, хязгаарлалт, мэргэжлийн хэмжүүрүүд

Нарийвчилсан үр дүнг `reports/` доторх тайлан болон notebook-оос харна уу.

## Интернэтэд байршуулах (Streamlit Community Cloud, үнэгүй)

1. Өөрчлөлтүүдийг GitHub руу push хийнэ.
2. <https://share.streamlit.io> → GitHub-аар нэвтэрнэ → **Create app**.
3. Repository: энэ repo, Branch: `main`, Main file path: `app/app.py`.
4. **Advanced settings** → Python version: **3.12**.
5. **Deploy** — `requirements.txt`, `packages.txt`, `.streamlit/config.toml`-г автоматаар уншина.
   Гарсан `*.streamlit.app` холбоосыг тайландаа оруулж болно.

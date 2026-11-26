# Авто машины үнэ таамаглах систем

«Өгөгдлийн ухааны төсөл» хичээлийн бие даалтын ажил. unegui.mn сайтаас цуглуулсан
1,323 автомашины зарын өгөгдөл дээр машины үнийг таамаглах загвар бүтээж, вэб апп болгосон.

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
│   └── predict.py                     # Таамаглах, интервал, SHAP тайлбар, ижил төстэй зар
├── models/
│   ├── car_price_model.joblib         # Сургасан эцсийн загвар
│   └── metrics.json                   # Бүх үнэлгээний үр дүн
├── app/app.py                         # Streamlit вэб апп
├── .streamlit/config.toml             # Аппын өнгө, загвар
├── reports/
│   ├── figures/                       # Бүх график
│   ├── make_report.py                 # Тайлан үүсгэх скрипт
│   └── Тайлан_Машины_үнэ_таамаглал.docx
└── requirements.txt
```

## Суулгах, ажиллуулах

```bash
pip install -r requirements.txt
```

Notebook-ийг дахин ажиллуулж загварыг сургах (≈10–15 мин):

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
8. **SHAP** — таамаглал бүрийг шинж чанарын хувь нэмэрт задална (апп дээр waterfall график).

## Аппын боломжууд

- Үнийн таамаглал + 80% интервал, ховор загварт анхааруулга
- **Зарын үнэ шалгах** — «хямд / зах зээлийн үнэд / үнэтэй» дүгнэлт
- **«Үнэ хэрхэн бүрдэв?»** — SHAP waterfall
- Гүйлт ба оноос хамаарах үнийн муруй
- Ижил төстэй зарууд (unegui.mn холбоостой), зар бүрийн үнэлгээ
- Өгөгдөл судлах, зах зээлээс хамгийн хямд зарууд

Нарийвчилсан үр дүнг `reports/` доторх тайлан болон notebook-оос харна уу.

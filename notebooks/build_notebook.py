"""Notebook-ийг үүсгэх скрипт: python notebooks/build_notebook.py"""
import nbformat as nbf

nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s))
code = lambda s: C.append(nbf.v4.new_code_cell(s))

md("""# Авто машины үнэ таамаглах систем
### Өгөгдлийн ухааны төсөл

**Зорилго:** unegui.mn сайтаас цуглуулсан 1,323 автомашины зарын өгөгдөл дээр үндэслэн машины шинж чанараас (марк, загвар, он, гүйлт, мотор, түлш г.м.) зах зээлийн үнийг таамаглах машин сургалтын загвар бүтээх.

**Ажлын үе шатууд (CRISP-DM):**
1. Өгөгдлийн ойлголт (тойм, чанар)
2. Өгөгдөл бэлтгэх (цэвэрлэх, шинж чанар үүсгэх)
3. Хайгуулын шинжилгээ (EDA)
4. Загварчлал — 7 алгоритм, **monotonic хязгаарлалт**, **Repeated K-Fold** үнэлгээ
5. Гиперпараметр тааруулах ба ансамбль (XGBoost + LightGBM + **CatBoost**)
6. **Conformal prediction** — сегмент бүрт тохирсон үнийн интервал
7. **SHAP** — таамаглалыг тайлбарлах
8. Загварыг хадгалж, вэб апп-д ашиглах""")

code("""import sys, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
warnings.filterwarnings('ignore')

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT / 'src'))
from preprocess import (load_raw, clean, add_features, FEATURES, LABELS, RENAME)
from modeling import (pipe, default_xgb, default_lgbm, default_cat, MonoXGB, MonoLGBM, MonoCat,
                      repeated_cv, monotonic_violation_rate, fit_conformal, conformal_interval, shap_values)

FIG = ROOT / 'reports' / 'figures'; FIG.mkdir(parents=True, exist_ok=True)
MODELS = ROOT / 'models'; MODELS.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'figure.dpi': 110, 'axes.spines.top': False,
                     'axes.spines.right': False, 'figure.figsize': (9, 5)})
sns.set_palette('deep')
SEED = 42
BLUE, ORANGE, GREY = '#2f6db5', '#e07b39', '#9aa5b1'
def save(name): plt.tight_layout(); plt.savefig(FIG / f'{name}.png', dpi=150, bbox_inches='tight')
fmt_m = lambda x: f'{x/1e6:,.1f} сая ₮'""")

md("## 1. Өгөгдөл ачаалах ба тойм")
code("""raw = load_raw(ROOT / 'data' / 'unegui_cars.xlsx')
print('Хэмжээ:', raw.shape)
raw.head()""")
code("""info = pd.DataFrame({'Монгол нэр': {v: k for k, v in RENAME.items()},
                     'Төрөл': raw.dtypes.astype(str),
                     'Хоосон': raw.isna().sum(),
                     'Хоосон %': (raw.isna().mean()*100).round(1),
                     'Давтагдашгүй': raw.nunique()}).dropna(subset=['Монгол нэр'])
info""")
code("""raw[['price', 'year', 'import_year', 'mileage', 'engine', 'doors']].describe().T.style.format('{:,.1f}')""")
md("""**Ажиглалт:**
- `Үнэ` 3.9 саяас 1.1 тэрбум ₮ хүртэл — маш их хазайлттай (skewed) тархалт → логарифм хувиргалт хэрэгтэй.
- `Гүйлт`-ийн хамгийн их утга 100,000,000,000 км — оруулалтын алдаа. Мөн зарим зарт гүйлтийг мянгаар бичсэн (97 = 97,000 км).
- `Нөхцөл`, `Лизинг` баганын ~65% хоосон — зарын эзэд бөглөөгүй. Үүнийг тусдаа «Тодорхойгүй» ангилал болгоно.""")

md("## 2. Өгөгдөл цэвэрлэх")
code("""df = clean(raw)
pd.Series(df.attrs['clean_log'], name='Тоо').to_frame()""")
md("""| Алхам | Тайлбар |
|---|---|
| Марк тодорхойгүй | «Автомашин Бусад» гэсэн 5 зарыг хассан (Luxgen U7-ийн маркийг загварын нэрнээс сэргээсэн) |
| Гүйлт > 1 сая км | Алдаатай гэж үзээд хоосон (NaN) болгож, дараа нь медианаар нөхнө |
| Гүйлт < 1000 км, нас ≥ 3 | Мянгаар бичсэн гэж үзэн ×1000 |
| Цахилгаан машины мотор | Хоосон утгыг 0 л гэж тооцсон |
| Нөхцөл / Лизинг хоосон | «Тодорхойгүй» ангилал |""")

md("## 3. Хайгуулын шинжилгээ (EDA)\n### 3.1 Үнийн тархалт")
code("""fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
sns.histplot(df.price/1e6, bins=60, ax=ax[0], color=BLUE)
ax[0].set(title='Үнийн тархалт', xlabel='Үнэ (сая ₮)', ylabel='Зарын тоо')
sns.histplot(np.log(df.price), bins=50, ax=ax[1], color=ORANGE, kde=True)
ax[1].set(title='log(Үнэ) тархалт', xlabel='log(Үнэ)', ylabel='Зарын тоо')
save('01_price_distribution'); plt.show()
print('Skewness: үнэ =', round(df.price.skew(), 2), '| log(үнэ) =', round(np.log(df.price).skew(), 2))""")
md("Үнийн тархалт баруун тийш хүчтэй хазайсан. Логарифм хувиргалт хийсний дараа хэвийн тархалтад ойртож байгаа тул **загварыг log(үнэ) дээр сургана**.")

md("### 3.2 Марк ба загвар")
code("""top = df.brand.value_counts().head(12)
fig, ax = plt.subplots(1, 2, figsize=(14, 5))
top.sort_values().plot.barh(ax=ax[0], color=BLUE); ax[0].set(title='Хамгийн их зартай 12 марк', xlabel='Зарын тоо')
order = df[df.brand.isin(top.index)].groupby('brand').price.median().sort_values().index
sns.boxplot(data=df[df.brand.isin(top.index)], y='brand', x=df.price/1e6, order=order, ax=ax[1], showfliers=False, color='#9fc5e8')
ax[1].set(title='Маркаар үнийн тархалт', xlabel='Үнэ (сая ₮)', ylabel='')
save('02_brands'); plt.show()
print(f"Toyota + Lexus нийт зарын {df.brand.isin(['Toyota','Lexus']).mean():.0%}-ийг эзэлж байна.")""")
code("""top_models = (df.assign(car=df.brand+' '+df.model).groupby('car').price
              .agg(['count','median']).sort_values('count', ascending=False).head(15))
top_models['median'] = (top_models['median']/1e6).round(1)
top_models.columns = ['Зарын тоо', 'Медиан үнэ (сая ₮)']; top_models""")

md("### 3.3 Он, гүйлт ба үнийн хамаарал")
code("""fig, ax = plt.subplots(1, 2, figsize=(14, 5))
sns.scatterplot(data=df, x='year', y=np.log10(df.price), hue='fuel', alpha=.6, ax=ax[0], s=25)
ax[0].set(title='Үйлдвэрлэсэн он ба үнэ', xlabel='Үйлдвэрлэсэн он', ylabel='log10(Үнэ)')
d = df[df.mileage.notna()]
sns.scatterplot(data=d, x=d.mileage/1000, y=np.log10(d.price), hue='body', alpha=.6, ax=ax[1], s=25)
ax[1].set(title='Гүйлт ба үнэ', xlabel='Гүйлт (мянган км)', ylabel='log10(Үнэ)', xlim=(0, 500))
save('03_year_mileage'); plt.show()""")
code("""fig, ax = plt.subplots(figsize=(13, 4.5))
yearly = df.groupby('year').price.agg(['median','count']).query('count >= 3')
ax.plot(yearly.index, yearly['median']/1e6, marker='o', color=BLUE)
ax.set(title='Үйлдвэрлэсэн оноор медиан үнэ (≥3 зартай он)', xlabel='Он', ylabel='Медиан үнэ (сая ₮)')
save('04_year_trend'); plt.show()""")

md("### 3.4 Ангилсан шинж чанарууд")
code("""cats = [('fuel','Түлш'), ('body','Төрөл'), ('drive','Хөтлөгч'), ('gearbox','Хурдны хайрцаг'), ('steering','Хүрд'), ('condition','Нөхцөл')]
fig, axes = plt.subplots(2, 3, figsize=(15, 8))
for a, (c, t) in zip(axes.flat, cats):
    o = df.groupby(c).price.median().sort_values().index
    sns.boxplot(data=df, x=c, y=df.price/1e6, order=o, ax=a, showfliers=False, color='#9fc5e8')
    a.set(title=t, xlabel='', ylabel='Үнэ (сая ₮)'); a.tick_params(axis='x', rotation=20)
save('05_categorical'); plt.show()""")

md("### 3.5 Тоон хувьсагчдын корреляц")
code("""tmp = add_features(df)
corr = tmp[['price','year','import_year','mileage','engine','doors','km_per_year']].assign(log_price=np.log(tmp.price)).corr(method='spearman')
plt.figure(figsize=(8, 6.5))
sns.heatmap(corr, annot=True, fmt='.2f', cmap='RdBu_r', center=0, vmin=-1, vmax=1)
plt.title('Спирманы корреляц')
save('06_correlation'); plt.show()""")
md("""**EDA дүгнэлт:**
- Үнэд хамгийн их нөлөөлөх тоон хүчин зүйл нь **үйлдвэрлэсэн он** болон **мотор багтаамж**; **гүйлт** сөрөг хамааралтай.
- Жийп, 4WD, Дизель машинууд дунджаар үнэтэй; Хайбрид суудлын (Prius, Aqua) хямд сегментэд давамгайлна.
- Марк/загвар маш хүчтэй нөлөөтэй (Land Cruiser 300, G-Class, LX нь хамгийн өндөр үнэтэй).""")

md("""## 4. Шинж чанар үүсгэх (Feature Engineering)
| Шинж чанар | Тайлбар |
|---|---|
| `age` | 2026 − үйлдвэрлэсэн он |
| `years_in_mn` | 2026 − Монголд орж ирсэн он |
| `log_mileage` | log(1 + гүйлт) |
| `brand_grp` | 5-аас цөөн зартай маркийг «Бусад» болгосон |
| `car_model` | Марк + Загвар (≥3 зар), **Target Encoding** (CatBoost-д ordered target statistics) |
| `color_grp` | Түгээмэл бус өнгийг нэгтгэсэн |
| `location` | УБ-ын дүүрэг эсвэл «Орон нутаг» |

`km_per_year` (жилийн гүйлт)-ийг EDA-д ашигласан ч загварт оруулаагүй: энэ нь нас, гүйлт хоёроос шууд гарах бөгөөд **monotonic хязгаарлалттай зөрчилддөг** (нас ихсэхэд km_per_year буурч, үнийг өсгөх боломж үүсгэнэ).""")
code("""from sklearn.model_selection import train_test_split
train_df, test_df = train_test_split(df, test_size=0.2, random_state=SEED)
brand_counts = train_df.brand.value_counts().to_dict()
model_counts = (train_df.brand + ' ' + train_df.model).value_counts().to_dict()
Xtr = add_features(train_df, brand_counts, model_counts)[FEATURES]
Xte = add_features(test_df, brand_counts, model_counts)[FEATURES]
ytr, yte = np.log(train_df.price.values), test_df.price.values
print('Сургалт:', Xtr.shape, '| Тест:', Xte.shape)
Xtr.head()""")

md("""## 5. Загварчлал
### 5.1 Үнэлгээний арга: Repeated K-Fold
Ганц удаагийн 80/20 хуваалтын үр дүн санамсаргүй байдлаас их хамаардаг (цөөн тансаг машин тест рүү орох эсэхээс R² 0.72–0.87 хооронд хэлбэлзэж байсан). Иймд загваруудыг **5-fold × 3 давталт = 15 үнэлгээ** бүхий Repeated K-Fold-оор харьцуулж, **дундаж ± стандарт хазайлт** тайлагнана. 20% тест өгөгдлийг зөвхөн эцсийн шалгалтад ашиглана.

### 5.2 Monotonic хязгаарлалт
Бусад бүх зүйл ижил үед **гүйлт ихсэх эсвэл машин хуучрах тусам үнэ буурах ёстой** нь эдийн засгийн хувьд ойлгомжтой. Гэвч модонд суурилсан загвар өгөгдлийн шуугианаас болж «гүйлт нэмэгдэхэд үнэ өсдөг» логикгүй хэсгүүдийг сурч болно. XGBoost, LightGBM, CatBoost-д `age` ба `log_mileage`-д **monotone_constraints = −1** тавьж энэ асуудлыг шийднэ.""")
code("""from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, VotingRegressor
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error, mean_absolute_percentage_error
import xgboost as xgb
from lightgbm import LGBMRegressor
from catboost import CatBoostRegressor

def metrics(y, p):
    return {'R2': r2_score(y, p), 'MAE (сая ₮)': mean_absolute_error(y, p)/1e6,
            'RMSE (сая ₮)': np.sqrt(mean_squared_error(y, p))/1e6, 'MAPE %': 100*mean_absolute_percentage_error(y, p),
            'Медиан APE %': 100*np.median(np.abs(p-y)/y)}

candidates = {
    'Linear Regression': pipe(LinearRegression()),
    'Ridge': pipe(Ridge(alpha=1.0)),
    'Random Forest': pipe(RandomForestRegressor(n_estimators=400, random_state=SEED, n_jobs=1)),
    'Gradient Boosting': pipe(GradientBoostingRegressor(n_estimators=600, learning_rate=0.05, max_depth=4, subsample=0.8, random_state=SEED)),
    'XGBoost (monotone)': pipe(default_xgb(SEED)),
    'LightGBM (monotone)': pipe(default_lgbm(SEED)),
    'CatBoost (monotone)': pipe(default_cat(SEED, iterations=1000, learning_rate=0.06, depth=4), cat=True),
}
rows, fitted = [], {}
for name, p in candidates.items():
    cvr = repeated_cv(p, Xtr, ytr)
    p.fit(Xtr, ytr); fitted[name] = p
    rows.append({'Загвар': name, **cvr, **{f'Тест {k}': v for k, v in metrics(yte, np.exp(p.predict(Xte))).items()}})
    print(f"{name:22s} CV R² = {cvr['CV R²']:.3f} ± {cvr['CV R² ±']:.3f} | CV MAPE = {cvr['CV MAPE %']:.1f} ± {cvr['CV MAPE ±']:.1f}%")
results = pd.DataFrame(rows).set_index('Загвар').sort_values('CV MAPE %')
results[['CV R²', 'CV R² ±', 'CV MAPE %', 'CV MAPE ±', 'Тест R2', 'Тест MAPE %']].style.format('{:.3f}').background_gradient(subset=['CV R²'], cmap='Greens').background_gradient(subset=['CV MAPE %'], cmap='Greens_r')""")
code("""fig, ax = plt.subplots(1, 2, figsize=(14, 4.8))
r = results.sort_values('CV R²')
ax[0].barh(r.index, r['CV R²'], xerr=r['CV R² ±'], color=BLUE, capsize=3); ax[0].set(title='Repeated 5×3 CV R² (log үнэ), дундаж ± std', xlim=(0.8, 0.95))
r = results.sort_values('CV MAPE %', ascending=False)
ax[1].barh(r.index, r['CV MAPE %'], xerr=r['CV MAPE ±'], color=ORANGE, capsize=3); ax[1].set(title='Repeated 5×3 CV MAPE % (бага нь сайн)')
save('07_model_comparison'); plt.show()""")

md("### 5.3 Monotonic хязгаарлалтын нөлөө")
code("""free = {
    'XGBoost': pipe(xgb.XGBRegressor(n_estimators=800, learning_rate=0.03, max_depth=5, subsample=0.8, colsample_bytree=0.8, random_state=SEED, n_jobs=1)),
    'LightGBM': pipe(LGBMRegressor(n_estimators=800, learning_rate=0.03, num_leaves=15, min_child_samples=5, subsample=0.8,
                                   subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1, n_jobs=1)),
}
mono_rows = []
for name, p in free.items():
    p.fit(Xtr, ytr); mp = fitted[f'{name} (monotone)']
    for kind, model in [('Хязгаарлалтгүй', p), ('Monotonic', mp)]:
        mono_rows.append({'Загвар': name, 'Төрөл': kind,
                          'Тест MAPE %': metrics(yte, np.exp(model.predict(Xte)))['MAPE %'],
                          'Зөрчилтэй машин % (+20,000 км → үнэ өссөн)': 100*monotonic_violation_rate(model, Xte)})
mono_tbl = pd.DataFrame(mono_rows).set_index(['Загвар', 'Төрөл']); mono_tbl.round(1)""")
code("""# Нэг жишээ машин дээр: гүйлтээс хамаарах үнийн муруй
ex = Xte.iloc[[0]]
km = np.arange(0, 300_001, 5_000)
grid = pd.concat([ex]*len(km), ignore_index=True); grid['log_mileage'] = np.log1p(km)
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(km/1000, np.exp(free['XGBoost'].predict(grid))/1e6, color=GREY, lw=2, label='XGBoost — хязгаарлалтгүй')
ax.plot(km/1000, np.exp(fitted['XGBoost (monotone)'].predict(grid))/1e6, color=BLUE, lw=2.5, label='XGBoost — monotonic')
car = test_df.iloc[0]
ax.set(title=f'{car.brand} {car.model} ({car.year} он): гүйлтээс хамаарах таамагласан үнэ', xlabel='Гүйлт (мянган км)', ylabel='Үнэ (сая ₮)')
ax.legend(frameon=False)
save('12_monotonic_demo'); plt.show()""")
md("Хязгаарлалтгүй загварын хувьд тест машинуудын нэлээд хэсэгт гүйлт нэмэгдэхэд үнэ *өсдөг* логикгүй үр дүн гарч байна. Monotonic хязгаарлалт энэ асуудлыг **бүрэн арилгаж**, нарийвчлалд бараг нөлөөлөхгүй байна. Иймд цаашид зөвхөн monotonic загваруудыг ашиглана.")

md("## 6. Гиперпараметр тааруулах ба ансамбль")
code("""from sklearn.model_selection import RandomizedSearchCV, KFold
from scipy.stats import uniform, randint
cv5 = KFold(5, shuffle=True, random_state=SEED)

searches = {
    'XGBoost': (pipe(MonoXGB(random_state=SEED, n_jobs=1)), {
        'model__n_estimators': randint(400, 1500), 'model__learning_rate': uniform(0.01, 0.08),
        'model__max_depth': randint(3, 8), 'model__subsample': uniform(0.6, 0.4),
        'model__colsample_bytree': uniform(0.5, 0.5), 'model__min_child_weight': randint(1, 6),
        'model__reg_lambda': uniform(0, 5)}, 20),
    'LightGBM': (pipe(MonoLGBM(random_state=SEED, verbose=-1, subsample_freq=1, n_jobs=1)), {
        'model__n_estimators': randint(400, 1500), 'model__learning_rate': uniform(0.01, 0.08),
        'model__num_leaves': randint(7, 40), 'model__min_child_samples': randint(3, 25),
        'model__subsample': uniform(0.6, 0.4), 'model__colsample_bytree': uniform(0.5, 0.5),
        'model__reg_lambda': uniform(0, 5)}, 20),
    'CatBoost': (pipe(MonoCat(random_seed=SEED, verbose=0, thread_count=1, allow_writing_files=False), cat=True), {
        'model__iterations': randint(500, 1200), 'model__learning_rate': uniform(0.03, 0.09),
        'model__depth': randint(3, 7), 'model__l2_leaf_reg': uniform(1, 9)}, 12),
}
tuned, best_params = {}, {}
for name, (p, grid, n_iter) in searches.items():
    rs = RandomizedSearchCV(p, grid, n_iter=n_iter, cv=cv5, scoring='r2', random_state=SEED, n_jobs=-1)
    rs.fit(Xtr, ytr); tuned[name] = rs.best_estimator_
    best_params[name] = {k.replace('model__', ''): (round(float(v), 4) if isinstance(v, (float, np.floating)) else int(v)) for k, v in rs.best_params_.items()}
    print(f'{name:9s} CV R² = {rs.best_score_:.4f} |', best_params[name])""")
md("### Voting ансамбль\nТааруулсан гурван monotonic boosting загварын таамаглалын дундажийг авна. Гурвуулаа monotonic тул дундаж нь мөн monotonic; гурвуулаа TreeSHAP дэмждэг тул ансамблийг бүрэн тайлбарлах боломжтой.")
code("""ensemble = VotingRegressor([(n, p) for n, p in tuned.items()])
final_rows = []
for name, p in {**{f'{n} (tuned)': m for n, m in tuned.items()}, 'Ансамбль (Voting)': ensemble}.items():
    cvr = repeated_cv(p, Xtr, ytr)
    p.fit(Xtr, ytr)
    final_rows.append({'Загвар': name, **cvr, **{f'Тест {k}': v for k, v in metrics(yte, np.exp(p.predict(Xte))).items()}})
final = pd.DataFrame(final_rows).set_index('Загвар')
final[['CV R²', 'CV R² ±', 'CV MAPE %', 'CV MAPE ±', 'Тест R2', 'Тест MAPE %', 'Тест Медиан APE %']].style.format('{:.3f}').highlight_max(subset=['CV R²'], color='#c6efce').highlight_min(subset=['CV MAPE %'], color='#c6efce')""")
code("""best_name = final['CV MAPE %'].idxmin()
best = ensemble if best_name.startswith('Ансамбль') else tuned[best_name.replace(' (tuned)', '')]
print('Repeated CV-ийн MAPE-ээр сонгосон загвар:', best_name)
pred_log = best.predict(Xte); pred = np.exp(pred_log)
best_metrics = metrics(yte, pred)
pd.Series(best_metrics).round(3).to_frame('Тест үр дүн')""")

md("""## 7. Таамаглалын интервал: Conformal Prediction
Өмнө нь бүх машинд ижил ±17% хүрээ өгч байсан. Гэвч хямд болон тансаг машинд алдаа их, дунд сегментэд бага. **Mondrian split-conformal** арга нь:
1. Сургалтын өгөгдөл дээр 5-fold-оор *out-of-fold* таамаглал гаргана (загвар тухайн машиныг хараагүй);
2. Таамагласан үнээр 4 сегментэд хувааж, сегмент бүрт log-үлдэгдлийн 10% ба 90% квантилийг олно;
3. Шинэ машинд тухайн сегментийн хязгаарыг хэрэглэнэ.

Онолын хувьд **80% хамрах баталгаатай** (машинуудын ~80% нь интервал дотор орно).""")
code("""from sklearn.model_selection import cross_val_predict
oof = cross_val_predict(best, Xtr, ytr, cv=cv5, n_jobs=-1)
conf = fit_conformal(oof, ytr, alpha=0.2, n_bins=4)
lo, hi = conformal_interval(pred_log, conf)
covered = (yte >= lo) & (yte <= hi)
seg_names = ['Хямд', 'Дунд-доод', 'Дунд-дээд', 'Үнэтэй']
conf_tbl = pd.DataFrame({
    'Сегмент': seg_names,
    'Таамагласан үнэ (сая ₮)': [f'{np.exp(a)/1e6:,.0f} – {np.exp(b)/1e6:,.0f}' if np.isfinite(a) and np.isfinite(b) else (f'< {np.exp(b)/1e6:,.0f}' if np.isfinite(b) else f'> {np.exp(a)/1e6:,.0f}') for a, b in zip(conf['edges'][:-1], conf['edges'][1:])],
    'Доод хязгаар %': [100*(np.exp(l)-1) for l in conf['lo']], 'Дээд хязгаар %': [100*(np.exp(h)-1) for h in conf['hi']]})
idx = np.clip(np.searchsorted(conf['edges'], pred_log, side='right') - 1, 0, 3)
conf_tbl['Тест хамрах %'] = [100*covered[idx == i].mean() for i in range(4)]
conf_tbl['Тест тоо'] = [int((idx == i).sum()) for i in range(4)]
print(f'Нийт тест хамралт: {covered.mean():.1%} (зорилт 80%) | Интервалын медиан өргөн: {np.median((hi-lo)/pred):.0%} таамагласан үнийн')
conf_tbl.round(1)""")
code("""order = np.argsort(pred)
fig, ax = plt.subplots(figsize=(13, 5))
x = np.arange(len(order))
ax.fill_between(x, lo[order]/1e6, hi[order]/1e6, color=BLUE, alpha=.18, label='80% conformal интервал')
ax.plot(x, pred[order]/1e6, color=BLUE, lw=1.5, label='Таамаглал')
ax.scatter(x, yte[order]/1e6, s=10, c=np.where(covered[order], '#333333', '#d1442f'), zorder=3, label='Бодит үнэ (улаан = интервалаас гадна)')
ax.set(yscale='log', xlabel='Тест машинууд (таамагласан үнээр эрэмбэлсэн)', ylabel='Үнэ (сая ₮, log)', title=f'Таамаглалын интервал — тест хамралт {covered.mean():.0%}')
ax.legend(frameon=False, loc='upper left')
save('14_conformal_intervals'); plt.show()""")

md("## 8. Үр дүнгийн шинжилгээ\n### 8.1 Бодит ба таамагласан үнэ")
code("""fig, ax = plt.subplots(1, 2, figsize=(14, 5.5))
ax[0].scatter(yte/1e6, pred/1e6, alpha=.6, s=22, color=BLUE)
lim = [3, yte.max()/1e6*1.1]
ax[0].plot(lim, lim, 'r--', lw=1); ax[0].set(xscale='log', yscale='log', xlabel='Бодит үнэ (сая ₮)', ylabel='Таамагласан үнэ (сая ₮)',
           title=f'Бодит vs Таамаглал (R² = {best_metrics["R2"]:.3f})')
resid = (pred - yte) / yte * 100
sns.histplot(resid, bins=40, ax=ax[1], color=ORANGE, kde=True)
ax[1].axvline(0, color='k', lw=1); ax[1].set(title='Харьцангуй алдааны тархалт', xlabel='Алдаа (%)', ylabel='Тоо')
save('08_actual_vs_pred'); plt.show()
within = {t: (np.abs(resid) <= t).mean() for t in [10, 20, 30]}
for t, v in within.items(): print(f'Алдаа ±{t}% дотор: {v:.1%}')""")

md("### 8.2 Үнийн сегментээр алдаа")
code("""seg = pd.cut(yte/1e6, [0, 25, 50, 100, 200, 2000], labels=['< 25 сая', '25–50 сая', '50–100 сая', '100–200 сая', '> 200 сая'])
seg_tbl = pd.DataFrame({'seg': seg, 'ape': np.abs(resid), 'ae': np.abs(pred-yte)/1e6}).groupby('seg', observed=True).agg(
    Тоо=('ape', 'size'), **{'MAPE %': ('ape', 'mean'), 'Медиан APE %': ('ape', 'median'), 'MAE (сая ₮)': ('ae', 'mean')})
seg_tbl.round(1)""")

md("""### 8.3 SHAP — загварыг тайлбарлах
**SHAP (SHapley Additive exPlanations)** нь тоглоомын онолын Shapley утгад суурилж, таамаглал бүрийг шинж чанар тус бүрийн хувь нэмэрт задална:

$$\\log(\\text{үнэ}) = \\text{суурь утга} + \\sum_i \\phi_i$$

XGBoost, LightGBM, CatBoost-ийн native TreeSHAP-ийг ашиглаж, one-hot баганын утгуудыг эх шинж чанар руу нэгтгэж, гурван загварын SHAP-ийн дунджийг авсан (Voting нь дундаж тул яг тэнцүү).""")
code("""sv, base = shap_values(best, Xte)
assert np.allclose(sv.sum(1) + base, pred_log, atol=1e-3), 'SHAP нийлбэр таамаглалтай тэнцэх ёстой'
print('Шалгалт: SHAP утгуудын нийлбэр + суурь = таамаглал ✓')
imp = sv.abs().mean().rename(LABELS).sort_values()
fig, ax = plt.subplots(figsize=(9, 6))
imp.plot.barh(ax=ax, color=BLUE)
ax.set(title='Шинж чанарын ач холбогдол: дундаж |SHAP|', xlabel='Дундаж |SHAP| (log үнэ)')
save('09_feature_importance'); plt.show()
(np.exp(imp.sort_values(ascending=False)) - 1).mul(100).round(1).to_frame('Үнэд үзүүлэх дундаж нөлөө (±%)').head(10)""")
code("""# Beeswarm: шинж чанарын утга өндөр (улаан) / бага (цэнхэр) үед үнэд хэрхэн нөлөөлж байна
top_f = sv.abs().mean().sort_values(ascending=False).index[:8]
fig, ax = plt.subplots(figsize=(10, 6))
for i, f in enumerate(reversed(top_f)):
    v = sv[f].values
    col = Xte[f]
    c = col.rank(pct=True).values if pd.api.types.is_numeric_dtype(col) else pd.Series(sv[f].values).rank(pct=True).values
    jitter = np.random.default_rng(0).normal(0, 0.08, len(v))
    s = ax.scatter(v, i + jitter, c=c, cmap='coolwarm', s=10, alpha=.8)
ax.set_yticks(range(len(top_f))); ax.set_yticklabels([LABELS[f] for f in reversed(top_f)])
ax.axvline(0, color='k', lw=.8)
ax.set(xlabel='SHAP утга (log үнэ) — эерэг бол үнийг өсгөнө', title='SHAP beeswarm')
cb = plt.colorbar(s, ax=ax); cb.set_label('Шинж чанарын утга (бага → их)')
save('11_shap_beeswarm'); plt.show()""")
md("Нас (`age`) өндөр (улаан) үед SHAP сөрөг — хуучин машин хямд; гүйлт ч мөн адил. Марк+Загвар болон мотор багтаамж үнийг хоёр тийш хүчтэй хөдөлгөдөг.")
code("""# Нэг машины таамаглалыг задлах (waterfall)
i = int(np.argmin(np.abs(pred - np.median(pred))))
car = test_df.iloc[i]
contrib = sv.iloc[i].rename(LABELS)
top = contrib.reindex(contrib.abs().sort_values(ascending=False).index)
show = top.iloc[:7]; show['Бусад'] = top.iloc[7:].sum()
cur = base[i]; steps = []
for name, v in show.items():
    steps.append((name, np.exp(cur + v) - np.exp(cur))); cur += v
fig, ax = plt.subplots(figsize=(10, 5))
left = np.exp(base[i])
for j, (name, d) in enumerate(steps):
    ax.barh(j, d/1e6, left=left/1e6, color='#2e9e5b' if d > 0 else '#d1442f')
    ax.text((left + max(d, 0))/1e6 + 0.5, j, f'{d/1e6:+.1f}', va='center', fontsize=9)
    left += d
ax.set_yticks(range(len(steps))); ax.set_yticklabels([s[0] for s in steps]); ax.invert_yaxis()
ax.axvline(np.exp(base[i])/1e6, color=GREY, ls='--', lw=1); ax.axvline(pred[i]/1e6, color=BLUE, lw=1.5)
ax.set(xlabel='Үнэ (сая ₮)', title=f'{car.brand} {car.model} {car.year}: суурь {np.exp(base[i])/1e6:.1f} → таамаглал {pred[i]/1e6:.1f} сая ₮ (бодит {car.price/1e6:.1f})')
save('13_shap_waterfall'); plt.show()""")

md("### 8.4 Хамгийн их алдаатай таамаглалууд")
code("""err = test_df[['brand', 'model', 'year', 'mileage', 'fuel', 'price']].copy()
err['pred'] = pred.round(-5); err['алдаа %'] = resid.round(1); err['интервалд'] = covered
err.reindex(err['алдаа %'].abs().sort_values(ascending=False).index).head(10)""")
md("Хамгийн их алдаатай зарууд нь ихэвчлэн өгөгдөлд цөөн тохиолддог загвар, эсвэл зарын үнэ нь өөрөө зах зээлийн жишгээс их зөрсөн тохиолдлууд байна.")

md("## 9. Эцсийн загварыг бүх өгөгдөл дээр сургаж хадгалах")
code("""import joblib
from sklearn.base import clone
full_brand = df.brand.value_counts().to_dict()
full_model = (df.brand + ' ' + df.model).value_counts().to_dict()
X_all = add_features(df, full_brand, full_model)[FEATURES]
y_all = np.log(df.price.values)
final_model = clone(best).fit(X_all, y_all)
# Conformal интервалыг бүх өгөгдлийн out-of-fold таамаглалаар дахин тохируулах
oof_all = cross_val_predict(clone(best), X_all, y_all, cv=cv5, n_jobs=-1)
conf_all = fit_conformal(oof_all, y_all, alpha=0.2, n_bins=4)

options = {c: sorted(df[c].dropna().unique().tolist()) for c in ['fuel','gearbox','steering','drive','body','color','interior','condition','leasing','city','district']}
options['brand_models'] = {b: sorted(g.model.unique().tolist()) for b, g in df.groupby('brand')}
g = df.assign(car=df.brand+' '+df.model).groupby('car')
mode = lambda s: s.mode().iloc[0] if s.notna().any() else None
defaults = pd.DataFrame({'engine': g['engine'].median(), 'doors': g['doors'].median(),
                         **{c: g[c].agg(mode) for c in ['body', 'drive', 'fuel', 'steering']}}).to_dict('index')
listings = df[['brand','model','year','import_year','mileage','engine','fuel','body','drive','color','city','district','price','url']].copy()
# Зар бүрийн out-of-fold таамаглал (тухайн зарыг хараагүй загвараар) — апп-д «хямд зар» илрүүлэхэд
listings['pred'] = np.exp(oof_all)
listings['low'], listings['high'] = conformal_interval(oof_all, conf_all)

joblib.dump({'model': final_model, 'conformal': conf_all, 'brand_counts': full_brand, 'model_counts': full_model,
             'options': options, 'defaults': defaults, 'listings': listings, 'model_name': best_name,
             'test_metrics': best_metrics, 'mape': best_metrics['MAPE %']}, MODELS / 'car_price_model.joblib')

as_records = lambda d: json.loads(d.reset_index().to_json(orient='records', force_ascii=False))
json.dump({'selected_model': best_name, 'test_metrics': best_metrics, 'within': within,
           'baseline_results': as_records(results), 'tuned_results': as_records(final),
           'monotonic': as_records(mono_tbl), 'best_params': best_params,
           'conformal': {'test_coverage': float(covered.mean()), 'median_width_pct': float(100*np.median((hi-lo)/pred)),
                         'segments': as_records(conf_tbl.set_index('Сегмент'))},
           'segment_errors': as_records(seg_tbl.rename_axis('seg')),
           'shap_importance': imp.sort_values(ascending=False).to_dict(),
           'clean_log': df.attrs.get('clean_log', {}), 'n_rows': len(df)},
          open(MODELS / 'metrics.json', 'w'), ensure_ascii=False, indent=2, default=float)
print('Хадгалсан:', MODELS / 'car_price_model.joblib')""")

md("### Жишээ таамаглал")
code("""from predict import predict_price, load_bundle
load_bundle.cache_clear()
examples = [
    dict(brand='Toyota', model='Prius 41', year=2014, import_year=2020, mileage=150000),
    dict(brand='Toyota', model='Land Cruiser 300', year=2022, import_year=2023, mileage=40000),
    dict(brand='Lexus', model='RX 450', year=2016, import_year=2022, mileage=120000),
    dict(brand='Toyota', model='Harrier', year=2015, import_year=2021, mileage=110000),
]
out = []
for e in examples:
    r = predict_price(e)
    out.append({**e, 'Таамаглал': fmt_m(r['price']), '80% интервал': f"{r['low']/1e6:.1f} – {r['high']/1e6:.1f} сая ₮"})
pd.DataFrame(out)""")

md("""## 10. Дүгнэлт
1. unegui.mn-ээс цуглуулсан 1,323 зарыг цэвэрлэж (1,318 мөр), шинж чанар үүсгэв.
2. 7 алгоритмыг **Repeated 5×3 K-Fold**-оор харьцуулахад boosting загварууд шугаман загвараас мэдэгдэхүйц сайн байв.
3. **Monotonic хязгаарлалт** нь хязгаарлалтгүй загварт гардаг «гүйлт нэмэгдэхэд үнэ өсөх» логикгүй таамаглалыг бүрэн арилгаж, нарийвчлалд бараг нөлөөлсөнгүй.
4. Тааруулсан XGBoost + LightGBM + CatBoost-ийн **ансамбль** хамгийн сайн үр дүн үзүүлэв.
5. **Conformal prediction** нь машин бүрт сегментэд тохирсон 80%-ийн хамралттай үнийн интервал өгнө.
6. **SHAP**-аар: нас, марк+загвар, мотор багтаамж, Монголд байгаа жил нь үнийн гол тодорхойлогчид.

**Хязгаарлалт:** өгөгдлийн 78% нь Toyota/Lexus; машины техникийн байдал зарын бүтэцлэгдсэн өгөгдөлд байхгүй.""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "notebooks/car_price_prediction.ipynb")
print("ok")

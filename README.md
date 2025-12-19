# Risk Model Project

Проект для предсказания рисков на мультимодальных маршрутах (авто, ж/д, авиа, морской транспорт) с использованием данных MET.NO и модели множественной регрессии.

---

## Структура проекта

### 1. `data_fetching_and_risk_mapping.py`

* Получение погодных данных с MET.NO по координатам.
* Преобразование данных в расширенные показатели риска (0–10) для различных погодных условий.
* Основная функция: `get_point_risk(lat, lon)` — возвращает риск для конкретной точки.

### 2. `route_module.py`

* Построение мультимодального маршрута из начальной и конечной точек.
* Разделение маршрута на сегменты и расчёт модульного риска для каждого сегмента.
* Вспомогательные функции:

  * `haversine` — расстояние между точками,
  * `compute_module_risk` — расчёт риска модуля,
  * `build_multimodal_route` — построение маршрута.
* Экспорт маршрута: `save_route_json`, `save_route_csv`.
* Демонстрация использования: функция `demo()`.

### 3. `ml_model.py`

* Ядро модели множественной регрессии (`RiskMultiRegressor`).
* Поддержка обучения (`fit`), сохранения (`save`) и загрузки модели (`load`).
* Утилиты:

  * `aggregate_route_features` — сбор признаков маршрута,
  * `route_from_addresses` — построение маршрута по адресам и сбор признаков.

### 4. `train_risk_model_large.py`

* Генерация большого набора обучающих маршрутов.
* Вычисление признаков маршрутов и целевых значений — средних рисков по модулю.
* Обучение модели `RiskMultiRegressor` и сохранение её в файл `risk_model_trained_large.pkl`.
* Вывод информации по геоданным маршрутов.

### 5. `test_model.ipynb` (пример)

* Загрузка обученной модели.
* Тестирование модели на конкретном маршруте.
* Просмотр признаков маршрута и предсказанных рисков.
* Подробная информация по сегментам маршрута для наглядности.

---

## Рекомендованная последовательность использования

1. **Сбор данных и проверка функций риска по точкам**

```python
from data_fetching_and_risk_mapping import get_point_risk
get_point_risk(55.7558, 37.6176)  # пример: Москва
```

2. **Построение мультимодального маршрута**

```python
from route_module import build_multimodal_route
route = build_multimodal_route((55.7558,37.6176), (59.9311,30.3609), modules=["truck","rail"], segments_per_leg=3)
```

3. **Обучение модели на большом наборе маршрутов**

```bash
python train_risk_model_large.py
```

4. **Тестирование модели на новом маршруте**

* Использовать `test_model.ipynb` или Python:

```python
from ml_model import RiskMultiRegressor, route_from_addresses
model = RiskMultiRegressor()
model.load("risk_model_trained_large.pkl")
route = route_from_addresses("ул. Пушкина, 12, Воронеж", "ул. Советская, 55, Ростов-на-Дону", ["truck","rail"])
predicted_risks = model.predict(route)
```

---

## Зависимости

* Python 3.8+
* pandas, numpy, scikit-learn, joblib, requests, streamlit

## Streamlit Web Interface

A user-friendly web interface is available for risk assessment:

### Running the Streamlit App

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Ensure the trained model exists:**
   - The app requires `risk_model_trained_large.pkl` in the project directory
   - If it doesn't exist, run `python train_risk_model_large.py` first

3. **Launch the Streamlit app:**
```bash
streamlit run streamlit_app.py
```

4. **Use the interface:**
   - Enter departure and arrival addresses
   - Select departure date
   - Choose preferred transportation mode(s)
   - Click "Calculate Risk Assessment" to get:
     - Risk scores for each transportation mode (0-10 scale)
     - Estimated arrival time and travel duration
     - Recommendations to reduce risks
     - Visual risk breakdown charts

---

## Интеграция с API РЖД

Проект включает модуль `rzd_api_integration.py` для получения реальных расписаний грузовых поездов:

### Возможности:
- Автоматический поиск ближайших железнодорожных станций по координатам
- Получение расписаний грузовых поездов между станциями
- Более точный расчет времени в пути для железнодорожных участков
- Резервный режим с оценкой времени, если API недоступно

### Использование:
В Streamlit интерфейсе можно включить/выключить использование API РЖД через чекбокс "Использовать API РЖД для расписаний".

**Примечание:** Модуль использует неофициальное API РЖД. Для полной интеграции может потребоваться:
- Настройка реальных эндпоинтов API
- Получение API ключей (если требуется)
- Обновление списка станций и их кодов

### Структура модуля:
- `find_nearest_station()` - поиск ближайшей станции
- `get_cargo_train_schedule()` - получение расписания между станциями
- `estimate_cargo_train_time()` - оценка времени в пути
- `get_rail_leg_time()` - расчет времени для участка маршрута

## Цель проекта

* Автоматическое предсказание рисков для мультимодальных маршрутов с учётом погодных условий.
* Интеграция в логистические системы для оценки опасностей на каждом этапе маршрута.
* Использование реальных расписаний транспорта для точного расчета времени доставки.

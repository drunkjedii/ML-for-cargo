#!/usr/bin/env python3
"""
Интеграция с API РЖД для получения расписания грузовых поездов
Использует неофициальное API РЖД для получения реальных расписаний
"""

import requests
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Tuple, List
import time

# Базовый URL для неофициального API РЖД
RZD_API_BASE = "https://pass.rzd.ru/tickets/public/ru"
RZD_STATION_SEARCH = "https://pass.rzd.ru/tickets/public/ru/stations"

# Кэш для станций
_station_cache = {}

def find_nearest_station(lat: float, lon: float, station_name_hint: str = None) -> Optional[Dict]:
    """
    Находит ближайшую железнодорожную станцию по координатам
    Использует геокодирование и поиск станций РЖД
    """
    # Упрощенная реализация - используем известные станции
    # В реальной реализации можно использовать API поиска станций РЖД
    
    # Популярные станции с координатами и кодами РЖД
    major_stations = {
        "Москва": {"code": "2000000", "name": "Москва", "coords": (55.7558, 37.6176)},
        "Санкт-Петербург": {"code": "2004000", "name": "Санкт-Петербург", "coords": (59.9311, 30.3609)},
        "Екатеринбург": {"code": "2030000", "name": "Екатеринбург", "coords": (56.8389, 60.6057)},
        "Новосибирск": {"code": "2040000", "name": "Новосибирск", "coords": (55.0084, 82.9357)},
        "Казань": {"code": "2060000", "name": "Казань", "coords": (55.8304, 49.0661)},
        "Самара": {"code": "2060500", "name": "Самара", "coords": (53.2001, 50.15)},
        "Ростов-на-Дону": {"code": "2064000", "name": "Ростов-на-Дону", "coords": (47.2357, 39.7015)},
        "Воронеж": {"code": "2014300", "name": "Воронеж", "coords": (51.6720, 39.1843)},
        "Нижний Новгород": {"code": "2060001", "name": "Нижний Новгород", "coords": (56.2965, 43.9361)},
        "Краснодар": {"code": "2064001", "name": "Краснодар", "coords": (45.0355, 38.9753)},
        "Омск": {"code": "2044000", "name": "Омск", "coords": (54.9885, 73.3242)},
        "Красноярск": {"code": "2038000", "name": "Красноярск", "coords": (56.0184, 92.8672)},
        "Челябинск": {"code": "2040001", "name": "Челябинск", "coords": (55.1644, 61.4368)},
        "Уфа": {"code": "2060200", "name": "Уфа", "coords": (54.7431, 55.9678)},
        "Пермь": {"code": "2030001", "name": "Пермь", "coords": (58.0105, 56.2294)},
    }
    
    # Поиск ближайшей станции
    min_distance = float('inf')
    nearest = None
    
    for station_name, station_data in major_stations.items():
        station_lat, station_lon = station_data["coords"]
        # Простое расстояние (можно использовать haversine)
        distance = ((lat - station_lat)**2 + (lon - station_lon)**2)**0.5
        
        if distance < min_distance:
            min_distance = distance
            nearest = station_data.copy()
            nearest["distance_deg"] = distance
    
    # Если найдена станция в пределах разумного расстояния (примерно 0.5 градуса = ~50км)
    if nearest and min_distance < 0.5:
        return nearest
    
    # Если не найдена ближайшая станция, но есть подсказка по названию
    if station_name_hint:
        for station_name, station_data in major_stations.items():
            if station_name_hint.lower() in station_name.lower() or station_name.lower() in station_name_hint.lower():
                return station_data.copy()
    
    return None


def get_cargo_train_schedule(
    from_station_code: str,
    to_station_code: str,
    departure_date: datetime
) -> Optional[Dict]:
    """
    Получает расписание грузовых поездов между станциями
    
    Args:
        from_station_code: Код станции отправления
        to_station_code: Код станции назначения
        departure_date: Дата отправления
    
    Returns:
        Словарь с информацией о расписании или None
    """
    try:
        # Форматируем дату для API
        date_str = departure_date.strftime("%d.%m.%Y")
        
        # URL для поиска поездов (примерный формат неофициального API)
        # В реальной реализации нужно использовать актуальные эндпоинты
        
        # Заглушка для демонстрации - в реальности здесь будет запрос к API
        # Пример структуры ответа:
        schedule_data = {
            "from_station": from_station_code,
            "to_station": to_station_code,
            "departure_date": date_str,
            "trains": [],
            "source": "estimated"  # или "rzd_api" если получено из API
        }
        
        # TODO: Интеграция с реальным API РЖД
        # Для подключения реального API РЖД раскомментируйте и настройте следующий код:
        # 
        # Пример использования неофициального API РЖД:
        # try:
        #     # Вариант 1: Использование неофициального API через веб-интерфейс
        #     session = requests.Session()
        #     # Получение сессии и токенов (зависит от конкретной реализации API)
        #     
        #     response = session.post(
        #         f"{RZD_API_BASE}/apib2b/pv1/search",
        #         json={
        #             "from": from_station_code,
        #             "to": to_station_code,
        #             "date": date_str,
        #             "time": "00:00"
        #         },
        #         headers={"Content-Type": "application/json"},
        #         timeout=10
        #     )
        #     
        #     if response.status_code == 200:
        #         data = response.json()
        #         # Парсинг ответа и извлечение расписаний грузовых поездов
        #         trains = []
        #         for train in data.get("trains", []):
        #             if train.get("trainType") == "freight":  # или другой признак грузового поезда
        #                 trains.append({
        #                     "number": train.get("number"),
        #                     "departure_time": train.get("departureTime"),
        #                     "arrival_time": train.get("arrivalTime"),
        #                     "arrival_date": train.get("arrivalDate"),
        #                     "duration": train.get("duration")
        #                 })
        #         
        #         schedule_data["trains"] = trains
        #         schedule_data["source"] = "rzd_api"
        #         
        # except Exception as e:
        #     print(f"Ошибка при запросе к API РЖД: {e}")
        #     # Продолжаем с оценкой
        
        return schedule_data
        
    except Exception as e:
        print(f"Ошибка при получении расписания: {e}")
        return None


def estimate_cargo_train_time(
    from_coords: Tuple[float, float],
    to_coords: Tuple[float, float],
    departure_date: datetime,
    use_api: bool = True
) -> Dict:
    """
    Оценивает время в пути для грузового поезда
    
    Args:
        from_coords: Координаты отправления (lat, lon)
        to_coords: Координаты назначения (lat, lon)
        departure_date: Дата отправления
        use_api: Использовать ли API (если False - только оценка)
    
    Returns:
        Словарь с информацией о времени в пути
    """
    from route_module import haversine
    
    # Находим ближайшие станции
    from_station = find_nearest_station(from_coords[0], from_coords[1])
    to_station = find_nearest_station(to_coords[0], to_coords[1])
    
    if not from_station or not to_station:
        # Если не нашли станции, используем оценку по расстоянию
        distance_km = haversine(from_coords, to_coords)
        # Средняя скорость грузового поезда: 60-80 км/ч
        avg_speed = 70  # км/ч
        estimated_hours = distance_km / avg_speed
        
        return {
            "duration_hours": estimated_hours,
            "source": "estimated",
            "from_station": None,
            "to_station": None,
            "distance_km": distance_km
        }
    
    # Пытаемся получить расписание из API
    schedule = None
    if use_api:
        schedule = get_cargo_train_schedule(
            from_station["code"],
            to_station["code"],
            departure_date
        )
    
    # Если получили расписание из API
    if schedule and schedule.get("source") == "rzd_api" and schedule.get("trains"):
        # Используем первое доступное расписание
        train = schedule["trains"][0]
        departure_time = datetime.strptime(
            f"{departure_date.strftime('%Y-%m-%d')} {train['departure_time']}",
            "%Y-%m-%d %H:%M"
        )
        arrival_time = datetime.strptime(
            f"{train['arrival_date']} {train['arrival_time']}",
            "%Y-%m-%d %H:%M"
        )
        duration = (arrival_time - departure_time).total_seconds() / 3600
        
        return {
            "duration_hours": duration,
            "source": "rzd_api",
            "from_station": from_station["name"],
            "to_station": to_station["name"],
            "train_number": train.get("number"),
            "departure_time": train["departure_time"],
            "arrival_time": train["arrival_time"]
        }
    
    # Оценка на основе расстояния между станциями
    distance_km = haversine(from_coords, to_coords)
    
    # Учитываем, что грузовые поезда медленнее пассажирских
    # Средняя скорость: 60-80 км/ч, но может быть меньше на длинных маршрутах
    if distance_km < 500:
        avg_speed = 70  # км/ч
    elif distance_km < 1500:
        avg_speed = 65  # км/ч
    else:
        avg_speed = 60  # км/ч
    
    # Добавляем время на погрузку/разгрузку и простои (примерно 2-4 часа)
    loading_time = 3  # часа
    estimated_hours = (distance_km / avg_speed) + loading_time
    
    return {
        "duration_hours": estimated_hours,
        "source": "estimated_with_stations",
        "from_station": from_station["name"],
        "to_station": to_station["name"],
        "distance_km": distance_km,
        "avg_speed_kmh": avg_speed
    }


def get_rail_leg_time(
    leg_start: Tuple[float, float],
    leg_end: Tuple[float, float],
    departure_datetime: datetime,
    use_rzd_api: bool = True
) -> float:
    """
    Получает время в пути для железнодорожного участка
    
    Args:
        leg_start: Координаты начала участка
        leg_end: Координаты конца участка
        departure_datetime: Дата и время отправления
        use_rzd_api: Использовать ли API РЖД
    
    Returns:
        Время в пути в часах
    """
    result = estimate_cargo_train_time(
        leg_start,
        leg_end,
        departure_datetime,
        use_api=use_rzd_api
    )
    
    return result["duration_hours"]


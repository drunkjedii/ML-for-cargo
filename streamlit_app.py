#!/usr/bin/env python3
"""
Streamlit Frontend for Risk Model
Provides a user-friendly interface to assess transportation risks
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from ml_model import RiskMultiRegressor, route_from_addresses
from route_module import MODULE_VULN, haversine
from rzd_api_integration import get_rail_leg_time, find_nearest_station

# Page configuration
st.set_page_config(
    page_title="Оценка рисков транспортировки",
    page_icon="🚛",
    layout="wide"
)

# Title and description
st.title("🚛 Система оценки рисков транспортировки")
st.markdown("""
Это приложение оценивает риски транспортировки для мультимодальных маршрутов на основе погодных условий и характеристик маршрута.
Введите данные вашего маршрута ниже, чтобы получить оценку рисков и расчетное время в пути.
""")

# Initialize session state for model loading
@st.cache_resource
def load_model():
    """Load the trained risk model"""
    try:
        model = RiskMultiRegressor()
        model.load("risk_model_trained_large.pkl")
        return model
    except Exception as e:
        st.error(f"Ошибка загрузки модели: {e}")
        return None

# Load model
model = load_model()

if model is None:
    st.error("⚠️ Не удалось загрузить модель оценки рисков. Убедитесь, что файл 'risk_model_trained_large.pkl' существует в директории проекта.")
    st.stop()

# Sidebar for inputs
st.sidebar.header("📋 Информация о маршруте")

# Input fields
departure_address = st.sidebar.text_input(
    "Адрес отправления",
    placeholder="например, ул. Мира, 15, Екатеринбург",
    help="Введите начальный адрес или местоположение"
)

arrival_address = st.sidebar.text_input(
    "Адрес прибытия",
    placeholder="например, ул. Тверская, 7, Москва",
    help="Введите адрес назначения или местоположение"
)

departure_date = st.sidebar.date_input(
    "Дата отправления",
    value=datetime.now().date(),
    min_value=datetime.now().date(),
    help="Выберите запланированную дату отправления"
)

# Transportation mode selection
transport_modes = {
    "Авто": ["truck"],
    "Ж/д": ["rail"],
    "Мор/реч": ["ship"],
    "Авиа": ["air"],
    "Авто + Ж/д": ["truck", "rail"],
    "Авто + Авиа": ["truck", "air"],
    "Авто + Ж/д + Мор/реч": ["truck", "rail", "ship"],
    "Все виды": ["truck", "rail", "ship", "air"]
}

preferred_mode = st.sidebar.selectbox(
    "Предпочтительный вид транспорта",
    options=list(transport_modes.keys()),
    help="Выберите предпочтительный вид(ы) транспорта"
)

# RZD API toggle (only show if rail is in selected modes)
use_rzd_api = st.sidebar.checkbox(
    "Использовать API РЖД для расписаний",
    value=True,
    help="Использовать реальные расписания грузовых поездов РЖД для более точного расчета времени (если доступно)"
)

# Calculate button
calculate_button = st.sidebar.button("🚀 Рассчитать оценку рисков", type="primary", use_container_width=True)

# Main content area
if calculate_button:
    if not departure_address or not arrival_address:
        st.error("⚠️ Пожалуйста, заполните оба адреса - отправления и прибытия.")
    else:
        with st.spinner("🔄 Анализ маршрута и расчет рисков..."):
            try:
                # Get selected modules
                modules = transport_modes[preferred_mode]
                
                # Build route
                route = route_from_addresses(
                    departure_address,
                    arrival_address,
                    modules=modules,
                    segments_per_leg=5
                )
                
                # Predict risks using the model
                risk_predictions = model.predict(route)
                
                # Calculate total distance
                distance_km = 0
                for leg in route["legs"]:
                    leg_distance = haversine(leg["start"], leg["end"])
                    distance_km += leg_distance
                
                # Calculate estimated travel times (in hours)
                # Average speeds: truck=60km/h, ship=30km/h, air=800km/h
                # Rail uses RZD API for realistic schedules
                speed_map = {
                    "truck": 60,
                    "ship": 30,
                    "air": 800
                }
                
                total_time_hours = 0
                rail_schedule_info = []  # Для хранения информации о расписаниях
                current_departure_time = datetime.combine(departure_date, datetime.now().time())
                
                for leg_idx, leg in enumerate(route["legs"]):
                    leg_distance = haversine(leg["start"], leg["end"])
                    
                    if leg["module"] == "rail":
                        # Используем API РЖД для железнодорожных участков
                        try:
                            leg_time = get_rail_leg_time(
                                leg["start"],
                                leg["end"],
                                current_departure_time,
                                use_rzd_api=use_rzd_api
                            )
                            
                            # Сохраняем информацию о расписании
                            from_station = find_nearest_station(leg["start"][0], leg["start"][1])
                            to_station = find_nearest_station(leg["end"][0], leg["end"][1])
                            
                            if from_station and to_station:
                                rail_schedule_info.append({
                                    "leg": leg_idx + 1,
                                    "from": from_station["name"],
                                    "to": to_station["name"],
                                    "duration_hours": leg_time,
                                    "departure": current_departure_time.strftime("%Y-%m-%d %H:%M")
                                })
                            
                            # Обновляем время отправления для следующего участка
                            current_departure_time = current_departure_time + timedelta(hours=leg_time)
                            
                        except Exception as e:
                            # Если API недоступно, используем оценку
                            st.warning(f"⚠️ API РЖД недоступно для участка {leg_idx + 1}, используется оценка времени")
                            avg_speed = 70  # км/ч для грузовых поездов
                            avg_risk = route["summary"].get(leg["module"], {}).get("avg_risk", 0)
                            risk_factor = 1.0 - (avg_risk / 10) * 0.3
                            leg_time = leg_distance / (avg_speed * risk_factor)
                            current_departure_time = current_departure_time + timedelta(hours=leg_time)
                    else:
                        # Для других видов транспорта используем стандартный расчет
                        speed = speed_map.get(leg["module"], 60)
                        # Adjust speed based on risk (higher risk = slower speed)
                        avg_risk = route["summary"].get(leg["module"], {}).get("avg_risk", 0)
                        risk_factor = 1.0 - (avg_risk / 10) * 0.3  # Up to 30% speed reduction
                        leg_time = leg_distance / (speed * risk_factor)
                        current_departure_time = current_departure_time + timedelta(hours=leg_time)
                    
                    total_time_hours += leg_time
                
                # Calculate arrival time
                departure_datetime = datetime.combine(departure_date, datetime.now().time())
                arrival_datetime = departure_datetime + timedelta(hours=total_time_hours)
                
                # Display results
                st.success("✅ Оценка рисков завершена!")
                
                # Create two columns for results
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("📍 Информация о маршруте")
                    st.write(f"**Откуда:** {departure_address}")
                    st.write(f"**Куда:** {arrival_address}")
                    st.write(f"**Расстояние:** {distance_km:.2f} км")
                    st.write(f"**Виды транспорта:** {', '.join([MODULE_VULN[m]['label'] for m in modules])}")
                    st.write(f"**Отправление:** {departure_datetime.strftime('%Y-%m-%d %H:%M')}")
                    st.write(f"**Расчетное прибытие:** {arrival_datetime.strftime('%Y-%m-%d %H:%M')}")
                    st.write(f"**Расчетная длительность:** {total_time_hours:.1f} часов ({total_time_hours/24:.1f} дней)")
                    
                    # Показываем информацию о железнодорожных расписаниях, если есть
                    if rail_schedule_info and "rail" in modules:
                        st.markdown("---")
                        st.markdown("**🚂 Информация о железнодорожных участках:**")
                        for schedule in rail_schedule_info:
                            st.write(f"  • Участок {schedule['leg']}: {schedule['from']} → {schedule['to']}")
                            st.write(f"    Время в пути: {schedule['duration_hours']:.1f} часов")
                
                with col2:
                    st.subheader("⚠️ Оценка рисков")
                    
                    # Display risks for all modules (highlighting those used in route)
                    risk_data = []
                    for module in MODULE_VULN.keys():
                        risk_key = f"avg_module_risk_{module}"
                        if risk_key in risk_predictions:
                            risk_score = risk_predictions[risk_key]
                            risk_score = max(0, min(10, risk_score))  # Clamp to 0-10
                            module_label = MODULE_VULN[module]["label"]
                            is_used = module in modules
                            risk_data.append({
                                "Вид транспорта": f"{'✓ ' if is_used else ''}{module_label}",
                                "Оценка риска": f"{risk_score:.1f}/10",
                                "Используется в маршруте": "Да" if is_used else "Нет"
                            })
                    
                    if risk_data:
                        risk_df = pd.DataFrame(risk_data)
                        st.dataframe(risk_df, use_container_width=True, hide_index=True)
                
                # Risk visualization
                st.subheader("📊 Распределение рисков по видам транспорта")
                
                # Create a bar chart for all modules
                chart_data = {}
                for module in MODULE_VULN.keys():
                    risk_key = f"avg_module_risk_{module}"
                    if risk_key in risk_predictions:
                        risk_score = max(0, min(10, risk_predictions[risk_key]))
                        module_label = MODULE_VULN[module]["label"]
                        # Add indicator for modules used in route
                        if module in modules:
                            module_label = f"{module_label} (Используется)"
                        chart_data[module_label] = risk_score
                
                if chart_data:
                    st.bar_chart(chart_data)
                
                # Risk level interpretation
                st.subheader("🎯 Интерпретация уровня риска")
                
                risk_interpretations = {
                    (0, 2): ("🟢 Низкий риск", "Безопасные условия для транспортировки"),
                    (2, 5): ("🟡 Умеренный риск", "Рекомендуется осторожность, следите за условиями"),
                    (5, 7): ("🟠 Высокий риск", "Значительные риски, рассмотрите альтернативы"),
                    (7, 10): ("🔴 Очень высокий риск", "Опасные условия, по возможности отложите")
                }
                
                # Tips section
                st.subheader("💡 Рекомендации по снижению рисков")
                
                tips = []
                for module in modules:
                    if module in risk_predictions:
                        risk_score = max(0, min(10, risk_predictions[f"avg_module_risk_{module}"]))
                        module_label = MODULE_VULN[module]["label"]
                        
                        # Determine risk level
                        risk_level = None
                        for (low, high), (icon, desc) in risk_interpretations.items():
                            if low <= risk_score < high:
                                risk_level = (icon, desc)
                                break
                        
                        if risk_level:
                            tips.append(f"**{module_label}** ({risk_score:.1f}/10): {risk_level[0]} {risk_level[1]}")
                        
                        # Module-specific tips
                        if module == "truck":
                            if risk_score > 5:
                                tips.append(f"  • Рассмотрите использование железнодорожного транспорта для части маршрута")
                                tips.append(f"  • Проверьте состояние дорог и прогноз погоды")
                                tips.append(f"  • Убедитесь, что транспортное средство оборудовано для неблагоприятных погодных условий")
                        elif module == "rail":
                            if risk_score > 5:
                                tips.append(f"  • Следите за обновлениями железнодорожного сообщения")
                                tips.append(f"  • Рассмотрите альтернативные маршруты, если они доступны")
                        elif module == "ship":
                            if risk_score > 5:
                                tips.append(f"  • Проверьте морские условия и прогноз волн")
                                tips.append(f"  • Рассмотрите авиационный транспорт для срочных грузов")
                                tips.append(f"  • Убедитесь, что судно подходит для текущих условий")
                        elif module == "air":
                            if risk_score > 5:
                                tips.append(f"  • Следите за статусом рейсов и погодой в аэропортах")
                                tips.append(f"  • Рассмотрите альтернативы наземного транспорта")
                                tips.append(f"  • Проверьте возможные задержки или отмены")
                
                # Display tips
                if tips:
                    for tip in tips:
                        st.markdown(tip)
                else:
                    st.info("✅ Все виды транспорта показывают низкий уровень риска. Безопасно продолжать!")
                
                # Additional route details
                with st.expander("🔍 Детальная информация о маршруте"):
                    st.json({
                        "route_summary": route.get("summary", {}),
                        "number_of_legs": len(route.get("legs", [])),
                        "modules_used": route.get("modules", []),
                        "generated_at": route.get("generated_at", "")
                    })
                
            except Exception as e:
                st.error(f"❌ Ошибка обработки маршрута: {str(e)}")
                st.exception(e)

else:
    # Show instructions when app first loads
    st.info("👈 Пожалуйста, заполните информацию о маршруте в боковой панели и нажмите 'Рассчитать оценку рисков' для начала.")
    
    # Show example
    st.subheader("📝 Пример использования")
    st.markdown("""
    1. **Введите адрес отправления**: например, "ул. Мира, 15, Екатеринбург"
    2. **Введите адрес прибытия**: например, "ул. Тверская, 7, Москва"
    3. **Выберите дату отправления**: Выберите запланированную дату отправления
    4. **Выберите вид транспорта**: Выберите из доступных вариантов
    5. **Нажмите Рассчитать**: Получите оценку рисков и расчетное время в пути
    """)
    
    # Show module information
    st.subheader("🚛 Доступные виды транспорта")
    mode_info = pd.DataFrame([
        {"Вид транспорта": MODULE_VULN[m]["label"], "Код": m, "Множитель уязвимости": MODULE_VULN[m]["mult"]}
        for m in MODULE_VULN.keys()
    ])
    st.dataframe(mode_info, use_container_width=True, hide_index=True)


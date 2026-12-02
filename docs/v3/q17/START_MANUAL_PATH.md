# Q17 — GFMealCalc: начало этапа после частичного Q16
02.12.2026. База Q16: 4f835d24e20c1fdc92d36cd19be1703d0ba4e4ac. Q16 транспорт: Android 12 run 46875037184 SUCCESS. Числовые зависимости Q16 не закрыты.
Нормативный источник: 20_УТВЕРЖДЁННЫЙ_ПОРЯДОК_ПОДКЛЮЧЕНИЯ_29_СИСТЕМ_V3.md, редакция 1.1, раздел Q17; REPORT_ПОВТОРНЫЙ_АУДИТ_ПЛАНА_Q00_Q29_v1.1_20261122.md. Ручной путь Q17 не должен ждать готовности Q16 Auto. Требуется действующая явно выбранная ручная настройка и проверенные входы; не придумывать значения, не переносить результаты тестов на лечение.
 
Порядок: план еды → расчёт → подтверждённый факт укола → расчёт времени ожидания → подтверждённый факт еды. Таймер только после фактического подтверждения укола. Результаты расчётов не являются фактами. Все межмодульные данные и запись через GFStorage.
 
Первый этап: определить точный донор, версию, исходные формулы и согласованный интерфейс; представить HTML для утверждения до изменений математики/интерфейса. Не подключать недоступные Auto-предложения. Не проводить общий повторный аудит Q01–Q16. RET-011 остаётся открыт до положительного сквозного workflow; RET-009/012/014/008 учитывать при интеграции. Не считать план или QA-макет рабочей сборкой.
 
Найденные пути с именем MealCalc в дереве GitHub (инвентаризация по пути, не подтверждение доноров):
- android-mvp3/app/src/main/assets/www/integration/approved_routes/GFMealCalc_v0.3.0_VIEW.html (12065 bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.2 (undefined bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.2/adapters (undefined bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.2/adapters/gf_food_entrypoint.js (3416 bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.2/adapters/gf_food_entrypoint_v0.1.2.js (3445 bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.2/adapters/gfmeal_controller.js (4819 bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.2/src (undefined bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.2/src/gf_meal_calc.js (8900 bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.3 (undefined bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.3/src (undefined bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.3/src/gf_meal_calc.js (9097 bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.4 (undefined bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.4/src (undefined bytes)
- android-mvp3/app/src/main/assets/www/modules/GFMealCalc_v0.1.4/src/gf_meal_calc.js (9364 bytes)
- docs/mvp3-cl042/original_sources/gf_meal_calc_v0.1.2.js (8899 bytes)
- docs/mvp3-unified-feedback/originals/GFMealCalc_UI_v0.3.0_APPROVED_SOURCE.html (130484 bytes)
 
Q17: SOURCE_DISCOVERY / DESIGN_PENDING. Q16: PARTIAL_TECHNICAL. GFStorage и активные коэффициенты не изменены.

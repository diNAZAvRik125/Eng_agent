# ANSYS Fluent (CFD) — справочный конспект

> Тип: справочный конспект для внутренней базы знаний. Собран по открытым
> источникам (см. «Источники»). Это НЕ официальная документация; пункты меню
> и значения по умолчанию сверяйте со справкой вашей версии ANSYS.
> Дата сборки: 2026-06-09.

## Что это и зачем

ANSYS Fluent — коммерческий CFD-пакет на **методе конечных объёмов** для
расчёта течений, тепло- и массопереноса, многофазных и реагирующих потоков.
Запускается обычно внутри **ANSYS Workbench** (геометрия → сетка → расчёт).

## Ключевые понятия

- **Два типа решателя:**
  - *Pressure-Based* (давление-ориентированный) — для несжимаемых и слабо
    сжимаемых течений; поле давления получают из уравнения коррекции давления
    (алгоритмы SIMPLE/SIMPLEC/PISO — сегрегированный, или Coupled).
  - *Density-Based* — для сжимаемых высокоскоростных течений.
- **Уравнение энергии** (Energy) включается отдельно для тепловых задач.
- **Модели турбулентности:** k-ε (Standard / RNG / Realizable),
  k-ω (Standard / **SST**), Reynolds Stress (RSM), LES/DES. Пристеночное
  моделирование: wall functions vs. Enhanced/Scalable Wall Treatment.
- **Многофазность:** VOF (свободная поверхность), Mixture, Eulerian
  (в т.ч. granular — для плотной пульпы).
- **Граничные условия:** velocity-inlet, pressure-inlet, mass-flow-inlet,
  pressure-outlet, wall (no-slip), symmetry, axis (для 2D-осесимметрии).

## Типовой рабочий процесс

1. **Геометрия:** SpaceClaim или DesignModeler; для 2D — поверхностное тело.
2. **Сетка:** Fluent Meshing (poly/poly-hexcore) или ANSYS Meshing; следить за
   `Minimum Orthogonal Quality` и `Maximum Aspect Ratio`.
3. **Setup:** General (тип решателя, Steady/Transient, gravity) → Models
   (Energy, Viscous) → Materials → Cell Zone Conditions → Boundary Conditions.
4. **Solution:** Methods (схемы: Least Squares, Second Order Upwind),
   Controls (релаксация), Report Definitions (мониторы), Initialization
   (Hybrid/Standard), Run Calculation.
5. **Сходимость:** контролировать невязки (continuity, momentum, energy) и
   выход интегральных мониторов на плато.
6. **Постобработка:** контуры, векторы, линии тока, XY-Plot по линиям/сечениям.

## Где искать в документации / интерфейсе

- Официальный портал справки: `ansyshelp.ansys.com` — разделы **Fluent Theory
  Guide** (физика и модели) и **Fluent User's Guide** (как настраивать).
- Сообщество и разбор кейсов: **ANSYS Innovation Space**.
- Report Definitions: Solution → Report Definitions → Surface/Flux Report.

## Частые ошибки и подводные камни

- **Масштаб сетки**: геометрия в мм, прочитанная как метры → нефизичные
  результаты и floating point exception. Проверять `Mesh → Scale`.
- Температуры в Кельвинах vs. °C: если не сменить единицы, вводить в K
  (10 °C = 283.15 K).
- Стенки между средами должны быть **Coupled** в сопряжённых тепловых задачах.
- Знак массового расхода на выходе отрицательный из-за направления нормали —
  для отчёта берут модуль.
- Брать значения для таблиц лучше из **Report Definitions**, а не «на глаз» с
  графиков.

## Связь с нашими задачами

- **2D-канал (Пуазейль)**: pressure-based, Steady, Laminar при Re=200;
  velocity-inlet / pressure-outlet / no-slip wall.
- **Сеточная сходимость Tube_2D**: одинаковая постановка на 6 сетках,
  сравнение `p_stat`, `p_tot`, VFR; вывод о рабочей сетке.
- **Обтекание зданий**: k-ω SST для отрыва, контроль Orthogonal Quality.
- **Теплообменник «труба в трубе»**: Energy On, Coupled-стенки, отчёты
  `T_cold_out`, `T_hot_out`, расходы; тепловой поток Q = |ṁ|·Cp·ΔT.
- **Задвижка/Kv**: Realizable k-ε, Pressure Inlet/Outlet, `Kv = Q/√(Δp_bar)`.
- **Зумпф/пульпа**: Eulerian/Mixture многофазность, transient, контроль числа
  Куранта и баланса фаз по выходам.

## Источники

- ANSYS Help (официальный портал документации Fluent): https://ansyshelp.ansys.com
- ANSYS FLUENT Theory Guide — Overview of Flow Solvers (свободный зеркальный текст, v12): https://www.afs.enea.it/project/neptunius/docs/fluent/html/th/node360.htm
- ANSYS FLUENT Theory Guide — Turbulence: https://www.afs.enea.it/project/neptunius/docs/fluent/html/th/node42.htm
- ANSYS FLUENT User's Guide — Modeling Turbulence: https://www.afs.enea.it/project/neptunius/docs/fluent/html/ug/node405.htm
- ANSYS Innovation Space (форум/знания): https://innovationspace.ansys.com/knowledge/forums/

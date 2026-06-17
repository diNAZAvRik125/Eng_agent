# ANSYS Mechanical / Workbench (МКЭ) — справочный конспект

> Тип: справочный конспект для внутренней базы знаний. Собран по открытым
> источникам (см. «Источники»). Это НЕ официальная документация; пункты меню
> и значения по умолчанию сверяйте со справкой вашей версии ANSYS.
> Дата сборки: 2026-06-09.

## Что это и зачем

ANSYS Workbench — среда-«хаб», связывающая блоки расчёта (Static Structural,
Transient/Steady-State Thermal, Modal и т.д.), общие материалы (Engineering
Data), геометрию (SpaceClaim/DesignModeler) и сам решатель **Mechanical**
(на основе **метода конечных элементов, МКЭ**).

## Ключевые понятия

- **Проект Workbench**: систему собирают из ячеек — Engineering Data →
  Geometry → Model (Mechanical) → Setup → Solution → Results.
- **Static Structural**: статический прочностной расчёт — перемещения,
  деформации, напряжения при заданных нагрузках и закреплениях.
- **Сетка (Mesh)** и её методы:
  - *Automatic*, *Tetrahedrons* (тетраэдры — универсально),
  - *Sweep* (протяжка — для вытянутых/призматических тел),
  - *MultiZone* (автоматическое разбиение на структурированные и свободные
    зоны, преимущественно гекса-сетка),
  - *Hex Dominant*.
  - Метрики качества: Orthogonal Quality, Skewness, Aspect Ratio.
- **Граничные условия и нагрузки**: Fixed Support (защемление), Displacement,
  Force, Pressure, Moment; контакты (Bonded, Frictional …).
- **Результаты**: Total Deformation, Equivalent (von Mises) Stress, Normal/
  Elastic Strain, а коэффициент запаса — через Stress Tool или User Defined
  Result.
- **Единицы**: при системе Metric (m, kg, N, s) напряжение в **паскалях** (Pa).

## Типовой рабочий процесс

1. Геометрия в SpaceClaim → экспорт (напр. Parasolid) → импорт в Workbench.
2. Engineering Data: задать материал (E, ν, плотность, при тепловых задачах —
   теплопроводность, Cp, коэффициент теплового расширения).
3. Mesh: выбрать метод (Sweep для балочной детали), при необходимости —
   локальное измельчение.
4. Задать Fixed Support и нагрузки (Force/Pressure).
5. Solve; вывести Deformation, Equivalent Stress, Strain, Safety Factor.
6. Проверка: баланс реакций, деформированная форма, исследование сходимости
   по сетке (минимум 3 уровня для значимого вывода).

## Где искать в документации / интерфейсе

- `ansyshelp.ansys.com` — **Mechanical User's Guide** и **Meshing User's
  Guide**.
- Коэффициент запаса вручную: Solution → Insert → User Defined Result,
  выражение в **базовых единицах**, напр. `250e6 / SEQV` (а не `250 / SEQV`).
- Stress Tool: Solution → Insert → Stress Tool (Max Equivalent Stress и т.п.).

## Частые ошибки и подводные камни

- Предупреждение «result file does not indicate the unit system …» — это
  **не ошибка**, а напоминание о системе единиц проекта.
- Неверная единица в User Defined Result: `250 / SEQV` в системе m-kg-N-s
  трактует 250 как **250 Па**, давая абсурдный запас; правильно `250e6 / SEQV`.
- Fixed Support везде «по умолчанию» завышает жёсткость и сдвигает результат —
  сопоставляйте с реальной схемой опирания.
- Для оценки прочности важен **минимальный** коэффициент запаса, а не максимум.

## Связь с нашими задачами

- **ЛР №1 (вариант 8)**: SpaceClaim → Parasolid → Static Structural, сетка
  Sweep, Fixed Support + Force. Получено `σ_eq,max ≈ 73.19 МПа` при `Re=250 МПа`,
  коэффициент запаса `n_min = 250e6/SEQV ≈ 3.42`. Проверка: 250/73.19 ≈ 3.42.
- **ЛР №5 (термоупругость UO₂)**: связанные Steady-State/Transient Thermal +
  Static Structural; в Engineering Data нужны λ, Cp, α (для transient — Cp
  обязателен). Граничные условия: объёмное тепловыделение + конвекция,
  условия симметрии для 1/4 цилиндра.
- **Сетка/SpaceClaim**: методы Sweep/MultiZone, контроль Orthogonal Quality —
  те же метрики, что вы выписываете в отчётах.

## Источники

- ANSYS Help (официальный портал Mechanical/Meshing): https://ansyshelp.ansys.com
- Mesh Methods and Element Types in ANSYS Workbench (Mechead): https://www.mechead.com/mesh-methods-and-element-types-in-ansys-workbench/
- Workbench Meshing Techniques (SimuTech): https://simutechgroup.com/ansys-workbench-meshing-techniques/
- Structural modeling with ANSYS Workbench Mechanical (ANSYS Innovation Space): https://innovationspace.ansys.com/knowledge/forums/topic/structural-modeling-with-ansys-workbench-mechanical/
- ANSYS Meshing User's Guide (PDF, Release 13.0): https://www.researchgate.net/profile/Mohamed-Mourad-Lafifi/post/attachment/download/Meshing_Tutorial_Ans.sys.pdf

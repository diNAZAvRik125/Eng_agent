# Каталог локальных мануалов ANSYS (для агента, без внешней БД)

PDF-мануалы (ANSYS 2024 R2) лежат локально в папке `Ansys Manuals/` (в git не
коммитятся). Агент `ansys-cae-specialist` отвечает по ним **напрямую с диска**:
сначала по этому каталогу выбирает нужный мануал, затем ищет страницы локальным
поиском и читает их.

## Как пользоваться (без БД и без OpenAI)

1. Найти страницы по ключевым словам:
   `python tools/pdf_search.py "<часть имени>" "<ключевые слова>"`
   (несколько слов через пробел = AND).
2. Прочитать найденные страницы инструментом Read: PDF, `pages="N-M"`.
3. Ответить со ссылкой на мануал и номер страницы.
4. Полный список файлов: `python tools/pdf_search.py --list` (или `--list fluent`).

## Карта тем → мануалы

### CFD — ANSYS Fluent
- `Ansys_Fluent_Users_Guide.pdf` — как настраивать (решатель, модели, BC, методы).
- `Ansys_Fluent_Theory_Guide.pdf` — физика и модели (турбулентность, многофазность, энергия).
- `Ansys_Fluent_Tutorial_Guide_2024_R2.pdf` — пошаговые примеры.
- `Ansys_Fluent_UDF_Manual.pdf` — пользовательские функции (UDF).
- `Ansys_Fluent_Text_Command_List.pdf` — TUI-команды. `PyFluent_Guide.pdf` — Python API.
- `Ansys_Fluent_in_Ansys_Workbench_Users_Guide.pdf`, `Fluent_Workspaces_Users_Guide.pdf`.

### CFD — ANSYS CFX
- `Ansys_CFX-Solver_Modeling_Guide.pdf`, `Ansys_CFX-Solver_Theory_Guide.pdf`,
  `Ansys_CFX-Pre_Users_Guide.pdf`, `Ansys_CFX_Reference_Guide.pdf`,
  `Ansys_CFX_Tutorials_2024_R2.pdf`. Турбо: `Ansys_TurboGrid_*`, `Ansys_TurboSystem_*`.

### Сетка и геометрия
- `ANSYS_Meshing_Users_Guide.pdf` (+ `ANSYS_Meshing_Tutorial_Guide_2024_R2.pdf`) —
  методы (Sweep/MultiZone/Tetrahedrons), метрики (Orthogonal Quality, Skewness, Aspect Ratio).
- `Ansys_ICEM_CFD_*` — ICEM CFD. `DesignModeler_Users_Guide.pdf`, `SpaceClaim_Documentation.pdf`,
  `Discovery_Documentation.pdf`, `CAD_Integration.pdf`.

### Прочность — Mechanical (Workbench GUI)
- `Ansys_Mechanical_Users_Guide.pdf` — основной интерфейс и постановка.
- `ANSYS_Mechanical_Tutorials_2024_R2.pdf`, `Mechanical_Object_Reference.pdf`.
- `Ansys_Scripting_in_Mechanical_Guide.pdf` — автоматизация (Python/ACT).
- `Structural_Optimization_in_Mechanical.pdf`, `Mechanical_Acoustic_Analysis_Guide.pdf`.

### Прочность — Mechanical APDL (классика)
- `ANSYS_Mechanical_APDL_Theory_Reference.pdf` — теория МКЭ.
- `ANSYS_Mechanical_APDL_Element_Reference.pdf`, `ANSYS_Mechanical_APDL_Material_Reference.pdf`.
- `Ansys_Mechanical_APDL_Command_Reference.pdf`, `Ansys_Parametric_Design_Language_Guide.pdf` (APDL).
- Анализы: `ANSYS_Mechanical_APDL_Structural_Analysis_Guide.pdf`,
  `ANSYS_Mechanical_APDL_Thermal_Analysis_Guide.pdf`,
  `ANSYS_Mechanical_APDL_Basic_Analysis_Guide.pdf`,
  `ANSYS_Mechanical_APDL_Advanced_Analysis_Guide.pdf`,
  `ANSYS_Mechanical_APDL_Contact_Technology_Guide.pdf`,
  `Ansys_Mechanical_APDL_Fracture_Analysis_Guide.pdf`,
  `ANSYS_Mechanical_APDL_Coupled-Field_Analysis_Guide.pdf`,
  `ANSYS_Mechanical_APDL_Modeling_and_Meshing_Guide.pdf`.
- Контроль: `Ansys_Mechanical_APDL_Verification_Manual.pdf`,
  `ANSYS_Mechanical_APDL_Technology_Showcase_Example_Problems.pdf`.

### Платформа Workbench и связка
- `Workbench_Users_Guide.pdf`, `Workbench_Scripting_Guide.pdf`,
  `System_Coupling_Users_Guide.pdf`, `Engineering_Data_Users_Guide.pdf`,
  `Ansys_Remote_Solve_Manager_Users_Guide.pdf`.

### Оптимизация / робастность / DOE
- `DesignXplorer_Users_Guide.pdf`, `optiSLang_Users_Guide.pdf`,
  `Methods_for_Multi-Disciplinary_Optimization_and_Robustness_Analysis.pdf`.

### Сыпучие/частицы (DEM) — Rocky
- `Rocky_User_Manual.pdf`, `Rocky_Technical_Manual.pdf`,
  `Rocky_CFD_Coupling_Technical_Manual.pdf`, `Rocky_SPH_Technical_Manual.pdf`,
  `Rocky_Tutorial_Guide.pdf`. (Релевантно задачам пульпы/зумпфа.)

### Химия/горение — Chemkin / Forte
- `Ansys_Chemkin_Theory_Manual.pdf`, `Ansys_Chemkin_Input_Manual.pdf`,
  `Ansys_Chemkin_Tutorials_2024_R2.pdf`, `Ansys_Forte_*`.

### Явная динамика / удары
- `Ansys_Explicit_Dynamics_Analysis_Guide.pdf`, `ANSYS_Autodyn_Users_Manual.pdf`,
  `LS-DYNA_Users_Guide.pdf`.

### Электроника/тепло, лёд, композиты, прочее
- `Ansys_Icepak_Users_Guide.pdf` (охлаждение электроники),
  `Ansys_FENSAP-ICE_User_Manual.pdf` (обледенение), `ACP_Users_Guide.pdf` (композиты),
  `Sherlock_Users_Guide.pdf` (надёжность электроники), `Additive_*` (аддитивка).

### Постобработка
- `Ansys_CFD-Post_Users_Guide.pdf`, `Ansys_EnSight_User_Manual.pdf`.

> Полный список (все ~230 файлов): `python tools/pdf_search.py --list`.

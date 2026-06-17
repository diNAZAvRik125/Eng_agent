# OpenFOAM — справочный конспект

> Тип: справочный конспект для внутренней базы знаний. Собран по открытым
> источникам (см. «Источники»). Это НЕ официальная документация; конкретные
> имена решателей и ключи словарей сверяйте со справкой вашей версии.
> Дата сборки: 2026-06-09.

## Что это и зачем

OpenFOAM (Open Field Operation And Manipulation) — открытый (GPL) набор
библиотек и решателей для вычислительной механики сплошных сред на C++.
В основе — **метод конечных объёмов (FVM)** на сетках из произвольных
многогранных ячеек. Применяется для CFD, теплопередачи, многофазных течений,
горения, иногда прочности.

Есть две основные ветки (важно не путать версии и документацию):

- **OpenFOAM Foundation** — `openfoam.org`, версии вида 9, 10, 11, 12.
- **ESI / OpenCFD** — `openfoam.com`, версии вида v2312, v2406.
- Удобный пользовательский гайд ведёт **CFD Direct** — `doc.cfd.direct`.
- На Windows часто используют **blueCFD-Core** (порт OpenFOAM под Windows),
  как в вашей лабораторной по теплопроводности.

## Ключевые понятия

- **FVM**: уравнения сохранения интегрируются по контрольным объёмам; то, что
  втекает в ячейку, должно из неё вытекать — отсюда строгая консервативность.
- **Сегрегированное решение**: переменные (давление, компоненты скорости,
  скаляры) решаются по очереди, итерационно, до снижения невязок.
- **Структура кейса** — три папки:
  - `0/` — начальные и граничные условия для полей (U, p, T, k, epsilon …);
  - `constant/` — сетка (`polyMesh`) и физические свойства
    (`transportProperties`, `thermophysicalProperties` …);
  - `system/` — управление расчётом: `controlDict` (время, шаг, запись),
    `fvSchemes` (схемы дискретизации), `fvSolution` (линейные решатели,
    SIMPLE/PIMPLE, релаксация).

## Типовой рабочий процесс

1. Подготовить геометрию и сетку: `blockMesh` (блочная) и/или `snappyHexMesh`
   (по STL-поверхностям), проверить `checkMesh`.
2. Задать поля и граничные условия в `0/`.
3. Выбрать решатель под физику задачи (см. ниже).
4. Настроить `fvSchemes` и `fvSolution`; задать `controlDict`.
5. Запустить решатель, контролировать невязки и (через functionObjects)
   интегральные величины.
6. Постобработка в **ParaView** (`paraFoam`) — поля, срезы (Slice), линии тока.

### Часто используемые стандартные решатели

- `icoFoam` — ламинарное несжимаемое течение (учебный).
- `simpleFoam` — стационарное несжимаемое RANS-течение (алгоритм SIMPLE).
- `pimpleFoam` — нестационарное несжимаемое течение (алгоритм PIMPLE).
- `interFoam` — две несмешивающиеся жидкости, метод VOF (свободная поверхность).
- `rhoSimpleFoam` / `rhoPimpleFoam` — сжимаемые течения.
- `buoyantSimpleFoam` / `buoyantPimpleFoam` — течения с естественной конвекцией.
- `chtMultiRegionFoam` — сопряжённый теплообмен (жидкость + твёрдое тело).
- `reactingFoam` — реагирующие течения / горение (chemistry, combustion).
- `laplacianFoam` — чистая теплопроводность/диффузия (∂T/∂t = α∇²T).
- `scalarTransportFoam` — перенос пассивного скаляра при заданном поле скорости.

## Где искать в документации / интерфейсе

- Пользовательский гайд: `doc.cfd.direct/openfoam/user-guide` (разделы
  «Standard solvers», «Numerical schemes», «Solution and algorithm control»).
- Описание утилит и FVM-опций: `openfoam.com/documentation`.
- Список схем — в `system/fvSchemes`; линейные решатели и контроль алгоритма —
  в `system/fvSolution`.

## Частые ошибки и подводные камни

- Несоответствие версии и документации (org vs com): ключи и решатели могут
  отличаться.
- Плохая сетка после `snappyHexMesh`: всегда смотреть `checkMesh`
  (non-orthogonality, skewness) до запуска.
- Расходимость из-за слишком больших шагов/Courant: для нестационарных задач
  контролировать число Куранта; начинать с First Order, затем повышать порядок.
- BC заданы не от физики, а «по шаблону» — частая причина нефизичных полей.

## Связь с нашими задачами

- В лабораторной **HeatHole** (теплопроводность детали с отверстием) кейс
  собран как `0/ constant/ system/`, сетка — `blockMesh` + `snappyHexMesh`,
  решатель — `scalarTransportFoam`, постобработка — срез в ParaView. Для чистой
  теплопроводности альтернатива — `laplacianFoam`.
- Методически это тот же CFD-стек, что и в Fluent: решатель, схемы, сетка,
  граничные условия и верификация остаются ключевыми.

## Источники

- OpenFOAM User Guide (CFD Direct), Standard solvers: https://doc.cfd.direct/openfoam/user-guide-v13/standard-solvers
- OpenFOAM User Guide, Solution and algorithm control: https://doc.cfd.direct/openfoam/user-guide-v13/fvsolution
- OpenFOAM (ESI) Documentation: https://www.openfoam.com/documentation/guides/latest/doc/
- OpenFOAM guide / Finite volume method (OpenFOAMWiki): https://openfoamwiki.net/index.php/OpenFOAM_guide/Finite_volume_method
- OpenFOAM Foundation: https://openfoam.org/

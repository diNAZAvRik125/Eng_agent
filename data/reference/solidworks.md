# SolidWorks (Dassault Systèmes) — справочный конспект

> Тип: справочный конспект для внутренней базы знаний. Собран по открытым
> источникам (см. «Источники»). Это НЕ официальная документация; версии и
> пункты меню сверяйте со справкой вендора. Дата сборки: 2026-06-09.

## Что это и зачем

SOLIDWORKS — коммерческая параметрическая 3D-CAD-система компании
**Dassault Systèmes** (приобретена в 1997). Основана на параметрическом
**feature-based** подходе: деталь строится из последовательности операций
(features), которые легко изменять.

## Ключевые понятия

- **Деталь (Part)** → **Сборка (Assembly)** → **Чертёж (Drawing)** —
  ассоциативно связаны: изменение модели обновляет чертежи.
- **SOLIDWORKS Simulation** — встроенный МКЭ-анализ (прочность и др.).
- **SOLIDWORKS Flow Simulation** — CAD-встроенный CFD (течения и теплообмен)
  прямо по нативной геометрии.
- Импорт/экспорт нейтральных форматов: STEP, IGES, **Parasolid** и др.
- Свежие версии (2025/2026) добавляют AI-помощников для проектирования.

## Типовой рабочий процесс (в связке с расчётом)

1. Параметрическая модель детали/сборки.
2. Для расчёта: либо SOLIDWORKS Simulation/Flow Simulation, либо экспорт в
   нейтральный формат (например **Parasolid**) и импорт во внешний CAE.
3. Выпуск ассоциативных чертежей.

## Где искать в документации / интерфейсе

- Официальные ресурсы: `3ds.com/products/solidworks`, `solidworks.com`.

## Частые ошибки и подводные камни

- При экспорте в нейтральный формат следить за сшивкой тел и упрощением мелких
  деталей, не влияющих на расчёт.
- Flow Simulation удобен, но критичные кейсы всё равно сверять на более
  детальной CFD-постановке.

## Связь с нашими задачами

- Ваш пайплайн «CAD → нейтральный формат (Parasolid) → ANSYS» полностью
  применим к SolidWorks (вы делали аналогично из SpaceClaim в ЛР1).

## Источники

- SOLIDWORKS — продукт (Dassault Systèmes): https://www.3ds.com/products/solidworks
- SOLIDWORKS Design (официальный сайт): https://www.solidworks.com/product/solidworks-design
- SolidWorks — Wikipedia: https://en.wikipedia.org/wiki/SolidWorks
- Dassault Systèmes анонс SOLIDWORKS 2026: https://www.3ds.com/newsroom/media-alerts/dassault-systemes-announces-solidworks-2026-ai-powered-design-and-collaboration-generative-economy

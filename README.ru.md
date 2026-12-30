<div align="right"><sub><a href="./README.md">EN</a> · <strong>RU</strong></sub></div>

# Егор Балакин

**Инженер-робототехник**

Работаю в робототехнике — основная часть рабочего кода закрыта. В публичном GitHub собраны смежные проекты и вклады в open-source: **AI / MCP-инструменты, автоматизация редактуры научных текстов, научный ML, софт для носимых устройств и бэкенд**.

Мне важны практичность, воспроизводимость и понятная архитектура без лишней сложности.

Основной стек: `Python` · `PyTorch` · `NumPy` · `SciPy` · `Go` · `JavaScript` · `C#` · `C++` · `SQL` · `Docker`

---

## Избранные проекты

### academic-humanizer

**Двуязычный скилл и офлайн-тулкит для редактуры научных текстов (DOCX/OMML, LaTeX, Markdown).**  
`Python` · `python-docx` · `OMML` · `LaTeX` · `ModernBERT` · `Fact Lock`

Крупный вклад в [`GriGkos/academic-humanizer`](https://github.com/GriGkos/academic-humanizer) (форк: [`academic-humanizer-ru`](https://github.com/Nojatij/academic-humanizer-ru)):

- **[PR #1 — Merged](https://github.com/GriGkos/academic-humanizer/pull/1)** (`18 файлов`, `+1,791 / -608`): двуязычный RU/EN апгрейд для научных текстов и переписки, усиленный Fact Lock (сохранность формул, чисел, ссылок, таблиц и оговорок) и дефолты ModernBERT.
- **[PR #2 — Merged](https://github.com/GriGkos/academic-humanizer/pull/2)** (`15 файлов`, `+2,647 / -348`): `docx_patch`, поддержка локальных детекторов Binoculars/Lastde, строгий JSON-режим и усиление парсеров/Fact Lock.

[Открыть форк](https://github.com/Nojatij/academic-humanizer-ru) · [Основной репозиторий](https://github.com/GriGkos/academic-humanizer)

---

### anycubic-slicer-mcp

**MCP-сервер для слайсинга, инспекции и превью 3D-печати в Anycubic Slicer Next.**  
`Python` · `MCP` · `3D Printing`

Форк [`EmreTekir/anycubic-slicer-mcp`](https://github.com/EmreTekir/anycubic-slicer-mcp) с открытым патчем совместимости:

- **[PR #2 — Open](https://github.com/EmreTekir/anycubic-slicer-mcp/pull/2)** (`2 файла`, `+24 / -14`): поддержка `mcp 2.x` параллельно с `mcp 1.x`.

[Открыть форк](https://github.com/Nojatij/anycubic-slicer-mcp) · [Посмотреть PR](https://github.com/EmreTekir/anycubic-slicer-mcp/pull/2)

---

### data_driven_project

**Идентификация уравнений и прогноз динамики на датасетах 1D PDEBench.**  
`Python` · `PyTorch` · `HDF5` · `DMD` · `PDE-FIND / SINDy` · `FNO`

Воспроизводимый ноутбук, сравнивающий классические, разреженные и нейросетевые методы на PDEBench (`1D Burgers`, `nu = 0.01`; `1D Advection`, `beta = 0.4`):

- автоматически подгружает HDF5-данные с DaRUS и работает на обычном CPU (при наличии GPU использует CUDA)
- сравнивает **DMD**, **PDE-FIND / SINDy** и компактный **FNO-бейзлайн** со спектральными свёртками
- считает RMSE, nRMSE, MAE, стабилизированный MAPE, граничную ошибку, ошибку закона сохранения и ошибки по частотам Фурье (low / mid / high)
- экспортирует таблицы метрик, найденные коэффициенты уравнений и графики ошибок

[Открыть проект](https://github.com/Nojatij/data_driven_project)

---

### res_sim_project

**Геостатистика и кригинг для задач моделирования пластов.**  
`Python` · `PyKrige` · `SciPy` · `pandas` · `NumPy`

- автономный Jupyter-пакет для публичного кейса **UNISIM-I-M**, данных **COSTA** и сгенерированного бенчмарка в стиле **SPE10**
- выгрузка графиков и CSV-результатов прямо из папки проекта

[Открыть проект](https://github.com/Nojatij/res_sim_project)

---

### WatchdripService

**Фоновый сервис синхронизации данных глюкозы и виджет для часов на ZeppOS 3+.**  
`JavaScript` · `ZeppOS 3+` · `Background Service` · `Widgets`

- получает данные в фоне без задержек и лишнего расхода батареи
- включает карточку быстрого доступа и виджет статуса на часах
- при остановке сервиса циферблаты автоматически откатываются на прежнюю схему синхронизации

[Открыть проект](https://github.com/Nojatij/WatchdripService)

---

### user-segmentation-service

**REST-сервис сегментации пользователей на Go в Docker Compose.**  
`Go 1.21` · `Gin` · `GORM` · `PostgreSQL` · `Docker Compose` · `Testify`

- разделение на `api`, `handlers`, `db` и `models`
- инициализация схемы PostgreSQL, автотесты и запуск одной командой через Docker Compose

[Открыть проект](https://github.com/Nojatij/user-segmentation-service)

---

## Другие публичные работы

- **[`orange-pi-backup`](https://github.com/Nojatij/orange-pi-backup)** — описание и политика конфиденциальности для личной утилиты зашифрованных бэкапов Orange Pi в Google Drive с проверкой загрузки перед удалением старой копии.
- **[`Mindbox`](https://github.com/Nojatij/Mindbox)** — библиотека вычисления площадей на C# с юнит-тестами + задача на MS SQL.
- **[`mvideo_etl`](https://github.com/Nojatij/mvideo_etl)** — аналитические SQL-запросы.
- **[`tree_node`](https://github.com/Nojatij/tree_node)** — бинарное дерево на C++ (печать, поэтажный обход, копирование, удаление дубликатов и узлов, высота).
- **[`ml_courses`](https://github.com/Nojatij/ml_courses)**, **[`klient_server`](https://github.com/Nojatij/klient_server)**, **[`progs_python`](https://github.com/Nojatij/progs_python)** — учебные репозитории.

---

## Стек

**Робототехника и ML**  
`PyTorch` · `NumPy` · `SciPy` · `pandas` · `PyKrige` · `HDF5` · `Jupyter` · `Matplotlib`

**AI-инструменты и автоматизация**  
`Model Context Protocol (MCP)` · `GitHub Actions` · `python-docx / OMML` · `LaTeX`

**Бэкенд, системы и embedded**  
`Python` · `Go` · `Gin` · `GORM` · `PostgreSQL` · `Docker` · `JavaScript` · `ZeppOS 3+` · `C#` · `C++` · `SQL`

---

## Сыграть в «Четыре в ряд»

Можно бросить фишку против бота прямо отсюда: клик по любой кнопке колонки откроет предзаполненный Issue — отправь его, и GitHub Actions обновит доску примерно за 15 секунд.

<!-- GAME:START -->
<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-board-ru-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-board-ru-light.svg" /><img alt="Gantry-4 Connect Four Board" src="./assets/c4-board-ru-light.svg" width="100%" /></picture>

<p align="center">
  <a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A0&body=Drop+disc+in+column+1"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-0-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-0-light.svg" /><img alt="Drop column 1" src="./assets/c4-col-0-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A1&body=Drop+disc+in+column+2"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-1-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-1-light.svg" /><img alt="Drop column 2" src="./assets/c4-col-1-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A2&body=Drop+disc+in+column+3"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-2-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-2-light.svg" /><img alt="Drop column 3" src="./assets/c4-col-2-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A3&body=Drop+disc+in+column+4"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-3-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-3-light.svg" /><img alt="Drop column 4" src="./assets/c4-col-3-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A4&body=Drop+disc+in+column+5"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-4-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-4-light.svg" /><img alt="Drop column 5" src="./assets/c4-col-4-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A5&body=Drop+disc+in+column+6"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-5-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-5-light.svg" /><img alt="Drop column 6" src="./assets/c4-col-5-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A6&body=Drop+disc+in+column+7"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-6-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-6-light.svg" /><img alt="Drop column 7" src="./assets/c4-col-6-light.svg" width="78" height="34" /></picture></a>&nbsp;&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Areset&body=Reset+Gantry-4+board"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-reset-ru-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-reset-ru-light.svg" /><img alt="Reset" src="./assets/c4-reset-ru-light.svg" width="98" height="34" /></picture></a>
</p>
<!-- GAME:END -->

<div align="right"><sub><strong>EN</strong> · <a href="./README.ru.md">RU</a></sub></div>

# Egor Balakin

**Robotics Engineer**

I work in robotics, where most of my production code stays private. My public GitHub collects the adjacent things I build and contribute to: **AI / MCP tooling, academic writing automation, scientific ML, wearables software, and backend services**.

I care about practical engineering, reproducible experiments, and keeping systems transparent and testable rather than chasing unnecessary complexity.

Main stack: `Python` · `PyTorch` · `NumPy` · `SciPy` · `Go` · `JavaScript` · `C#` · `C++` · `SQL` · `Docker`

---

## Selected projects

### academic-humanizer

**Bilingual RU/EN academic editing skill and offline toolkit (DOCX/OMML, LaTeX, Markdown).**  
`Python` · `python-docx` · `OMML` · `LaTeX` · `ModernBERT` · `Fact Lock`

Major upstream contributions to [`GriGkos/academic-humanizer`](https://github.com/GriGkos/academic-humanizer) (also mirrored in my fork [`academic-humanizer-ru`](https://github.com/Nojatij/academic-humanizer-ru)):

- **[PR #1 — Merged](https://github.com/GriGkos/academic-humanizer/pull/1)** (`18 files`, `+1,791 / -608`): bilingual RU/EN academic and correspondence upgrade, hardened Fact Lock (strict preservation of numbers, formulas, citations, tables, and qualifiers), and ModernBERT defaults.
- **[PR #2 — Merged](https://github.com/GriGkos/academic-humanizer/pull/2)** (`15 files`, `+2,647 / -348`): `docx_patch` workflow, Binoculars/Lastde local detector support, strict JSON output mode, and parser/Fact Lock hardening.

Focus: making automated editing safe for technical and mathematical documents where losing a single formula, unit, or citation ruins the paper.

[Open fork](https://github.com/Nojatij/academic-humanizer-ru) · [Upstream repo](https://github.com/GriGkos/academic-humanizer)

---

### anycubic-slicer-mcp

**MCP server that lets AI agents slice, inspect, and preview 3D prints in Anycubic Slicer Next.**  
`Python` · `MCP` · `3D Printing`

Maintained fork of [`EmreTekir/anycubic-slicer-mcp`](https://github.com/EmreTekir/anycubic-slicer-mcp) with an open upstream compatibility fix:

- **[PR #2 — Open](https://github.com/EmreTekir/anycubic-slicer-mcp/pull/2)** (`2 files`, `+24 / -14`): support `mcp 2.x` alongside `mcp 1.x` so the server works cleanly across current SDK versions without breaking older environments.

[Open fork](https://github.com/Nojatij/anycubic-slicer-mcp) · [View PR](https://github.com/EmreTekir/anycubic-slicer-mcp/pull/2)

---

### data_driven_project

**PDE identification and dynamics forecasting on 1D PDEBench datasets.**  
`Python` · `PyTorch` · `HDF5` · `DMD` · `PDE-FIND / SINDy` · `FNO`

End-to-end local notebook workflow comparing classical, sparse, and neural approaches on PDEBench (`1D Burgers`, `nu = 0.01`; `1D Advection`, `beta = 0.4`):

- reads HDF5 datasets from DaRUS and runs on a regular CPU (uses CUDA automatically if available)
- compares **Dynamic Mode Decomposition (DMD)**, **PDE-FIND / SINDy** sparse equation discovery, and a compact **FNO-style neural baseline** with spectral convolutions
- evaluates accuracy and runtime across RMSE, nRMSE, MAE, stabilized MAPE, boundary error, conservation error, and low/mid/high Fourier frequency bands
- exports metric tables, discovered PDE coefficient tables, error-over-time curves, and summary reports

[Open project](https://github.com/Nojatij/data_driven_project)

---

### res_sim_project

**Standalone reservoir geostatistics and kriging package across public and synthetic cases.**  
`Python` · `PyKrige` · `SciPy` · `pandas` · `NumPy`

- self-contained Jupyter pipeline covering the public **UNISIM-I-M** dataset, **COSTA** production data, and a generated **SPE10-style** benchmark
- exports comparison figures and CSV outputs directly from the bundled workbook package

[Open project](https://github.com/Nojatij/res_sim_project)

---

### WatchdripService

**Background glucose-sync service and watch widget for ZeppOS 3+ wearables.**  
`JavaScript` · `ZeppOS 3+` · `Background Service` · `Widgets`

- receives BG readings immediately as they arrive from mobile in the background, reducing sync interruptions and battery overhead
- includes a watch shortcut card and widget for glanceable status and glucose readings
- falls back gracefully to the previous sync system if the background service stops

[Open project](https://github.com/Nojatij/WatchdripService)

---

### user-segmentation-service

**Containerized Go REST API for managing user segments.**  
`Go 1.21` · `Gin` · `GORM` · `PostgreSQL` · `Docker Compose` · `Testify`

- clean separation between `api`, `handlers`, `db`, and `models`
- PostgreSQL schema initialization, automated API tests, and single-command Docker Compose setup

[Open project](https://github.com/Nojatij/user-segmentation-service)

---

## Other public work

- **[`orange-pi-backup`](https://github.com/Nojatij/orange-pi-backup)** — documentation, privacy policy, and terms pages for a personal utility that creates encrypted backups of an Orange Pi and verifies uploads to Google Drive before rotating old archives.
- **[`Mindbox`](https://github.com/Nojatij/Mindbox)** — C# geometry library with unit tests + MS SQL task.
- **[`mvideo_etl`](https://github.com/Nojatij/mvideo_etl)** — analytical SQL solutions.
- **[`tree_node`](https://github.com/Nojatij/tree_node)** — C++ binary tree implementation (printing, layer traversal, copy, duplicate removal, deletion, height).
- **[`ml_courses`](https://github.com/Nojatij/ml_courses)**, **[`klient_server`](https://github.com/Nojatij/klient_server)**, **[`progs_python`](https://github.com/Nojatij/progs_python)** — earlier coursework and practice repositories.

---

## Stack

**Robotics & ML**  
`PyTorch` · `NumPy` · `SciPy` · `pandas` · `PyKrige` · `HDF5` · `Jupyter` · `Matplotlib`

**AI Tooling & Automation**  
`Model Context Protocol (MCP)` · `GitHub Actions` · `python-docx / OMML` · `LaTeX`

**Backend, Systems & Embedded**  
`Python` · `Go` · `Gin` · `GORM` · `PostgreSQL` · `Docker` · `JavaScript` · `ZeppOS 3+` · `C#` · `C++` · `SQL`

---

## Play Connect Four

If you're passing through, drop a disc against the bot right here. Clicking any column button opens a pre-filled GitHub Issue — submit it and GitHub Actions updates the board in about 15 seconds.

<!-- GAME:START -->
<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-board-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-board-light.svg" /><img alt="Gantry-4 Connect Four Board" src="./assets/c4-board-light.svg" width="100%" /></picture>

<p align="center">
  <a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A0&body=Drop+disc+in+column+1"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-0-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-0-light.svg" /><img alt="Drop column 1" src="./assets/c4-col-0-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A1&body=Drop+disc+in+column+2"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-1-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-1-light.svg" /><img alt="Drop column 2" src="./assets/c4-col-1-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A2&body=Drop+disc+in+column+3"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-2-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-2-light.svg" /><img alt="Drop column 3" src="./assets/c4-col-2-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A3&body=Drop+disc+in+column+4"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-3-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-3-light.svg" /><img alt="Drop column 4" src="./assets/c4-col-3-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A4&body=Drop+disc+in+column+5"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-4-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-4-light.svg" /><img alt="Drop column 5" src="./assets/c4-col-4-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A5&body=Drop+disc+in+column+6"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-5-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-5-light.svg" /><img alt="Drop column 6" src="./assets/c4-col-5-light.svg" width="78" height="34" /></picture></a>&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Acol%3A6&body=Drop+disc+in+column+7"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-6-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-6-light.svg" /><img alt="Drop column 7" src="./assets/c4-col-6-light.svg" width="78" height="34" /></picture></a>&nbsp;&nbsp;<a href="https://github.com/Nojatij/Nojatij/issues/new?title=c4%3Areset&body=Reset+Gantry-4+board"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-reset-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-reset-light.svg" /><img alt="Reset" src="./assets/c4-reset-light.svg" width="98" height="34" /></picture></a>
</p>
<!-- GAME:END -->

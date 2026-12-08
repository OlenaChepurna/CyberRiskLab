# CyberRiskLab: adaptive scheduling of vulnerability remediation (CISA KEV)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24965433.svg)](https://doi.org/10.5281/zenodo.24965433)

Version 1.0.0. Research software and reproducibility package accompanying a manuscript in preparation by Olena Chepurna, Serhii Kukharenko and Mariia Rohovska (National University "Odesa Law Academy"). The reference to the article will be added after its publication.

Software DOI: [10.5281/zenodo.24965433](https://doi.org/10.5281/zenodo.24965433)

[English](#english) | [Українська](#українська)

---

## English

### What it does

CyberRiskLab replays the real version history of the CISA Known Exploited Vulnerabilities (KEV) catalogue (additions, due-date changes, removals) day by day and compares four remediation scheduling policies under identical resource limits:

- **FIFO**: tasks in order of arrival;
- **EDF**: earliest due date first;
- **Adaptive EDF**: EDF with a quantile-based reserve rule that keeps part of the weekly reserve for arrivals forecast by the empirical quantile of past weeks and releases it when urgent tasks exceed base capacity;
- **Rolling optimization**: exact lexicographic optimization of the current week, solved as an integer minimum-cost flow (successive shortest paths); only the current day's decision is executed.

Metrics: tasks overdue at least once (M), overdue task-days (T), cumulative exposure in vulnerability-days (E), reserve used (Z), completed tasks (C) and remaining backlog (B). The program runs offline and uses only the Python standard library. It is not a vulnerability scanner.

### Quick start: reproduce everything

Requires Python 3.10+ and the standard library; no Internet access is needed. Clone the repository (or download it as ZIP and extract it to a writable directory) and run from its root:

```
python run_all.py
```

This reconstructs all 1843 catalogue events from the 340 original KEV snapshots and verifies their SHA-256 checksums, runs the unit tests, repeats the 112 main experiment runs and the 120 resource-sensitivity runs, the 3737 exhaustive optimizer checks, the temporal-prefix and forecast checks, and compares every regenerated output with the frozen reference files. It works in a temporary directory and does not overwrite the archived data. Expected last line: `All reference outputs match; 3737 optimizer checks PASS.` The authors' log is in `verification.log`.

### Table-level checks

From `stage04/CyberRiskLab`:

| Command | What it reproduces |
|---|---|
| `python -m unittest -v test_core` | unit tests (exactness on synthetic cases, invariants, export) |
| `python verification/reproduce_results.py` | Table 1 (weekly arrivals), Table 2 (main scenario), Table 3 (quantile level), the 112 main runs and the 120-run reserve scan with invariant checks; CSV files in `verification/output/` |
| `python verification/verify_optimizer_bruteforce.py` | exhaustive enumeration for all 3737 optimizer calls with 1-4 queued tasks in the reserve scan; expected `Failures: 0` |
| `python verification/verify_causality.py` | deleting all events after 2026-06-28 leaves every earlier decision of all four policies unchanged |
| `python verification/forecast_coverage.py` | coverage of the 0.9-quantile forecast in 2026 (233/282) and mean quantile loss (0.5560) |

Periods: calibration 2025-02-03 to 2025-12-28 and control 2026-01-05 to 2026-11-29 (47 full weeks each). Main scenario: b = 1, K = 3, r_max = 2, gamma = 0.9. The queue is empty at the start of each period.

### Graphical application

Run from source with Tkinter: `python stage04/CyberRiskLab/app.py` (interface in Ukrainian; tabs: Data, Experiment, Results with CSV/JSON/SVG export and a reproducibility manifest, Help).

Windows 10/11 x64 installer: download `CyberRiskLab_Windows_Setup.zip` from the [Releases](../../releases) page, extract it, run `Install-CyberRiskLab.cmd`, then start CyberRiskLab from the desktop shortcut. If no suitable Python with Tkinter is found, the bundled official Python 3.13 installer is used after checking its SHA-256 hash and Authenticode signature; installation is per user and does not change PATH. The installer and GUI have been tested by the author on Windows x64; ARM64 and 32-bit Windows are not tested. The same installer scripts are in `stage04/` for use with a separately downloaded Python.

### Contents

- `data`: original CISA snapshots (`KEV_original_csv_snapshots.tar.gz`, one CSV per Git commit), SHA-256 manifest, CC0 license and provenance.
- `stage03`: event data, original Git-based reconstruction script, manifest, model and protocol.
- `stage04/CyberRiskLab`: computational core, GUI source, unit tests, input CSV and table-level verification scripts; `stage04/Install-CyberRiskLab.*`: Windows installer scripts.
- `stage05`: experiment protocol, scripts, frozen summaries, daily output, invariant checks.
- `stage06`: resource frontier, exhaustive checks, exact reserve comparisons, temporal-prefix tests, forecast validation and graph.
- `stage08`: figure scripts and images.
- `SHA256SUMS.txt`: checksums of all files.

### Interpretation

Real catalogue events are observations; resources and completion decisions are modeled. A task represents a conditional unit of work, not measured remediation hours. Results do not measure actual attacks, enterprise losses or patch installation. The 3737 small-state comparisons test the optimizer's first decision against exhaustive enumeration, not global online optimality. The prefix test removes later arrivals in memory and checks decisions before the cutoff; it is not a comprehensive proof of causality. Evaluation on a later segment of the same catalogue is not external validation.

### Licensing

- Source code of CyberRiskLab (all `.py`, `.cmd` and `.ps1` files): MIT License, Copyright (c) 2026 Olena Chepurna. See `LICENSE`.
- Original CISA KEV data in `data/` and data derived from it: CC0 1.0 (see `data/README.md` and `data/LICENSE-CC0-1.0.txt`). CISA and DHS do not endorse this work.
- The Python installer included in the release ZIP is distributed under the Python Software Foundation License.
- Co-authorship of the scientific article is separate from the copyright in the software.

### How to cite

Use the metadata in `CITATION.cff` (GitHub shows a "Cite this repository" button) or the Zenodo record: Chepurna, O. (2026). *CyberRiskLab* (Version 1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24965433

---

## Українська

CyberRiskLab відтворює реальну історію версій каталогу CISA KEV (додавання, зміни строків, вилучення) по добах і порівнює чотири стратегії планування усунення вразливостей за однакових ресурсних обмежень: FIFO, EDF, адаптивну EDF із квантильним резервуванням і планування на рухомому горизонті (точна лексикографічна оптимізація поточного тижня як цілочисловий потік мінімальної вартості).

**Повне відтворення:** у корені репозиторію виконайте `python run_all.py` (Python 3.10+, без мережі). Скрипт відновлює 1843 події з 340 оригінальних знімків каталогу, повторює всі серії запусків і перевірки та звіряє результати з еталонними файлами за SHA-256.

**Перевірка окремих таблиць статті:** команди наведено в таблиці англійського розділу (виконуються в папці `stage04/CyberRiskLab`).

**Застосунок:** `python stage04/CyberRiskLab/app.py` або інсталятор для Windows (`CyberRiskLab_Windows_Setup.zip` на сторінці Releases). Інсталятор та інтерфейс перевірено автором на Windows x64.

Ресурсні параметри є сценарними, кожен CVE відповідає одній умовній операції. Результати описують модельне планування на реальному потоці подій, а не фактичні виправлення чи збитки.

**Ліцензія:** код – MIT, Copyright (c) 2026 Olena Chepurna; дані KEV – CC0 1.0. Співавторство наукової статті не тотожне авторському праву на програму.

# BOF Control Suite — Converter Console (desktop)

A full desktop application for basic-oxygen-converter control, built on the same
validated engine (`bof_control_model`) as the web console and the Python package.
This is the offline, installable form intended for a **pulpit / control-room PC**:
it needs no browser, no server and no internet.

The desktop console is a faithful port of the reference web console — the same
control-room colour system, the same nine live read-outs, the same six
engineering figures, the same dry-blow detector — with **one global transport**
in the header that drives *every* screen in lock-step: press play once and the
synoptic, the KPIs, all six charts, the live-trend strip and the dry-blow gauge
advance together, exactly as they do in the single-page web app.

## The screens

- **Overview** — a live converter cross-section (lance height, oxygen jet, the
  slag foaming when healthy and collapsing to a crust when it goes dry), the nine
  tabular read-outs (carbon, silicon, decarb rate, FeO, basicity, slag weight,
  PCR, relative PCR, waste-gas), the operator advisory and the live-trend strip.
- **Charge (static model)** — solves the charge before the heat: oxygen, lime,
  calcined dolomite, steel, slag, turndown temperature and Mn/P/S, each shown
  against the actual reference heat, with a charge-balance bar. **Set blow
  target** hands the oxygen setpoint to every dynamic chart.
- **Charts** — the six figures against oxygen blown: PCR / Rel-PCR / gas / lance,
  dO_slag/dt & dC/dt with FeO, slag composition & weight, basicity, bath carbon &
  silicon, and the raw measured gas. A cursor follows playback across all six.
- **Dry blow** — one composite 0–100 risk score from five waste-gas signals, on a
  gauge with the WATCH/RISK bands, the five signals broken out, and a trajectory
  chart with the thresholds, the shaded predicted window and the advised
  lance-raise moment.
- **Model** — every balance constant, initial slag/bath value and detector
  threshold, each annotated with its source-workbook cell (BX6, BI2, …).
  **Apply & recompute** re-runs the whole heat; **Restore defaults** returns to
  the validated workbook values.
- **Data** — loads a measured heat (the CSV the data-collection template exports),
  previews the computed table around the cursor, and exports the full audit trail.
- **Help** — the complete documentation: model theory, every equation, the
  spreadsheet cell map / formula index, and a per-tab interface guide.
- **Validation** — reproduces reference heat B289502 through both models live and
  reports a pass/fail self-test of known-good checkpoints.

## Transport

The header carries the whole heat like a recorder, driving one shared position:

- **Space** play / pause · **→ / ←** step one second · **Home** reset
- speed selector 20× → Max real time
- a status pill (Stable / Watch / Risk + blow phase), an elapsed-time / cumulative
  oxygen clock, and — once a charge target is set — the setpoint beside it.

## Requirements

- Python 3.9 or newer
- Tkinter (bundled with most Python installers; on Debian/Ubuntu:
  `sudo apt-get install python3-tk`)
- The packages in `requirements.txt` (numpy, pandas, matplotlib, pillow; openpyxl only if
  you load `.xlsx` heats)

## Install & run

```bash
pip install -r requirements.txt
python run.py
```

The app opens on the Overview tab with the reference heat B289502 already loaded,
so playback works immediately. On Windows, `run.bat`; on macOS/Linux, `run.sh`.

## Layout

```
BOF_Control_Suite_Desktop/
  run.py / run.sh / run.bat     launchers  (python run.py)
  requirements.txt
  README.md
  bof_control_model/            the validated engine (reused unchanged)
    static.py                   charge calculation
    dynamic.py                  blow reconstruction
    detector.py                 dry-blow risk
    dataio.py                   CSV / workbook loaders, result export
    plots.py                    figure helpers
    cli.py, __main__.py         command-line entry points
  bof_gui/                      the desktop application
    app.py                      window, header transport, nav rail, wiring
    controller.py               the single global playback controller
    engine_bridge.py            heat state + recompute, static charge wrapper
    theme.py                    control-room colour system & styling
    widgets.py                  cards, KPIs, advisory, signal meters, fields
    charts.py                   embedded matplotlib charts with a blitted cursor
    synoptic.py                 converter cross-section + risk gauge (canvas)
    panel_overview.py           synoptic + KPIs + advisory + live-trend strip
    panel_charge.py             charge calculator + blow-target handoff
    panel_charts.py             the six engineering figures
    panel_dry.py                dry-blow gauge + signals + trajectory
    panel_model.py              model parameters + detector thresholds
    panel_data.py               heat table / load / export
    panel_help.py               in-app documentation (theory + formula index)
    panel_validation.py         live model self-test
  data/heat_B289502.csv         bundled reference heat (also embedded in engine)
  tests/                        engine + GUI-logic checks
```

## Data format

CSV: a header row and one row per second. Column names are matched flexibly —
`proc, LO2flow, waste_O2, waste_H2, waste_CO, waste_CO2, waste_flow,
lance_height`. This is exactly what the plant **data-collection template**
exports, so a filled template drops straight in.

## Tests

```bash
PYTHONPATH=. python tests/test_static.py
PYTHONPATH=. python tests/test_dynamic.py
PYTHONPATH=. python tests/test_gui_logic.py
```

## What is proven

The validation shows the **models are correct** — the engine reproduces a real
heat and the two models agree independently (basicity 3.94 ≡ 3.93). That is
validated physics, not a measured saving on a particular shop. Quantifying the
benefit on a given plant is what the Phase-0 trial does, by replaying that
plant's own heats.

---
Extractmet Private Limited · Centre for Pyrometallurgy, IIT Madras

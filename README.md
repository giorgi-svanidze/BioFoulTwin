<p align="center">
  <img src="assets/logo.svg" width="90" alt="BioFoulTwin">
</p>

# BioFoulTwin

[![License: MIT](https://img.shields.io/badge/License-MIT-teal.svg)](LICENSE)

[![Live Demo](https://img.shields.io/badge/Live_Demo-BioFoulTwin-0D9488?style=for-the-badge)](https://biofoultwin.streamlit.app/)

[![Tests](https://github.com/giorgi-svanidze/BioFoulTwin/actions/workflows/tests.yml/badge.svg)](https://github.com/giorgi-svanidze/BioFoulTwin/actions)


A computational exploration of membrane biofouling,
early-warning detection, and cleaning optimization
in reverse osmosis systems.


## Application preview

<table>
  <tr>
    <td align="center">
      <strong>Project Home</strong><br>
      <img src="assets/screenshots/home.png" width="100%">
    </td>
    <td align="center">
      <strong>Fleet Monitoring</strong><br>
      <img src="assets/screenshots/fleet.png" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">
      <strong>Predictive Twin</strong><br>
      <img src="assets/screenshots/forecast.png" width="100%">
    </td>
    <td align="center">
      <strong>Cleaning Optimization</strong><br>
      <img src="assets/screenshots/optimizer.png" width="100%">
    </td>
  </tr>
</table>

[Explore the interactive application](https://biofoultwin.streamlit.app/)

## Why I built this

During my undergraduate research at the Singapore
Centre for Environmental Life Sciences Engineering
(SCELSE), I studied bacterial attachment to surfaces
and how surface chemistry influences early biofilm
formation.

That experience made me interested in what happens
when microbial attachment becomes an engineering
problem. Reverse osmosis membranes seemed like an
interesting system to explore because biofilm
accumulation can affect water production, hydraulic
resistance, and operating costs.

I started BioFoulTwin as an independent project to
connect my interests in microbiology, chemical
engineering, process control, and computational
modeling.

The main question I wanted to explore was:

Can we use ordinary membrane performance measurements
to detect fouling earlier, predict deterioration,
and make better-informed cleaning decisions?

## What BioFoulTwin does

The project combines several computational models
into an interactive Streamlit application.

- Simulates biofilm growth using differential equations.
- Connects biomass accumulation to membrane flux
  and feed-channel pressure drop.
- Generates synthetic operating data for a fleet
  of 20 reverse osmosis units.
- Detects performance deterioration using CUSUM
  statistical process control.
- Compares statistical detection with Isolation Forest.
- Estimates future membrane performance using
  mechanistic and adaptive forecasting models.
- Simulates membrane cleaning and biofilm regrowth.
- Compares cleaning strategies based on water
  production, downtime, and cleaning costs.

Everything is accessible through an interactive
dashboard, so the models can be explored without
directly editing Python code.

## What I found

One of the most interesting parts of this project
was discovering where the models failed.

The initial statistical detector performed well
under simplified operating conditions. However,
when I introduced mineral scaling, channel blockage,
and correlated sensor drift, it became difficult
to distinguish these mechanisms from biofouling.

Adding machine learning did not solve this problem.
Isolation Forest was effective at detecting abnormal
behavior, but identifying the underlying physical
cause remained difficult.

This highlighted an important distinction between
detecting an operational problem and understanding
what caused it.

### Selected results

| Experiment | Result |
|---|---|
| Synthetic RO fleet | 20 units, 3,600 operating records |
| Calibrated CUSUM | 10-day median warning lead time |
| Ordinary-condition false alarms | Reduced from 30% to 1.33% |
| Advanced diagnostic stress test | 40.24% precision, 100% recall |
| Adaptive forecast timing error | 3.58 days for matched threshold crossings |
| Adaptive threshold prediction recall | 54.29% |
| Cleaning policy configurations | 101 |
| Modeled economic loss reduction | 6.83% under default assumptions |

These results come from different synthetic experiments
and should be interpreted within their respective
testing conditions.

## Cleaning optimization

I also wanted to investigate whether earlier cleaning
necessarily leads to better economic outcomes.

Cleaning too frequently introduces chemical expenses,
labor costs, and production downtime. Waiting too
long reduces membrane performance.

Under the default simulated operating conditions,
the lowest-cost tested policy used a normalized
flux threshold of 96.4%.

Over 180 days, this policy produced approximately
892 additional cubic meters of water and reduced
modeled economic losses by $1,338 compared with
the conventional cleaning policy, without increasing
the number of cleaning events.

These are simulated outcomes based on illustrative
cost assumptions, not measured industrial savings.

## How the project fits together

```mermaid
flowchart TD
    A[Biofilm growth] --> B[Membrane performance]
    B --> C[Synthetic operating data]
    C --> D[Statistical monitoring]
    C --> E[Machine learning benchmark]
    C --> F[Predictive modeling]
    A --> G[Cleaning and regrowth]
    G --> H[Economic optimization]
    D --> I[Interactive dashboard]
    E --> I
    F --> I
    H --> I
```

## Running the project locally

The project was developed using Python 3.12.

```bash
git clone https://github.com/giorgi-svanidze/BioFoulTwin.git
cd BioFoulTwin

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt
python -m streamlit run app/streamlit_app.py
```

The application should open in your browser at
http://localhost:8501.

## Reproducing the experiments

The individual computational experiments can also
be run independently.

```bash
python -m src.synthetic_generator
python -m src.detector
python -m src.evaluation_data
python -m src.evaluate_detector
python -m src.diagnostics
python -m src.stress_test
python -m src.ml_detector
python -m src.evaluate_forecast
python -m src.evaluate_adaptive
python -m src.cip_model
python -m src.cost_model
```

## Testing

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

The repository includes regression tests covering
the biological model, membrane performance,
statistical detection, forecasting, cleaning
simulation, and economic calculations.

## Repository structure

```text
BioFoulTwin/
├── app/       Interactive Streamlit interface
├── src/       Scientific and computational models
├── data/      Synthetic datasets and experiment results
├── tests/     Automated regression tests
├── docs/      Scientific methodology
└── assets/    Project branding
```

## Limitations and future work

BioFoulTwin is a research-oriented prototype.

All operating data are synthetic, and the biological
and physical parameters have not been calibrated
against experimental membrane data.

The current models cannot reliably distinguish
biofouling from other fouling mechanisms using
flux and pressure measurements alone. Forecast
uncertainty, irreversible fouling, energy consumption,
and membrane degradation also require further work.

The economic optimizer assumes access to idealized
physical states. Its results therefore do not
establish savings attributable to early-warning
detection.

I would particularly like to explore validation
against experimental or industrial operating data
and investigate whether additional biological
and water chemistry measurements could improve
diagnostic specificity.

More details about the mathematical models,
assumptions, and references can be found in
[the methodology document](docs/METHODOLOGY.md).

## About me

I'm Giorgi Svanidze, an undergraduate student in
Chemical and Biomolecular Engineering at Case
Western Reserve University.

My research interests include microbial interactions
with materials, biological interfaces, and the
application of chemical engineering principles to
biological systems.

BioFoulTwin is an independent project through which
I'm exploring how these interests can translate
into practical computational engineering tools.

Feedback, suggestions, and discussions are welcome.

---

This project is intended for research, education,
and computational experimentation. It is not a
validated industrial monitoring or control system.

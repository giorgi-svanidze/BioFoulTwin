# Scientific Methodology

## Research objective

BioFoulTwin investigates whether simplified mechanistic
models, statistical process control and predictive
analytics can support reverse osmosis membrane
performance monitoring and cleaning policy evaluation.

## Biological model

Biofilm accumulation is represented by a dimensionless
logistic growth model with biomass decay.

Default illustrative parameters:

- Initial relative biomass: 0.001
- Specific growth coefficient: 0.25 per day
- Decay coefficient: 0.05 per day
- Growth-limiting biomass scale: 1.0

These parameters are not fitted to experimental data.

## Membrane performance

Normalized permeate flux is modeled using a simplified
resistance-in-series relationship.

Feed-channel pressure drop is represented using an
empirical linear relationship with relative biomass.

The pressure-drop relationship is a modeling assumption,
motivated by published observations of spacer biofouling.

Constant-pressure and constant-flux operation are
treated as alternative operating scenarios.

## Monitoring and diagnostics

The platform uses one-sided CUSUM detectors to identify
sustained deviations in normalized flux and relative
feed-channel pressure drop.

Cross-signal agreement identifies a fouling-consistent
anomaly, not a confirmed biological mechanism.

Isolation Forest is included as a comparative anomaly
detection benchmark.

## Conventional cleaning benchmarks

The model uses:

- Normalized permeate flux at or below 90% of baseline.
- Relative channel pressure drop at or above 115%.

These are simplified benchmarks informed by FilmTec
cleaning guidance. Full industrial normalization and
salt rejection criteria are not implemented.

## Predictive modeling

Two forecasting approaches are implemented:

1. Conditional biomass estimation and mechanistic growth.
2. Adaptive nonlinear least-squares estimation of an
   effective fouling-resistance state.

The second approach fits effective coefficients rather
than independently identifying biological parameters.

Forecasts use historical measurements only.

Neither approach currently provides calibrated prediction
intervals or reliable causal identification.

## Economic optimization

The objective minimizes direct CIP expenditure and the
economic value of lost water production.

Default illustrative assumptions:

- Membrane area: 1000 square meters
- Direct cleaning cost: USD 1500
- Water production value: USD 1.50 per cubic meter
- Cleaning downtime: 6 hours
- Biomass removal efficiency: 95%

The optimizer compares 101 policy configurations.

It uses idealized physical states, rather than noisy
detector outputs, for cleaning decisions.

## Evaluation limitations

- All operating data are synthetic.
- Parameter ranges are illustrative.
- Repeated forecasts from the same units are correlated.
- Synthetic test performance does not establish
  experimental or industrial validity.
- Several fouling mechanisms have overlapping signals.
- Forecast timing errors exclude missed crossings.
- Economic results exclude energy, irreversible fouling,
  membrane replacement and water quality effects.
- Daily benchmark screening does not guarantee
  continuous compliance between observations.

## References

1. Vrouwenvelder JS et al. (2009).
   Biofouling of spiral-wound nanofiltration and reverse
   osmosis membranes: A feed spacer problem.
   Water Research, 43(3), 583-594.
   https://doi.org/10.1016/j.watres.2008.11.019

2. Pressure drop increase by biofilm accumulation in
   spiral wound RO and NF membrane systems: role of
   substrate concentration, flow velocity, substrate
   load and flow direction.
   https://pubmed.ncbi.nlm.nih.gov/19437193/

3. DuPont Water Solutions.
   FilmTec RO/NF membrane cleaning procedures.
   https://www.dupont.com/content/dam/dupont/amer/us/en/water-solutions/public/documents/en/RO-NF-FilmTec-Cleaning-Procedures-Manual-Exc-45-D01696-en.pdf

## Intended use

BioFoulTwin is an independent computational engineering
research and educational prototype.

It is not a validated industrial process-control,
diagnostic or autonomous cleaning system.

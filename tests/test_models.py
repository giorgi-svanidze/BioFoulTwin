"""Scientific and numerical regression tests."""

import numpy as np
import pandas as pd
import pytest

from src.biofilm_model import simulate_biofilm
from src.membrane_model import membrane_performance
from src.synthetic_generator import generate_fleet
from src.detector import cusum
from src.diagnostics import diagnose
from src.digital_twin import forecast_unit
from src.adaptive_twin import adaptive_forecast
from src.cip_model import simulate_cleaning
from src.cost_model import calculate_cost, optimize_cleaning


def test_biofilm_initial_condition():

    time, biomass = simulate_biofilm()

    assert time[0] == 0
    assert biomass[0] == pytest.approx(0.001)


def test_biofilm_equilibrium():

    _, biomass = simulate_biofilm()

    expected = 1.0 * (1 - 0.05 / 0.25)

    assert biomass[-1] == pytest.approx(
        expected, abs=1e-5
    )


def test_biofilm_nonnegative():

    _, biomass = simulate_biofilm()

    assert np.all(biomass >= 0)


def test_clean_membrane():

    result = membrane_performance([0])

    assert result["normalized_flux"].iloc[0] == 1
    assert result["flux_lmh"].iloc[0] == 20
    assert result["required_tmp_bar"].iloc[0] == 12
    assert result["channel_dp_bar"].iloc[0] == 0.5


def test_membrane_deterioration():

    result = membrane_performance(
        [0, 0.2, 0.4, 0.8]
    )

    assert np.all(
        np.diff(result["normalized_flux"]) < 0
    )

    assert np.all(
        np.diff(result["channel_dp_bar"]) > 0
    )

    assert np.all(
        np.diff(result["required_tmp_bar"]) > 0
    )


def test_fleet_dimensions():

    fleet = generate_fleet(
        n_units=3, days=30
    )

    assert len(fleet) == 90
    assert fleet["unit_id"].nunique() == 3


def test_fleet_reproducibility():

    first = generate_fleet(
        n_units=2, days=30, seed=42
    )

    second = generate_fleet(
        n_units=2, days=30, seed=42
    )

    pd.testing.assert_frame_equal(
        first, second
    )


def test_cusum_stable_signal():

    scores = cusum(
        np.ones(100),
        k=0.01,
        direction="down"
    )

    assert np.all(scores == 0)


def test_cusum_detects_decline():

    scores = cusum(
        np.full(30, 0.95),
        k=0.01,
        direction="down"
    )

    assert scores[-1] > 0.10


def test_cusum_detects_pressure_rise():

    scores = cusum(
        np.full(30, 1.10),
        k=0.01,
        direction="up"
    )

    assert scores[-1] > 0.20


def test_single_sensor_drift():

    data = pd.DataFrame({
        "unit_id": ["RO-01"] * 100,
        "day": np.arange(100),
        "normalized_flux": np.linspace(
            1.0, 0.8, 100
        ),
        "relative_channel_dp": np.ones(100)
    })

    result = diagnose(data)

    assert result["cusum_alert"].any()

    assert not result[
        "suspected_biofouling"
    ].any()


@pytest.mark.parametrize(
    "forecast_function",
    [forecast_unit, adaptive_forecast]
)
def test_forecast_no_future_leakage(
    forecast_function
):

    fleet = generate_fleet(
        n_units=1, days=60
    )

    _, original, _ = forecast_function(
        fleet, 20, 30
    )

    modified = fleet.copy()

    modified.loc[
        modified["day"] > 20,
        "normalized_flux"
    ] = 0.5

    modified.loc[
        modified["day"] > 20,
        "relative_channel_dp"
    ] = 3.0

    _, repeated, _ = forecast_function(
        modified, 20, 30
    )

    pd.testing.assert_frame_equal(
        original, repeated
    )


def test_cleaning_removes_biomass():

    result = simulate_cleaning(
        policy="fixed",
        cleaning_efficiency=0.95
    )

    events = result[result["cip_event"]]

    assert len(events) > 0

    np.testing.assert_allclose(
        events["biofilm_load"],
        0.05 * events["pre_cip_biomass"]
    )


def test_cleaning_downtime():

    result = simulate_cleaning(
        policy="fixed",
        downtime_hours=6
    )

    assert np.all(
        result.loc[
            result["cip_event"],
            "operating_hours"
        ] == 18
    )


def test_economic_accounting():

    result = simulate_cleaning()

    costs = calculate_cost(result)

    assert costs["total_cost_usd"] == pytest.approx(
        costs["cleaning_cost_usd"]
        + costs["production_loss_usd"]
    )

    assert costs["lost_production_m3"] >= 0


def test_optimizer_policy_count():

    result = optimize_cleaning()

    assert len(result) == 101

    assert result[
        "total_cost_usd"
    ].is_monotonic_increasing


def test_optimizer_baseline():

    result = optimize_cleaning()

    baseline = result.loc[
        result["policy"] == "conventional"
    ].iloc[0]

    assert baseline[
        "savings_vs_conventional"
    ] == pytest.approx(0)


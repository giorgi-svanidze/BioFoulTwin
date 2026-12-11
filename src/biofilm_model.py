"""Biofilm growth model for BioFoulTwin.

Version 0.1: illustrative logistic growth with biomass decay.
Parameters are not yet calibrated against experimental RO data.
"""

import numpy as np
from scipy.integrate import solve_ivp


def biofilm_ode(t, X, mu, X_max, b):
    """Calculate the rate of biofilm accumulation."""
    growth = mu * X * (1 - X / X_max)
    decay = b * X

    return growth - decay


def simulate_biofilm(
    days=180,
    X0=0.001,
    mu=0.25,
    X_max=1.0,
    b=0.05
):
    """Simulate relative biofilm biomass over time."""

    time = np.arange(0, days + 1, dtype=float)

    solution = solve_ivp(
        biofilm_ode,
        t_span=(0, days),
        y0=[X0],
        t_eval=time,
        args=(mu, X_max, b),
        rtol=1e-8,
        atol=1e-10
    )

    if not solution.success:
        raise RuntimeError(solution.message)

    return solution.t, solution.y[0]


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    time, biomass = simulate_biofilm()

    plt.figure(figsize=(10, 5))

    plt.plot(
        time,
        biomass,
        color="teal",
        linewidth=2.5,
        label="Simulated biofilm biomass"
    )

    plt.xlabel("Operating time (days)")
    plt.ylabel("Relative biofilm biomass")
    plt.title("BioFoulTwin | Biofilm Growth Simulation")
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        "data/biofilm_growth.png",
        dpi=200
    )

    print("Simulation completed successfully.")
    print(f"Initial biomass: {biomass[0]:.4f}")
    print(f"Final biomass: {biomass[-1]:.4f}")
    print("Plot saved to data/biofilm_growth.png")

    plt.show()

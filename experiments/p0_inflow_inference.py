"""Paired episode-level inference for the fixed-geometry P0 signal switch.

All inputs are the area-averaged, whole-pupil-piston-referenced squared OPD
errors (nm²) of the same independent episodes in the same order. The signed
contrast is the reduction when the auxiliary sensor responds to the signal.
"""

import numpy as np
from scipy.stats import t as student_t


ARMS = ("main", "blind", "visible")
LEADS_MS = (10, 50, 100, 250, 500)
REGIONS = ("whole", "physical", "valid")


def _risk_matrix(risks, cells):
    arrays = [np.asarray(risks[arm][lead][region], dtype=float)
              for arm in ARMS for lead, region in cells]
    if any(a.ndim != 1 or len(a) != len(arrays[0]) for a in arrays):
        raise ValueError("Risks must be aligned one-dimensional paired episode arrays")
    if len(arrays[0]) < 2:
        raise ValueError("At least two independent paired episodes are required")
    values = np.column_stack(arrays)
    if not np.all(np.isfinite(values)) or np.any(values < 0):
        raise ValueError("Every registered region must have finite nonnegative episode MSE")
    return values


def _bootstrap(values, differences, draws, seed):
    """Jointly resample whole episodes, retaining all cross-cell dependencies."""
    n, columns = values.shape
    cells = differences.shape[1]
    varies = np.any(differences != differences[0], axis=0)
    se = np.zeros(cells)
    se[varies] = differences[:, varies].std(axis=0, ddof=1) / np.sqrt(n)
    centered = differences[:, varies] - differences[:, varies].mean(axis=0)
    z = centered / (se[varies] * np.sqrt(n))
    # Counts are an efficient representation of the shared resampled indices.
    # Center/scale each difference before taking second moments in the bootstrap.
    stats = np.column_stack((values, z, z*z))
    prob = np.full(n, 1.0/n)
    rng = np.random.default_rng(seed)
    boot_mse = np.empty((draws, columns))
    max_abs_t = np.zeros(draws)
    n_vary = varies.sum()
    for first in range(0, draws, 64):
        stop = min(draws, first + 64)
        weights = rng.multinomial(n, prob, size=stop-first)
        means = (weights @ stats) / n
        boot_mse[first:stop] = means[:, :columns]
        if n_vary:
            z_mean = means[:, columns:columns+n_vary]
            z_mean_square = means[:, columns+n_vary:]
            sd = np.sqrt(np.maximum(z_mean_square - z_mean*z_mean, 0) * (n/(n-1)))
            deviation = np.abs(z_mean) * np.sqrt(n)
            with np.errstate(divide="ignore", invalid="ignore"):
                abs_t = deviation / sd
            abs_t[(sd == 0) & (deviation == 0)] = 0
            max_abs_t[first:stop] = abs_t.max(axis=1)
    critical = float(np.quantile(max_abs_t, .95, method="higher"))
    if not np.isfinite(critical):
        raise ValueError("Too many degenerate resamples for a finite simultaneous band")
    rmse_ci = np.sqrt(np.quantile(boot_mse, [.025, .975], axis=0))
    return rmse_ci, critical, se


def _gain_ratio(numerator, denominator, tcrit):
    """Pointwise paired Fieller interval, with a positive denominator requirement."""
    n = len(numerator)
    den = denominator.mean()
    var_den = denominator.var(ddof=1)/n
    if den <= tcrit*np.sqrt(var_den):
        return None
    ratio = numerator.mean()/den
    # Fieller inversion in terms of r = ratio + offset avoids cancellation
    # when the numerator and denominator are proportional (including zero).
    den_center = denominator-den
    residual = numerator - ratio*denominator
    residual -= residual.mean()
    cov = np.dot(residual, den_center) / (n*(n-1))
    var = np.dot(residual, residual) / (n*(n-1))
    a = den*den - tcrit*tcrit*var_den
    b = tcrit*tcrit*cov
    spread = np.sqrt(b*b + a*tcrit*tcrit*var)
    return {
        "fraction": float(ratio),
        "pointwise_ci95": [float(ratio+(-b-spread)/a), float(ratio+(-b+spread)/a)],
    }


def summarize(risks, *, draws=4000, seed=1304):
    """Summarize risks[arm][lead_ms][region] arrays, with episodes in paired order.

    Return the primary signed risk difference and paired RMSEs for all 15 cells.
    Percentages are stored as fractions. Ratios with an uncertain or negative
    denominator have the JSON value null. All confidence intervals are two-sided.
    """
    if draws < 100:
        raise ValueError("Use at least 100 joint episode bootstrap draws")
    cells = [(lead, region) for lead in LEADS_MS for region in REGIONS]
    values = _risk_matrix(risks, cells)
    n = values.shape[0]
    main, blind, visible = np.split(values, len(ARMS), axis=1)
    difference = blind - visible
    total = main - visible
    intervals, critical, se = _bootstrap(values, difference, draws, seed)
    tcrit = student_t.ppf(.975, n-1)
    means = values.mean(axis=0)
    delta = difference.mean(axis=0)
    data = {}
    for j, (lead, region) in enumerate(cells):
        arms = {}
        for a, name in enumerate(ARMS):
            col = a*len(cells)+j
            arms[name] = {
                "mse_nm2": float(means[col]),
                "rmse_nm": float(np.sqrt(means[col])),
                "rmse_pointwise_ci95_nm": intervals[:, col].tolist(),
            }
        total_mean = float(total[:,j].mean())
        total_radius = float(tcrit * total[:,j].std(ddof=1)/np.sqrt(n))
        band = [float(delta[j]-critical*se[j]), float(delta[j]+critical*se[j])]
        data.setdefault(str(lead), {})[region] = {
            "arms": arms,
            "blind_minus_visible_nm2": float(delta[j]),
            "blind_minus_visible_simultaneous_ci95_nm2": band,
            "positive_marginal_gain": band[0] > 0,
            "relative_to_blind": _gain_ratio(difference[:,j], blind[:,j], tcrit),
            "main_minus_visible_nm2": total_mean,
            "main_minus_visible_pointwise_ci95_nm2": [total_mean-total_radius, total_mean+total_radius],
            "share_of_main_to_visible_gain": _gain_ratio(difference[:,j], total[:,j], tcrit),
        }
    return {
        "episodes": n,
        "bootstrap_draws": draws,
        "bootstrap_seed": seed,
        "max_abs_t_critical": critical,
        "joint_contrasts": len(cells),
        "primary": {"lead_ms": 500, "region": "physical"},
        "intervals": "Paired independent episodes; percentile RMSE intervals, single-step two-sided studentized maximum bootstrap for 15 signed MSE differences, pointwise paired Fieller gain ratios.",
        "leads": data,
    }

"""Population counterexamples for the revised field endpoints. Run with python3 -B.

All entries in a loading vector multiply independent centred, unit-variance
Gaussian variables. Time shifts are implicit in the aligned-issue target and
released observation vectors. No project model, data or dependencies are used.
"""

import json
import math


def covariance(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def residual(v, observed):
    """Subtract the orthogonal projection on the observed loading vectors."""
    basis = []
    for source in observed:
        direction = list(source)
        for axis in basis:
            component = covariance(direction, axis)
            direction = [x - component * a for x, a in zip(direction, axis)]
        length = math.sqrt(covariance(direction, direction))
        if length > 1e-12:
            basis.append([x / length for x in direction])
    result = list(v)
    for axis in basis:
        component = covariance(result, axis)
        result = [x - component * a for x, a in zip(result, axis)]
    return result


def compare(y, m, u, c):
    def risk(predictors):
        error = residual(y, predictors)
        return covariance(error, error)

    main_risk = risk([m])
    up_gain = 1 - risk([m, u]) / main_risk
    cross_gain = 1 - risk([m, c]) / main_risk
    return {
        "marginal_sender_target_correlation": covariance(u, y)
        / math.sqrt(covariance(u, u) * covariance(y, y)),
        "main_risk": main_risk,
        "upwind_conditional_gain": up_gain,
        "crosswind_conditional_gain": cross_gain,
        "aligned_excess": up_gain - cross_gain,
    }


def run_checks():
    # Main sees the transported mode already. An innovation in Y is unobserved.
    redundant = compare([1, 0.75, 0], [1, 0, 0], [1, 0, 0], [0, 0, 1])
    # Both senders see an equally strong mode that is absent from main history.
    equal = compare([1, 1, 1], [1, 0, 0], [0, 1, 0], [0, 1, 0])
    # Two mounts see a persistent site-wide nonadvective mode at different S/N.
    # Main has no information about this mode after its forecast is subtracted.
    common = compare(
        [0, 1, 1, 0, 0], [1, 0, 0, 0, 0],
        [0, 1, 0, 0.5, 0], [0, 1, 0, 0, 2],
    )
    # Y = Z(0) + independent noise of variance 1/4. The main and auxiliary
    # histories observe the same advected mode at -2s and -1s, respectively.
    # AR(1) innovations parameterize identical frozen and evolving experiments.
    def ou_gains(r):
        innovation = math.sqrt(1 - r**2)
        y = [r**2, r * innovation, innovation, 0.5, 0]
        m = [1, 0, 0, 0, 0]
        u = [r, innovation, 0, 0, 0]
        return compare(y, m, u, [0, 0, 0, 0, 1])

    frozen, evolving = ou_gains(1), ou_gains(0.5)
    # Two layers with equal strength and unresolved angular/velocity response.
    # Unit variances and independent layers. Only the observed sums S, Y enter
    # the output law. Swap which layer persists across the transit and that
    # law stays identical, even though the layer-level interpretation reverses.
    def two_layer_observation(r1, r2):
        sender = [1, 1, 0, 0]
        target = [r1, r2, math.sqrt(1 - r1**2), math.sqrt(1 - r2**2)]
        return {
            "sender_variance": covariance(sender, sender),
            "receiver_variance": covariance(target, target),
            "sender_receiver_covariance": covariance(sender, target),
        }
    low_persists = two_layer_observation(0.8, 0.0)
    high_persists = two_layer_observation(0.0, 0.8)
    assert low_persists == high_persists
    assert math.isclose(redundant["marginal_sender_target_correlation"], 0.8)
    assert redundant["upwind_conditional_gain"] == 0
    assert math.isclose(equal["upwind_conditional_gain"], 0.5)
    assert equal["aligned_excess"] == 0
    assert math.isclose(common["aligned_excess"], 0.3)
    assert frozen["upwind_conditional_gain"] == 0
    assert math.isclose(evolving["upwind_conditional_gain"], 3 / 19)
    return {
        "transport_visible_to_main": redundant,
        "both_senders_equally_useful": equal,
        "different_noise_no_transport": common,
        "matched_geometries_incremental_gain_frozen": frozen,
        "matched_geometries_incremental_gain_evolving": evolving,
        "unresolved_equal_strength_layers": {
            "only_lower_layer_correlated": low_persists,
            "only_upper_layer_correlated": high_persists,
        },
        "attenuation_of_pearson_r": {
            "unit_signal_variance_receiver_noise_variance_one": 1 / math.sqrt(2),
            "unit_signal_variance_independent_unit_noise_on_both": 0.5,
        },
    }


if __name__ == "__main__":
    print(json.dumps(run_checks(), indent=2))

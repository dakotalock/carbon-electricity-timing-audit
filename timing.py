"""Sharp emissions bounds for equal-duration bins with lost timing."""
import argparse
import json
from fractions import Fraction as F


def concentrated(n, mass, cap):
    """Descending capped vector of given mass; requires 0 <= mass <= n*cap."""
    vector = []
    for _ in range(n):
        take = min(mass, cap)
        vector.append(take)
        mass -= take
    return vector


def dot(a, b):
    return sum((x*y for x, y in zip(a, b)), F(0))


def group(n, energy, energy_cap, intensity_sum, intensity_floor,
          intensity_cap, observed_energy=None):
    """Each bin has m MWh, coefficient c kg/MWh, contribution m*c."""
    if type(n) is not int or n < 1:
        raise ValueError("bins must be a positive integer")
    energy, energy_cap, intensity_sum, intensity_floor, intensity_cap = map(
        F, (energy, energy_cap, intensity_sum, intensity_floor, intensity_cap))
    if energy_cap < 0 or not 0 <= energy <= n*energy_cap:
        raise ValueError("energy total outside hard bounds")
    if not 0 <= intensity_floor <= intensity_cap or not (
        n*intensity_floor <= intensity_sum <= n*intensity_cap
    ):
        raise ValueError("intensity sum outside hard bounds")
    c = [v+intensity_floor for v in concentrated(
        n, intensity_sum-n*intensity_floor, intensity_cap-intensity_floor)]
    if observed_energy is None:
        m = concentrated(n, energy, energy_cap)
        low_c, high_c = c[::-1], c
    else:
        m = list(map(F, observed_energy))
        if len(m) != n or sum(m) != energy or any(not 0 <= v <= energy_cap for v in m):
            raise ValueError("observed energy inconsistent with bins, total, or cap")
        order = sorted(range(n), key=m.__getitem__)
        low_c, high_c = [F(0)]*n, [F(0)]*n
        for rank, index in enumerate(order):
            low_c[index] = c[rank]
            high_c[index] = c[-1-rank]
    return dict(low=dot(m, low_c), high=dot(m, high_c),
                plug_in=energy*intensity_sum/n,
                min_witness=dict(energy=m, intensity=low_c),
                max_witness=dict(energy=m, intensity=high_c))


def audit(spec):
    pre = F(spec["pre_electric_net_kg"])
    groups = [group(**b) for b in spec["groups"]]
    if not groups:
        raise ValueError("at least one disjoint group required")
    low = pre-sum(g["high"] for g in groups)
    high = pre-sum(g["low"] for g in groups)
    status = "positive" if low > 0 else ("nonpositive" if high <= 0 else "unresolved")
    return dict(status=status, net_kg=[low, high],
                plug_in_net_kg=pre-sum(g["plug_in"] for g in groups), groups=groups)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path")
    args = p.parse_args()
    try:
        with open(args.path, encoding="utf-8") as f:
            data = json.load(f, parse_float=F)
        print(json.dumps(audit(data), default=str, indent=2))
    except (OSError, TypeError, ValueError, KeyError, ZeroDivisionError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()

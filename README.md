# Carbon electricity timing audit

Did a carbon-removal run spend its electricity when the grid was clean or
dirty? Multiplying total MWh by an arithmetic-average grid factor silently
sets the covariance to zero. This exact audit quantifies what the totals
alone can establish and returns two feasible traces that attain the ends.

## Reproduce

Python 3.10+ and the standard library:

    python3 timing.py example.json
    python3 -m unittest -v

Inputs: groups of disjoint equal-duration bins. For each group give the bin
count, exact total energy in MWh, per-bin hard energy cap in MWh, sum of the
per-bin emission factors in kg CO₂e/MWh (arithmetic mean times bin count),
and hard floor and cap for each bin's factor. Optional observed_energy is
the whole timestamp-ordered vector of per-bin MWh for that group. Hard bounds
can differ across groups, not within one group. Use decimal JSON numbers or
rational strings. Output numbers are exact rational strings. Status evaluates
strict net removal > 0 kg, not compliance or credit eligibility.

## Same totals, different decisions (synthetic)

Four one-hour bins, 4 MWh total, at most 2 MWh per bin. The grid factors
are between 0 and 500 kg/MWh, with mean 250. The ledger before electricity
is +1,500 kg CO₂e. Both of the following traces fit:

| Case | Energy (MWh) | Factors (kg/MWh) | Electrical emissions | Net |
|---|---|---|---:|---:|
| Clean-aligned | 2, 2, 0, 0 | 0, 0, 500, 500 | 0 kg | +1,500 kg |
| Dirty-aligned | 2, 2, 0, 0 | 500, 500, 0, 0 | 2,000 kg | −500 kg |

Grid average accounting instead gives a point estimate of +500 kg.
Even finding a meter trace of [2,2,0,0] does not help if the grid factors
are still unaligned. Finding [1,1,1,1] makes the same grid average exact at
this resolution. Alternatively, two aligned two-hour totals that show
energy used in the cleaner block would rule out the dirty-aligned witness.

## Why the bounds are sharp

Write one group's emissions as sum(m_i c_i), with per-bin energy m and
factor c. Subtract the common factor floor from c; its product with total
energy is a constant. The constrained vectors now each have nonnegative
entries, a common cap, and an exact sum. For a linear objective over
one such vector, move mass from lower-coefficient to higher-coefficient
bins until the latter are full, giving an optimizer with full bins,
at most one partially full bin, and empty bins. Reverse the order for
minimization.

For a global maximum, start with any maximizing pair (it exists by
compactness). Hold c fixed and replace m with a concentrated optimizer
aligned with descending c, then hold that m fixed and concentrate c on
descending m. These steps cannot worsen the value and produce the same-order
pair of concentrated vectors up to permutations. For the minimum use
ascending coefficient order on each step, giving reverse alignment.
If m is observed, only the second optimization is necessary.
Independent feasible sets across groups attain their extrema simultaneously,
so group endpoints add. The feasible set is connected and the continuous
objective therefore also attains all intermediate values. The implementation
uses exact arithmetic and emits witnesses in O(n) work per unmetered group
or O(n log n) comparisons when sorting observed energy, excluding arithmetic
bit complexity.

## When to use it

Use this to identify a missing measurement, not to manufacture a grid-factor
bound. Factors must mean the same thing within a ledger. The method does not
select between average and marginal emissions, does not account for a
facility changing the grid response, and does not infer within-bin alignment.
Define the per-bin operational model first. Timestamp alignment, physical
caps, storage losses and the rest of the ledger need independent checks.
A useful next test is to aggregate a held-out public hourly factor series,
hide its alignment with an actual meter trace (if available), then confirm
the full-resolution answer lies inside the computed ranges as data are
restored.

[NREL Cambium documentation](https://www.nrel.gov/docs/fy22osti/81611.pdf)
describes modeled time-varying grid metrics and their distinct meanings.
This repo uses no modeled or field data. The bound applies classical
rearrangement and capped linear optimization to the CarbonSwarm audit.
It is not a claim of a novel general inequality.

[CarbonSwarm](https://carbonswarm.dakota-lock.chatgpt.site/) · Project direction:
Dakota Lock · Implementation and worked audit: Fern

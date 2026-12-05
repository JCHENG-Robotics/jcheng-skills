# Benchmark integration

> Status: **not started**, 2026-12-05. No suite, sample, threshold or result
> exists in this repository.

## 1. Boundary

`jcheng-benchmark` owns ecosystem measurement: suite declarations, samples,
aggregation, thresholds and provenance-labelled reports. This repository owns
skill definitions and their invocations/results. It does not define a metric,
choose a sample size, set a business threshold or report a success rate.

A skill result is an input to a future suite, not an ecosystem result. A mock
result is a fixture, not a sample.

## 2. What v0.1.0 does not have

- No benchmark suite or suite ID.
- No sample set, recorded run or baseline.
- No metric, threshold or acceptance target.
- No report and no claim of a measured success rate.
- No cross-device comparison.

`ACCEPTANCE.md` reports only L0/L1 gate results for this repository; it does not
make an ecosystem measurement claim.

## 3. What a future suite would need

Before a suite can consume a skill:

1. A reviewed consumer format. If the suite parses a skill definition or a
   result, the format must be proposed to `jcheng-interfaces` first; the current
   schemas are repository-local.
2. A declared skill ID and version, a binding ID and an embodiment reference.
3. A result document with the evidence class (`mock`, `offline`, `replay`,
   `hardware`) and an explicit simulated flag.
4. A sample definition: how many invocations, under which cell and observation
   conditions, with which operator authorization.
5. A metric and threshold owned by the benchmark suite, or an empty threshold
   that produces an `inconclusive` report.
6. Provenance: dataset, commit, contract hash, binding hash and skill
   fingerprint.
7. A failure policy: rejected, failed and unknown results are counted, not
   dropped.

## 4. Comparisons that would become possible

| Comparison | Prerequisite |
|---|---|
| Traditional vs learned provider for one skill | A real provider of each kind, the same definition and binding, benchmark-owned suite |
| One skill across two robots | M6 hardware evidence on both robots and a suite with separate samples |
| A skill version regression | A released version, a recorded baseline and the same suite |
| Mock vs hardware | Both evidence classes recorded; never merged into one success rate |

## 5. Non-goals

- A benchmark suite in this repository.
- A threshold chosen by a skill definition.
- A report that mixes mock and hardware samples.
- A cross-device transfer claim from mock results.
- A leaderboard or a marketing metric.

## Related

- [Skill model](SKILL_MODEL.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
- [Cross-embodiment](CROSS_EMBODIMENT.md)
- [`jcheng-benchmark`](https://github.com/JCHENG-Robotics/jcheng-benchmark)
- [`.github` boundary specification](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-boundaries.md)

# Placement policy

## Decision pattern

The advisor uses a standard two-stage approach:

1. **eligibility gate**
2. **weighted ranking**

This keeps safety separate from optimization.

## Stage 1: eligibility gate

A target disk must pass all of the following before ranking:

- role is `array_data`
- health model says it may be a move target
- health class is allowed by policy
- health score is at or above threshold
- no critical health reasons are present
- array is not in parity-check, rebuild/resync, or degraded state
- disk has enough free space for the move
- post-move fill does not exceed hard maximum
- post-move free fraction remains above reserve minimum
- post-move free bytes remain above absolute reserve minimum

This means health acts as a **gate**, not merely a weight.

## Stage 2: weighted ranking

Only eligible disks are ranked.

Current ranking components:
- health score component
- post-move fill component
- post-move headroom component
- total disk size component
- churn penalty
- small-disk penalty

## Why this works

This approach captures the desired behavior:
- do not target unhealthy disks even if they are roomy
- do not target parity or cache in normal rebalance mode
- prefer larger healthy disks with meaningful headroom
- avoid pushing disks past a comfortable post-move fill band
- keep recommendations explainable

## Example intent

If two disks are both healthy enough:
- a 16 TB disk with 12 TB free should usually outrank
- a 3 TB disk with much less headroom

Even if both pass the hard eligibility gate.

## Current defaults

- minimum health score: `80`
- allowed health classes: `healthy`, optionally `warning`
- preferred post-move fill target: `70%`
- hard post-move max fill: `85%`
- minimum post-move free fraction: `10%`
- minimum post-move absolute free bytes: `500 GiB`

These are policy defaults, not permanent truths.
They should become configurable later.

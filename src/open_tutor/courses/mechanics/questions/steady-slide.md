---
title: Sliding down at a steady speed
topics: [friction, newtons-second-law]
kind: expression
answer: tan(theta)
positive: true
verify: sin(theta)/cos(theta)
hints:
  - A steady speed means no acceleration, so the forces along the slope balance.
  - "Along the slope: \\(m g \\sin\\theta = \\mu N\\). What is \\(N\\) on a slope?"
  - "Put in \\(N = m g \\cos\\theta\\) and solve for \\(\\mu\\)."
---
A block slides down a slope at a constant speed. The slope makes an angle \(\theta\) with the ground. Write the
coefficient of kinetic friction \(\mu\) using \(\theta\) (type `theta`).

## Solution
The speed is constant, so the net force along the slope is zero:

\[ m g \sin\theta = \mu m g \cos\theta \]

The mass and \(g\) cancel, which leaves \(\mu = \tan\theta\).

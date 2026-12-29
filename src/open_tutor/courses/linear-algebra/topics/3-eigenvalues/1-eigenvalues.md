---
title: Eigenvalues
needs: [determinants]
---
An **eigenvector** of \(A\) is a non-zero vector that \(A\) only scales:

\[ A v = \lambda v \]

The number \(\lambda\) is its **eigenvalue**. Rewrite this as \((A - \lambda I) v = 0\). A non-zero \(v\) exists only
if \(A - \lambda I\) has no inverse, so the eigenvalues solve

\[ \det(A - \lambda I) = 0 \]

**Quick check for a 2 by 2 matrix:** the eigenvalues add up to the sum of the main diagonal and multiply to the
determinant.

---
title: Eigenvectors
needs: [eigenvalues, independence-and-bases]
---
Once you know an eigenvalue \(\lambda\), its eigenvectors are the non-zero solutions of

\[ (A - \lambda I) v = 0 \]

Subtract \(\lambda\) from each entry on the main diagonal, then solve. For a 2 by 2 matrix one row is enough: the rows
are multiples of each other, or one is zero.

Any non-zero multiple of an eigenvector is an eigenvector too, so there are many right answers.

**Always check** by multiplying: \(A v\) should be \(\lambda v\).

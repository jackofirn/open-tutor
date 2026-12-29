---
title: An eigenvector
topics: [eigenvectors]
kind: basis
answer: "[1,1]"
hints:
  - "Subtract 5 from each entry on the main diagonal."
  - "The first row of \\(A - 5I\\) says \\(-x + y = 0\\)."
---
\(A = \begin{bmatrix} 4 & 1 \\ 2 & 3 \end{bmatrix}\) has the eigenvalue 5. Give one eigenvector for it, like `[1, 2]`.

## Solution
\(A - 5I = \begin{bmatrix} -1 & 1 \\ 2 & -2 \end{bmatrix}\), so \(-x + y = 0\) and \(x = y\). One eigenvector is
\((1, 1)\), and any non-zero multiple of it is right too. Check: \(A(1, 1) = (5, 5)\).

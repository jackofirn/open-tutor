---
title: Another eigenvector
topics: [eigenvectors]
kind: basis
answer: "[1,-1]"
hints:
  - "Work out \\(B - 2I\\). One of its rows is all zeros."
  - "The other row says \\(x + y = 0\\)."
---
\(B = \begin{bmatrix} 2 & 0 \\ 1 & 3 \end{bmatrix}\) has the eigenvalue 2. Give one eigenvector for it, like `[1, 2]`.

## Solution
\(B - 2I = \begin{bmatrix} 0 & 0 \\ 1 & 1 \end{bmatrix}\), so \(x + y = 0\). One eigenvector is \((1, -1)\), and any
non-zero multiple is right too. Check: \(B(1, -1) = (2, -2)\).

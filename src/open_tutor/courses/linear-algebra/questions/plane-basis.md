---
title: A basis for a null space
topics: [independence-and-bases]
kind: basis
answer: "[-2,1,0],[1,0,1]"
hints:
  - "The matrix stands for one equation: \\(x + 2y - z = 0\\). Which variables are free?"
  - "Write \\(x = -2y + z\\). There are two free variables, so the basis has two vectors."
  - "Set \\(y = 1, z = 0\\) for the first vector, and \\(y = 0, z = 1\\) for the second."
---
Find a basis for the null space of \(\begin{bmatrix} 1 & 2 & -1 \end{bmatrix}\). Type the vectors like
`[1, 2, 3], [4, 5, 6]`.

## Solution
The equation is \(x + 2y - z = 0\), so \(x = -2y + z\), with \(y\) and \(z\) free. Setting one free variable to 1 at a
time gives \((-2, 1, 0)\) and \((1, 0, 1)\). Any other basis of the same plane is right too.

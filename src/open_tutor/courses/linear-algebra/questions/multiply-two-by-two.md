---
title: Multiply two matrices
topics: [matrix-products]
kind: matrix
answer: "[[8,11],[6,15]]"
verify: "[[1,2],[0,3]]*[[4,1],[2,5]]"
hints:
  - Take a row of the first matrix and a column of the second.
  - "The top left entry is \\(1 \\times 4 + 2 \\times 2 = 8\\)."
---
Work out

\[ \begin{bmatrix} 1 & 2 \\ 0 & 3 \end{bmatrix} \begin{bmatrix} 4 & 1 \\ 2 & 5 \end{bmatrix} \]

## Solution
The entries are \(1 \times 4 + 2 \times 2 = 8\), \(1 \times 1 + 2 \times 5 = 11\), \(0 \times 4 + 3 \times 2 = 6\) and
\(0 \times 1 + 3 \times 5 = 15\):

\[ \begin{bmatrix} 8 & 11 \\ 6 & 15 \end{bmatrix} \]

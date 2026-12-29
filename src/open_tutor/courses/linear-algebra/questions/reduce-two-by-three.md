---
title: Reduce a matrix
topics: [row-reduction]
kind: matrix
answer: "[[1,0,1],[0,1,2]]"
verify: rref([[1,2,5],[3,7,17]])
hints:
  - Use the 1 in the top left corner to clear the 3 below it.
  - Subtract 3 times row 1 from row 2. Row 2 becomes 0, 1, 2.
  - Now use row 2 to clear the 2 in row 1.
---
Find the reduced row echelon form of

\[ \begin{bmatrix} 1 & 2 & 5 \\ 3 & 7 & 17 \end{bmatrix} \]

## Solution
Subtract 3 times row 1 from row 2: \(\begin{bmatrix} 1 & 2 & 5 \\ 0 & 1 & 2 \end{bmatrix}\). Subtract 2 times row 2 from
row 1:

\[ \begin{bmatrix} 1 & 0 & 1 \\ 0 & 1 & 2 \end{bmatrix} \]

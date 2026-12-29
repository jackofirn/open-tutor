---
title: Row reduction
---
Write a system of equations as a matrix of its numbers, with the right-hand sides in the last column. Three **row
operations** never change the solutions: swap two rows, multiply a row by a number that isn't zero, and add a multiple
of one row to another.

Use them to reach **reduced row echelon form** (RREF):

- the first number in each non-zero row is a 1, called a pivot;
- each pivot is to the right of the one above;
- everything else in a pivot's column is 0;
- rows of zeros are at the bottom.

**Example.** To clear the 2 in \(\begin{bmatrix} 1 & 3 & 4 \\ 2 & 7 & 9 \end{bmatrix}\), subtract twice row 1 from row 2:
\(\begin{bmatrix} 1 & 3 & 4 \\ 0 & 1 & 1 \end{bmatrix}\). Then subtract 3 times row 2 from row 1:
\(\begin{bmatrix} 1 & 0 & 1 \\ 0 & 1 & 1 \end{bmatrix}\). So \(x = 1\) and \(y = 1\).

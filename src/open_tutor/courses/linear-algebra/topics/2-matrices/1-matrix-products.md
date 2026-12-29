---
title: Matrix products
needs: [row-reduction]
---
The entry of \(A B\) in row \(i\), column \(j\) is row \(i\) of \(A\) times column \(j\) of \(B\): multiply matching
entries and add.

\[ \begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix} \begin{bmatrix} 5 \\ 6 \end{bmatrix} = \begin{bmatrix} 17 \\ 39 \end{bmatrix} \]

This only works if \(A\) has as many columns as \(B\) has rows. An \(m \times n\) matrix times an \(n \times p\) matrix
is \(m \times p\).

**Watch out.** Order matters: \(A B\) and \(B A\) are usually different, and sometimes only one of them exists.

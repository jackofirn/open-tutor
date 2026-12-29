---
title: Solve two equations
topics: [row-reduction]
kind: matrix
answer: "[3,4]"
verify: inv([[1,1],[2,-1]])*[7,2]
hints:
  - You can add the two equations. What happens to \(y\)?
  - "Adding gives \\(3x = 9\\)."
---
Solve this system. Type the answer as `[x, y]`.

\[ x + y = 7 \]

\[ 2x - y = 2 \]

## Solution
Adding the equations gives \(3x = 9\), so \(x = 3\). Then \(y = 7 - 3 = 4\). Check: \(2 \times 3 - 4 = 2\).

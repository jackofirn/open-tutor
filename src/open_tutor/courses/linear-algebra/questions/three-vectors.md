---
title: Three vectors
topics: [independence-and-bases]
kind: choice
choices:
  A: Independent, because no two of them are multiples of each other
  B: Independent, because there are three vectors with three entries each
  C: "Dependent, because \\(w = 2u + v\\)"
  D: Dependent, because one of them is the zero vector
answer: C
feedback:
  A: Comparing pairs isn't enough. A vector can be a mix of two others.
  B: Three vectors with three entries can be independent, but they don't have to be. Test them.
  D: None of these is the zero vector.
hints:
  - "Look at the first two entries of \\(w\\). How much of \\(u\\) and of \\(v\\) would you need?"
  - "Try \\(2u + v\\) and compare the last entry."
---
Let \(u = (1, 0, 2)\), \(v = (0, 1, 1)\) and \(w = (2, 1, 5)\). The list \(u, v, w\) is...

## Solution
\(2u + v = (2, 0, 4) + (0, 1, 1) = (2, 1, 5) = w\). One vector is built from the others, so the list is dependent.

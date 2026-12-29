---
title: Independence and bases
needs: [row-reduction]
---
A list of vectors is **dependent** if one of them can be built from the others by scaling and adding. If none can, the
list is **independent**.

To test a list, put the vectors in the columns of a matrix and row reduce. The list is independent when every column
has a pivot.

The **span** of a list is everything you can build from it. A **basis** of a space is an independent list that spans
the space, so it has no spare vectors. A space has many bases, all with the same number of vectors.

**Null space.** The solutions of \(A x = 0\) form a space. To find a basis, solve for the pivot variables. Then set one
free variable to 1 and the others to 0, once for each free variable.

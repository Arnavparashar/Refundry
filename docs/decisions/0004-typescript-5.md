# 4. TypeScript 5.9

**Decision.** Stay on the 5.9 line although 7.x is out.

**Why.** `openapi-typescript` 7.13 supports only 5.x and `typescript-eslint` 8.77 stops below 6.1.
Both are needed: one generates the API types, the other checks the code.

**Revisit** when both support a newer version.

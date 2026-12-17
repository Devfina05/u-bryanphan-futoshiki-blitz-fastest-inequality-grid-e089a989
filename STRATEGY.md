# Strategy

Domains are bitmasks (bit v = value v still possible). Inequality chains first
trim each domain by its longest-chain lower and upper bounds. A work stack then
propagates only cells whose domain shrank: a singleton leaves its row and
column, a smaller cell pushes its minimum up into every larger neighbour, and a
larger cell pushes its maximum down into every smaller neighbour. When the
stack drains, each row and column is scanned with once/twice bitsets to place
hidden singles (and to fail early if a value has no home). Search branches on
the cell with the fewest remaining values, copying the domain list per branch,
so propagation after a guess starts from just the guessed cell.

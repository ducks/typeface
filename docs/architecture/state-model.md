# State model

Use a rooted tree with canonical paths. The entry character @ maps directly to the root screen. Each edge consumes one lowercase ASCII letter or digit. For depth d emit a separate rlig lookup containing only parent/key pairs at that depth. A valid prefix reduces to its unique screen by induction. A missing edge leaves the unmatched suffix visible. Because later lookups expect deeper parents they cannot skip the invalid key. A new @ can start another run of commands.

Reject cycles, multiple parents, missing targets, unreachable nodes, duplicate keys and paths deeper than eight edges. This trades general graph sharing for a unique sequence per screen and at most eight lookups. Backspace works only if the host removes the last source character and reshapes the prefix together.

## Collection routes in Typeset

A template inserts prefix/id into a single parent using each record's explicit key. IDs and keys stay stable under field edits and reordered input. Sorted outgoing keys give deterministic breadth-first allocation. Each parent can expose at most 36 keys. A Typeset tree is capped at 1,024 states, including indexes. The original format retains 512. Generation is finite even if a component attempts to refer back to its parent.

For a large catalogue, assign category keys and collection templates per category with where filters. Another option is a ten-way numeric prefix tree as in tools/scaling.py. Pages can link to a subsequent page with Pagination where it is a child. Backspace needs a suitable editor. Alphabet ranges or common search prefixes could become precomputed route indexes. One canonical parent precludes arbitrary cross-links. A full search box, ranking, browsing history and deduplicated aliases are outside this model.

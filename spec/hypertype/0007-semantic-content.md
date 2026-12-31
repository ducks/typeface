# 7 · Semantic content

Language is a lowercase two- or three-letter language code. Use und for undetermined. Each route MUST have a nonempty title and an ordered content array. A node is one of the following records.

Role | Payload and interpretation
---|---
heading | text, one heading below the route title
paragraph | text including authored line breaks
label | text naming a value or region
image | text alternative describing the image
control | text identifying a visible navigation control
list | ordered items of text
table | nonempty rectangular rows of text cells in row-major order

Text and names MUST be inert Unicode. A host MUST escape markup and avoid interpreting control sequences. Decorative graphics MAY be omitted. Meaningful images MUST have descriptive text. Destinations supply accessible names independently of outline positions. Controls are descriptive and MUST NOT themselves authorize or invoke actions.

Array order defines reading order. Destination order within a source route defines suggested navigation order. Visual coordinates may differ. Focus order and accessible platform objects are host responsibilities. Hosts SHOULD offer readable text and structured views without requiring a font renderer. For tables the profile does not infer header associations. Complex heading levels, annotations, multilingual spans and control-to-node identifiers remain future work.

**Rationale.** Geometry boxes alone lose table cells, heading relationships and alternative text. Semantic recovery makes a host implementation possible. It does not make a native font run readable as a document to assistive technology.

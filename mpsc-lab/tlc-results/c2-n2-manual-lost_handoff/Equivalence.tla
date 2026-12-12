---------------------------- MODULE Equivalence -----------------------------
EXTENDS MPSC, Extracted
VARIABLES reference, node, last, expected, actual

Init == /\ reference = Initial
        /\ node = 0
        /\ last = "init"
        /\ expected = "init"
        /\ actual = "init"

Advance(j) ==
    LET r == Dispatch(reference, Inputs[j])
        e == Edges[node+1][j]
    IN  /\ reference' = r.state
        /\ node' = e[1]
        /\ last' = Labels[j]
        /\ expected' = r.out
        /\ actual' = e[2]

Next == \E j \in DOMAIN Inputs : Advance(j)
SameOutput == expected = actual
=============================================================================

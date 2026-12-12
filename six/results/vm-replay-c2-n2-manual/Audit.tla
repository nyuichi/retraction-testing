---------------------------- MODULE Audit -------------------------------------
EXTENDS Naturals, Sequences, Inputs, Executed
CONSTANTS Capacity, Senders, Eager
Model == INSTANCE Recovered
VARIABLES state, node, last, expected, actual
Init == /\ state = Model!Initial
        /\ node = 0
        /\ last = "init"
        /\ expected = "init"
        /\ actual = "init"

Advance(j) ==
    LET a == Model!Dispatch(state, Ops[j])
        b == Rows[node+1][j]
    IN /\ state' = a.state
       /\ node' = b[1]
       /\ last' = Ops[j]
       /\ expected' = a.out
       /\ actual' = b[2]

Next == \E j \in DOMAIN Ops : Advance(j)
SameOutput == expected = actual
=============================================================================

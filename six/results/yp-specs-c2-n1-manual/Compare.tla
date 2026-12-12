---------------------------- MODULE Compare ----------------------------------
EXTENDS Naturals, Sequences, Inputs
CONSTANTS Capacity, Senders, Eager
Source == INSTANCE MPSC
Back == INSTANCE Recovered
VARIABLES left, right, last, expected, actual

Init == /\ left = Source!Initial
        /\ right = Back!Initial
        /\ last = "init"
        /\ expected = "init"
        /\ actual = "init"

Advance(j) ==
    LET a == Source!Dispatch(left, Ops[j])
        b == Back!Dispatch(right, Ops[j])
    IN /\ left' = a.state
       /\ right' = b.state
       /\ last' = Ops[j]
       /\ expected' = a.out
       /\ actual' = b.out

Next == \E j \in DOMAIN Ops : Advance(j)
SameOutput == expected = actual
=============================================================================

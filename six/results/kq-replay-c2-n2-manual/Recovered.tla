------------------------------ MODULE Recovered ------------------------------
EXTENDS Naturals, Sequences
CONSTANTS Capacity, Senders, Eager

Initial == [live |-> 0..(Senders - 1), closed |-> FALSE, reader |-> "idle",
            buf |-> <<>>, q |-> <<>>, fault |-> FALSE]

Reply(s, r) == [state |-> s, out |-> r]
Fault == Reply([Initial EXCEPT !.fault = TRUE], "fault")

Wake(s) ==
    IF s.reader = "pending" THEN [s EXCEPT !.reader = "ready"] ELSE s

Notify(s) ==
    IF s.q # <<>> /\ Len(s.buf) < Capacity
    THEN [s EXCEPT !.q[1].ready = TRUE]
    ELSE s

Write(s, v) ==
    IF Len(s.buf) >= Capacity THEN Fault
    ELSE Reply(Notify(Wake([s EXCEPT !.buf = Append(@, v)])), "sent")

Positions(s, i) == {k \in 1..Len(s.q) : s.q[k].id = i}

Send(s, i, v) ==
    IF i \notin s.live THEN Reply(s, "dropped")
    ELSE IF Positions(s, i) # {} THEN Reply(s, "busy")
    ELSE IF s.closed THEN Reply(s, "closed")
    ELSE IF Len(s.buf) < Capacity /\ s.q = <<>> THEN Write(s, v)
    ELSE LET ticket == [id |-> i, val |-> v, ready |-> FALSE]
         IN Reply([s EXCEPT !.q = Append(@, ticket)], "pending")

\* Closing wakes every queued sender. Cancellation never wakes a successor.
FinishSend(s, i, cancel) ==
    IF Positions(s, i) = {} THEN Reply(s, "idle")
    ELSE LET k == CHOOSE j \in Positions(s, i) : TRUE
             ticket == s.q[k]
             rest == [s EXCEPT !.q = SelectSeq(@, LAMBDA t : t.id # i)]
         IN IF cancel THEN Reply(rest, "cancelled")
            ELSE IF s.closed THEN Reply(rest, "closed")
            ELSE IF ticket.ready THEN Write(rest, ticket.val)
            ELSE Reply(s, "pending")

Recv(s) ==
    IF s.reader # "idle" THEN Reply(s, "busy")
    ELSE IF s.buf # <<>>
         THEN Reply(Notify([s EXCEPT !.buf = Tail(@)]),
                    IF Head(s.buf) = 0 THEN "item0" ELSE "item1")
    ELSE IF s.closed \/ s.live = {} THEN Reply(s, "eof")
    ELSE Reply([s EXCEPT !.reader = "pending"], "pending")

FinishRecv(s, cancel) ==
    LET cleared == [s EXCEPT !.reader = "idle"]
    IN IF s.reader = "idle" THEN Reply(s, "idle")
       ELSE IF cancel THEN Reply(cleared, "cancelled")
       ELSE IF s.reader = "ready" THEN Recv(cleared)
       ELSE Reply(s, "pending")

Drop(s, i) ==
    IF i \notin s.live THEN Reply(s, "dropped")
    ELSE IF Positions(s, i) # {} THEN Reply(s, "busy")
    ELSE LET d == [s EXCEPT !.live = @ \ {i}]
         IN Reply(IF d.live = {} THEN Wake(d) ELSE d, "ok")

Dispatch(s, a) ==
    IF s.fault THEN Fault
    ELSE CASE a[1] = "send"        -> Send(s, a[2], a[3])
           [] a[1] = "resume_send" -> FinishSend(s, a[2], FALSE)
           [] a[1] = "cancel_send" -> FinishSend(s, a[2], TRUE)
           [] a[1] = "recv"        -> Recv(s)
           [] a[1] = "resume_recv" -> FinishRecv(s, FALSE)
           [] a[1] = "cancel_recv" -> FinishRecv(s, TRUE)
           [] a[1] = "close"       -> Reply(Wake([s EXCEPT !.closed = TRUE]), "ok")
           [] a[1] = "drop"        -> Drop(s, a[2])
=============================================================================

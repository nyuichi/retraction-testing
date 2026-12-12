-------------------------- MODULE Recovered --------------------------
EXTENDS Naturals, Sequences
CONSTANTS Capacity, Senders, Eager

Initial == [live |-> 0..(Senders - 1), closed |-> FALSE,
            reader |-> "idle", buf |-> <<>>, q |-> <<>>, fault |-> FALSE]

Reply(s, r) == [state |-> s, out |-> r]
Wake(s) == IF s.reader = "idle" THEN s ELSE [s EXCEPT !.reader = "ready"]
Notify(s) ==
    IF Len(s.q) > 0 /\ Len(s.buf) < Capacity
    THEN [s EXCEPT !.q[1].ready = TRUE]
    ELSE s

Ticket(s, i) == SelectSeq(s.q, LAMBDA t : t.id = i)
Remove(s, i) == [s EXCEPT !.q = SelectSeq(s.q, LAMBDA t : t.id # i)]

Write(s, v) ==
    IF Len(s.buf) >= Capacity
    THEN Reply([Initial EXCEPT !.fault = TRUE], "fault")
    ELSE Reply(Wake([s EXCEPT !.buf = Append(@, v)]), "sent")

Send(s, i, v) ==
    IF i \notin s.live THEN Reply(s, "dropped")
    ELSE IF Len(Ticket(s, i)) > 0 THEN Reply(s, "busy")
    ELSE IF s.closed THEN Reply(s, "closed")
    ELSE IF Len(s.buf) < Capacity /\ Len(s.q) = 0 THEN Write(s, v)
    ELSE LET t == [id |-> i, val |-> v, ready |-> FALSE]
         IN Reply([s EXCEPT !.q = Append(@, t)], "pending")

ResumeSend(s, i) ==
    LET ts == Ticket(s, i)
        next == Remove(s, i)
    IN IF Len(ts) = 0 THEN Reply(s, "idle")
       ELSE IF ~Head(ts).ready THEN Reply(s, "pending")
       ELSE IF s.closed THEN Reply(next, "closed")
       ELSE LET w == Write(next, Head(ts).val)
            IN Reply(Notify(w.state), w.out)

CancelSend(s, i) ==
    IF Len(Ticket(s, i)) = 0 THEN Reply(s, "idle")
    ELSE Reply(Notify(Remove(s, i)), "cancelled")

Recv(s) ==
    IF s.reader # "idle" THEN Reply(s, "busy")
    ELSE IF Len(s.buf) > 0
         THEN Reply(Notify([s EXCEPT !.buf = Tail(@)]),
                    IF Head(s.buf) = 0 THEN "item0" ELSE "item1")
    ELSE IF s.closed \/ s.live = {} THEN Reply(s, "eof")
    ELSE Reply([s EXCEPT !.reader = "pending"], "pending")

ResumeRecv(s) ==
    IF s.reader = "ready" THEN Recv([s EXCEPT !.reader = "idle"])
    ELSE Reply(s, s.reader)

CancelRecv(s) ==
    IF s.reader = "idle" THEN Reply(s, "idle")
    ELSE Reply([s EXCEPT !.reader = "idle"], "cancelled")

Close(s) ==
    LET q == [j \in 1..Len(s.q) |-> [s.q[j] EXCEPT !.ready = TRUE]]
    IN Reply(Wake([s EXCEPT !.closed = TRUE, !.q = q]), "ok")

\* Dropping the last sender leaves an existing reader asleep.
Drop(s, i) ==
    IF i \notin s.live THEN Reply(s, "dropped")
    ELSE IF Len(Ticket(s, i)) > 0 THEN Reply(s, "busy")
    ELSE Reply([s EXCEPT !.live = @ \ {i}], "ok")

Dispatch(s, a) ==
    IF s.fault THEN Reply(s, "fault")
    ELSE CASE a[1] = "send"        -> Send(s, a[2], a[3])
           [] a[1] = "resume_send" -> ResumeSend(s, a[2])
           [] a[1] = "cancel_send" -> CancelSend(s, a[2])
           [] a[1] = "recv"        -> Recv(s)
           [] a[1] = "resume_recv" -> ResumeRecv(s)
           [] a[1] = "cancel_recv" -> CancelRecv(s)
           [] a[1] = "close"       -> Close(s)
           [] a[1] = "drop"        -> Drop(s, a[2])
======================================================================

----------------------------- MODULE Recovered -----------------------------
EXTENDS Naturals, Sequences
CONSTANTS Capacity, Senders, Eager

\* buf stores only the live ring contents in read order.
Initial == [opened |-> 0..(Senders - 1), closed |-> FALSE, fault |-> FALSE,
            buf |-> <<>>, q |-> <<>>, reader |-> "idle"]

Reply(s, r) == [state |-> s, out |-> r]
Tickets(s, i) == SelectSeq(s.q, LAMBDA t : t.id = i)
Remove(s, i) == [s EXCEPT !.q = SelectSeq(s.q, LAMBDA t : t.id # i)]
Wake(s) == IF s.reader = "idle" THEN s ELSE [s EXCEPT !.reader = "ready"]
Notify(s) ==
    IF s.q # <<>> /\ Len(s.buf) < Capacity
    THEN [s EXCEPT !.q[1].ready = TRUE] ELSE s

Write(s, v) ==
    IF Len(s.buf) >= Capacity THEN Reply([s EXCEPT !.fault = TRUE], "fault")
    ELSE Reply(Notify(Wake([s EXCEPT !.buf = Append(@, v)])), "sent")

Send(s, i, v) ==
    IF i \notin s.opened THEN Reply(s, "dropped")
    ELSE IF Tickets(s, i) # <<>> THEN Reply(s, "busy")
    ELSE IF s.closed THEN Reply(s, "closed")
    ELSE IF Len(s.buf) < Capacity /\ s.q = <<>> THEN Write(s, v)
    ELSE Reply([s EXCEPT !.q = Append(@, [id |-> i, val |-> v, ready |-> FALSE])],
               "pending")

ResumeSend(s, i) ==
    LET ts == Tickets(s, i) IN
    IF ts = <<>> THEN Reply(s, "idle")
    ELSE IF s.closed THEN Reply(Remove(s, i), "closed")
    ELSE IF Head(ts).ready THEN Write(Remove(s, i), Head(ts).val)
    ELSE Reply(s, "pending")

CancelSend(s, i) ==
    IF Tickets(s, i) = <<>> THEN Reply(s, "idle")
    ELSE Reply(Notify(Remove(s, i)), "cancelled")

Recv(s) ==
    IF s.reader # "idle" THEN Reply(s, "busy")
    ELSE IF s.buf # <<>> THEN
        Reply(Notify([s EXCEPT !.buf = Tail(@)]),
              IF Head(s.buf) = 0 THEN "item0" ELSE "item1")
    ELSE IF s.closed \/ s.opened = {} THEN Reply(s, "eof")
    ELSE Reply([s EXCEPT !.reader = "pending"], "pending")

ResumeRecv(s) ==
    IF s.reader = "ready" THEN Recv([s EXCEPT !.reader = "idle"])
    ELSE Reply(s, s.reader)

CancelRecv(s) ==
    IF s.reader = "idle" THEN Reply(s, "idle")
    ELSE Reply([s EXCEPT !.reader = "idle"], "cancelled")

\* closed implies every outstanding sender is ready.
Close(s) == Reply(Wake([s EXCEPT !.closed = TRUE, !.buf = <<>>]), "ok")
Drop(s, i) ==
    IF i \notin s.opened THEN Reply(s, "dropped")
    ELSE IF Tickets(s, i) # <<>> THEN Reply(s, "busy")
    ELSE LET next == [s EXCEPT !.opened = @ \ {i}]
         IN Reply(IF next.opened = {} THEN Wake(next) ELSE next, "ok")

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
=============================================================================

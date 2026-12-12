----------------------------- MODULE Recovered -----------------------------
EXTENDS Naturals, Sequences
CONSTANTS Capacity, Senders, Eager

Initial == [live |-> 0..(Senders - 1), closed |-> FALSE, reader |-> "none",
            buf |-> <<>>, queue |-> <<>>, ready |-> {}, fault |-> FALSE]

Reply(s, r) == [state |-> s, out |-> r]
Fault == Reply([Initial EXCEPT !.fault = TRUE], "fault")

Waiting(s, i) == \E k \in DOMAIN s.queue : s.queue[k].id = i
Remove(s, i) ==
    [s EXCEPT !.queue = SelectSeq(@, LAMBDA t : t.id # i),
              !.ready = @ \ {i}]

Wake(s) ==
    IF s.reader = "none" THEN s ELSE [s EXCEPT !.reader = "ready"]

Notify(s) ==
    IF s.queue # <<>> /\ Len(s.buf) < Capacity
    THEN [s EXCEPT !.ready = @ \cup {Head(s.queue).id}]
    ELSE s

Write(s, v) == Wake([s EXCEPT !.buf = Append(@, v)])

Send(s, i, v) ==
    IF i \notin s.live THEN Reply(s, "dropped")
    ELSE IF Waiting(s, i) THEN Reply(s, "busy")
    ELSE IF s.closed THEN Reply(s, "closed")
    ELSE IF Len(s.buf) < Capacity /\ s.queue = <<>>
         THEN Reply(Write(s, v), "sent")
         ELSE Reply([s EXCEPT !.queue = Append(@, [id |-> i, val |-> v])],
                    "pending")

ResumeSend(s, i) ==
    IF ~Waiting(s, i) THEN Reply(s, "idle")
    ELSE IF i \notin s.ready THEN Reply(s, "pending")
    ELSE IF s.closed THEN Reply(Remove(s, i), "closed")
    ELSE IF Len(s.buf) >= Capacity THEN Fault
    ELSE LET k == CHOOSE j \in DOMAIN s.queue : s.queue[j].id = i
         IN Reply(Notify(Write(Remove(s, i), s.queue[k].val)), "sent")

CancelSend(s, i) ==
    IF Waiting(s, i) THEN Reply(Notify(Remove(s, i)), "cancelled")
    ELSE Reply(s, "idle")

Recv(s) ==
    IF s.reader # "none" THEN Reply(s, "busy")
    ELSE IF s.buf # <<>>
         THEN Reply(Notify([s EXCEPT !.buf = Tail(@)]),
                    IF Head(s.buf) = 0 THEN "item0" ELSE "item1")
    ELSE IF s.closed \/ s.live = {} THEN Reply(s, "eof")
    ELSE Reply([s EXCEPT !.reader = "waiting"], "pending")

ResumeRecv(s) ==
    IF s.reader = "none" THEN Reply(s, "idle")
    ELSE IF s.reader = "waiting" THEN Reply(s, "pending")
    ELSE Recv([s EXCEPT !.reader = "none"])

CancelRecv(s) ==
    IF s.reader = "none" THEN Reply(s, "idle")
    ELSE Reply([s EXCEPT !.reader = "none"], "cancelled")

Drop(s, i) ==
    IF i \notin s.live THEN Reply(s, "dropped")
    ELSE IF Waiting(s, i) THEN Reply(s, "busy")
    ELSE LET u == [s EXCEPT !.live = @ \ {i}]
         IN Reply(IF u.live = {} THEN Wake(u) ELSE u, "ok")

Dispatch(s, a) ==
    IF s.fault THEN Fault
    ELSE CASE a[1] = "send"        -> Send(s, a[2], a[3])
           [] a[1] = "resume_send" -> ResumeSend(s, a[2])
           [] a[1] = "cancel_send" -> CancelSend(s, a[2])
           [] a[1] = "recv"        -> Recv(s)
           [] a[1] = "resume_recv" -> ResumeRecv(s)
           [] a[1] = "cancel_recv" -> CancelRecv(s)
           [] a[1] = "close"       -> Reply(Wake([s EXCEPT !.closed = TRUE]), "ok")
           [] a[1] = "drop"        -> Drop(s, a[2])
=============================================================================

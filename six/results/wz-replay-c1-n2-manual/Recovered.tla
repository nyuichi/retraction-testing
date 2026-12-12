----------------------------- MODULE Recovered -----------------------------
EXTENDS Naturals, Sequences
CONSTANTS Capacity, Senders, Eager

\* The buffer is in read order. Ticket values are 1 for members of ones,
\* 0 for other queued senders. A set flag stays set until ticket removal.
Initial == [open |-> 0..(Senders - 1), closed |-> FALSE, reader |-> "idle",
            buf |-> <<>>, queue |-> <<>>, ones |-> {}, ready |-> {},
            fault |-> FALSE]

Reply(s, r) == [state |-> s, out |-> r]
Queued(s) == {s.queue[k] : k \in 1..Len(s.queue)}
Wake(r) == IF r = "idle" THEN r ELSE "ready"

Notify(s) ==
    IF s.queue # <<>> /\ Len(s.buf) < Capacity
    THEN [s EXCEPT !.ready = @ \cup {Head(s.queue)}]
    ELSE s

Remove(s, i) ==
    [s EXCEPT !.queue = SelectSeq(@, LAMBDA j : j # i),
              !.ones = @ \ {i}, !.ready = @ \ {i}]

Write(s, v) == [s EXCEPT !.buf = Append(@, v), !.reader = Wake(@)]

Send(s, i, v) ==
    IF i \notin s.open THEN Reply(s, "dropped")
    ELSE IF i \in Queued(s) THEN Reply(s, "busy")
    ELSE IF s.closed THEN Reply(s, "closed")
    ELSE IF Len(s.buf) < Capacity /\ s.queue = <<>>
         THEN Reply(Write(s, v), "sent")
         ELSE Reply([s EXCEPT !.queue = <<i>> \o @,
                              !.ones = IF v = 1 THEN @ \cup {i} ELSE @],
                    "pending")

ResumeSend(s, i) ==
    IF i \notin Queued(s) THEN Reply(s, "idle")
    ELSE IF i \notin s.ready THEN Reply(s, "pending")
    ELSE IF s.closed THEN Reply(Remove(s, i), "closed")
    ELSE IF Len(s.buf) >= Capacity THEN Reply([Initial EXCEPT !.fault = TRUE], "fault")
    ELSE Reply(Notify(Write(Remove(s, i), IF i \in s.ones THEN 1 ELSE 0)), "sent")

CancelSend(s, i) ==
    IF i \in Queued(s) THEN Reply(Notify(Remove(s, i)), "cancelled")
    ELSE Reply(s, "idle")

Recv(s) ==
    IF s.reader # "idle" THEN Reply(s, "busy")
    ELSE IF s.buf # <<>>
         THEN Reply(Notify([s EXCEPT !.buf = Tail(@)]),
                    IF Head(s.buf) = 0 THEN "item0" ELSE "item1")
    ELSE IF s.closed \/ s.open = {} THEN Reply(s, "eof")
    ELSE Reply([s EXCEPT !.reader = "pending"], "pending")

ResumeRecv(s) ==
    IF s.reader = "ready" THEN Recv([s EXCEPT !.reader = "idle"])
    ELSE Reply(s, s.reader)

CancelRecv(s) ==
    IF s.reader = "idle" THEN Reply(s, "idle")
    ELSE Reply([s EXCEPT !.reader = "idle"], "cancelled")

Close(s) ==
    Reply([s EXCEPT !.closed = TRUE, !.ready = Queued(s), !.reader = Wake(@)], "ok")

Drop(s, i) ==
    IF i \notin s.open THEN Reply(s, "dropped")
    ELSE IF i \in Queued(s) THEN Reply(s, "busy")
    ELSE Reply([s EXCEPT !.open = @ \ {i},
                         !.reader = IF s.open = {i} THEN Wake(@) ELSE @], "ok")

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

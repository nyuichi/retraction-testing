---------------------------- MODULE Recovered ----------------------------
EXTENDS Naturals, Sequences
CONSTANTS Capacity, Senders, Eager

Ids == 0 .. (Senders - 1)
Initial ==
    [live |-> Ids, closed |-> FALSE, reader |-> "idle", data |-> <<>>,
     queue |-> <<>>, value |-> [i \in Ids |-> 0], ready |-> {}, fault |-> FALSE]

Reply(s, r) == [state |-> s, out |-> r]
Waiting(s, i) == \E k \in DOMAIN s.queue : s.queue[k] = i
Wake(s) == IF s.reader = "idle" THEN s ELSE [s EXCEPT !.reader = "ready"]
Notify(s) ==
    IF s.queue # <<>> /\ Len(s.data) < Capacity
    THEN [s EXCEPT !.ready = @ \cup {Head(s.queue)}]
    ELSE s

\* A set flag stays set even if a different sender fills the slot.
Put(s, v) == Wake([s EXCEPT !.data = Append(@, v)])
Send(s, i, v) ==
    IF i \notin s.live THEN Reply(s, "dropped")
    ELSE IF Waiting(s, i) THEN Reply(s, "busy")
    ELSE IF s.closed THEN Reply(s, "closed")
    ELSE IF Len(s.data) < Capacity THEN Reply(Put(s, v), "sent")
    ELSE Reply([s EXCEPT !.queue = Append(@, i), !.value[i] = v], "pending")

RemoveTicket(s, i) ==
    [s EXCEPT !.queue = SelectSeq(@, LAMBDA j : j # i),
              !.value[i] = 0, !.ready = @ \ {i}]

FinishSend(s, i, cancel) ==
    IF ~Waiting(s, i) THEN Reply(s, "idle")
    ELSE LET t == RemoveTicket(s, i)
         IN IF cancel THEN Reply(Notify(t), "cancelled")
            ELSE IF i \notin s.ready THEN Reply(s, "pending")
            ELSE IF s.closed THEN Reply(t, "closed")
            ELSE IF Len(s.data) >= Capacity
                 THEN Reply([Initial EXCEPT !.fault = TRUE], "fault")
                 ELSE Reply(Notify(Put(t, s.value[i])), "sent")

Recv(s) ==
    IF s.reader # "idle" THEN Reply(s, "busy")
    ELSE IF s.data # <<>>
         THEN Reply(Notify([s EXCEPT !.data = Tail(@)]),
                    IF Head(s.data) = 0 THEN "item0" ELSE "item1")
    ELSE IF s.closed \/ s.live = {} THEN Reply(s, "eof")
    ELSE Reply([s EXCEPT !.reader = "pending"], "pending")

FinishRecv(s, cancel) ==
    LET t == [s EXCEPT !.reader = "idle"]
    IN IF s.reader = "idle" THEN Reply(s, "idle")
       ELSE IF cancel THEN Reply(t, "cancelled")
       ELSE IF s.reader = "pending" THEN Reply(s, "pending")
       ELSE Recv(t)

Drop(s, i) ==
    IF i \notin s.live THEN Reply(s, "dropped")
    ELSE IF Waiting(s, i) THEN Reply(s, "busy")
    ELSE LET t == [s EXCEPT !.live = @ \ {i}]
         IN Reply(IF t.live = {} THEN Wake(t) ELSE t, "ok")

Close(s) ==
    Reply(Wake([s EXCEPT !.closed = TRUE,
                         !.ready = {i \in Ids : Waiting(s, i)}]), "ok")

Dispatch(s, a) ==
    IF s.fault THEN Reply(s, "fault")
    ELSE CASE a[1] = "send"        -> Send(s, a[2], a[3])
           [] a[1] = "resume_send" -> FinishSend(s, a[2], FALSE)
           [] a[1] = "cancel_send" -> FinishSend(s, a[2], TRUE)
           [] a[1] = "recv"        -> Recv(s)
           [] a[1] = "resume_recv" -> FinishRecv(s, FALSE)
           [] a[1] = "cancel_recv" -> FinishRecv(s, TRUE)
           [] a[1] = "close"       -> Close(s)
           [] a[1] = "drop"        -> Drop(s, a[2])
==========================================================================

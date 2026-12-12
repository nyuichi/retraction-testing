------------------------------- MODULE MPSC --------------------------------
EXTENDS Naturals, Sequences
CONSTANTS Capacity, Senders, Eager
ASSUME /\ Capacity \in {1,2}
       /\ Senders \in {1,2}

\* A waiting entry is <<sender, message>>. Notifications are not in the spec.
Initial == [live |-> 0..(Senders-1), closed |-> FALSE, buf |-> <<>>,
            wait |-> <<>>, reader |-> FALSE]
Reply(s, val) == [state |-> s, out |-> val]
Waiting(s, i) == \E k \in DOMAIN s.wait : s.wait[k][1] = i
Without(q, i) == SelectSeq(q, LAMBDA entry : entry[1] # i)

Start(s, i, v) ==
    IF i \notin s.live THEN Reply(s,"dropped")
    ELSE IF Waiting(s,i) THEN Reply(s,"busy")
    ELSE IF s.closed THEN Reply(s,"closed")
    ELSE IF s.wait # <<>> \/ Len(s.buf) = Capacity
         THEN Reply([s EXCEPT !.wait = Append(@, <<i,v>>)], "pending")
         ELSE Reply([s EXCEPT !.buf = Append(@,v)], "sent")

Finish(s, i, cancel) ==
    IF ~Waiting(s,i) THEN Reply(s,"idle")
    ELSE IF cancel \/ s.closed
         THEN Reply([s EXCEPT !.wait = Without(@,i)],
                    IF cancel THEN "cancelled" ELSE "closed")
    ELSE IF Head(s.wait)[1] # i \/ Len(s.buf) = Capacity
         THEN Reply(s,"pending")
         ELSE Reply([s EXCEPT !.wait = Tail(@),
                              !.buf = Append(@,Head(s.wait)[2])], "sent")

Drop(s, i) ==
    IF i \notin s.live THEN Reply(s,"dropped")
    ELSE IF Waiting(s,i) THEN Reply(s,"busy")
    ELSE Reply([s EXCEPT !.live = @ \ {i}], "ok")

Read(s, resume) ==
    IF s.reader # resume THEN Reply(s, IF resume THEN "idle" ELSE "busy")
    ELSE IF s.buf # <<>>
         THEN Reply([s EXCEPT !.buf = Tail(@), !.reader = FALSE],
                    IF Head(s.buf) = 0 THEN "item0" ELSE "item1")
    ELSE IF s.closed \/ s.live = {}
         THEN Reply([s EXCEPT !.reader = FALSE], "eof")
         ELSE Reply([s EXCEPT !.reader = TRUE], "pending")

Step(s, a) ==
    CASE a[1] = "send"        -> Start(s,a[2],a[3])
      [] a[1] = "resume_send" -> Finish(s,a[2],FALSE)
      [] a[1] = "cancel_send" -> Finish(s,a[2],TRUE)
      [] a[1] = "drop"        -> Drop(s,a[2])
      [] a[1] = "close"       -> Reply([s EXCEPT !.closed = TRUE], "ok")
      [] a[1] = "recv"        -> Read(s,FALSE)
      [] a[1] = "resume_recv" -> Read(s,TRUE)
      [] a[1] = "cancel_recv" -> Reply([s EXCEPT !.reader = FALSE],
                                        IF s.reader THEN "cancelled" ELSE "idle")

\* Optional deterministic scheduler for the two-sender control experiment.
\* Scan A, B, receiver in that order. Only completions become observations.
Tick(r, op, label) ==
    LET t == Step(r.state, op)
    IN Reply(t.state, IF t.out \in {"idle","pending"} THEN r.out
                      ELSE Append(r.out, <<label,t.out>>))

Round(r) ==
    LET x == Tick(r, <<"resume_send", 0>>, "resume_send(A)")
        y == Tick(x, <<"resume_send", 1>>, "resume_send(B)")
    IN Tick(y, <<"resume_recv">>, "resume_recv()")

\* At most three calls are outstanding; a non-quiescent round finishes at least one.
Dispatch(s, a) ==
    LET r == Step(s,a)
    IN IF Eager THEN Round(Round(Round(Reply(r.state, <<r.out>>)))) ELSE r
=============================================================================

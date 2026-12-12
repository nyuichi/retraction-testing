----------------------------- MODULE Recovered -----------------------------
EXTENDS Naturals, Sequences
CONSTANTS Capacity, Senders, Eager

Initial == [live |-> 0..(Senders - 1), closed |-> FALSE,
            buffer |-> <<>>, waiters |-> <<>>, reading |-> FALSE]

Result(s, status) == [state |-> s, out |-> status]
Waiting(s, id) == \E i \in DOMAIN s.waiters : s.waiters[i][1] = id
Full(s) == Len(s.buffer) = Capacity

SendOrDrop(s, a) ==
    LET id == a[2]
    IN IF id \notin s.live THEN Result(s, "dropped")
       ELSE IF Waiting(s, id) THEN Result(s, "busy")
       ELSE IF a[1] = "drop" THEN Result([s EXCEPT !.live = @ \ {id}], "ok")
       ELSE IF s.closed THEN Result(s, "closed")
       ELSE IF s.waiters # <<>> \/ Full(s)
            THEN Result([s EXCEPT !.waiters = Append(@, <<id, a[3]>>)], "pending")
            ELSE Result([s EXCEPT !.buffer = Append(@, a[3])], "sent")

Finish(s, id, cancel) ==
    IF ~Waiting(s, id) THEN Result(s, "idle")
    ELSE IF cancel \/ s.closed
         THEN Result([s EXCEPT !.waiters = SelectSeq(@, LAMBDA w : w[1] # id)],
                     IF cancel THEN "cancelled" ELSE "closed")
         ELSE IF Head(s.waiters)[1] # id \/ Full(s) THEN Result(s, "pending")
              ELSE Result([s EXCEPT !.buffer = Append(@, Head(s.waiters)[2]),
                                     !.waiters = Tail(@)], "sent")

Read(s, resume) ==
    IF s.reading # resume THEN Result(s, IF resume THEN "idle" ELSE "busy")
    ELSE IF s.buffer # <<>>
         THEN Result([s EXCEPT !.reading = FALSE, !.buffer = Tail(@)],
                     IF Head(s.buffer) = 0 THEN "item0" ELSE "item1")
         ELSE IF s.closed \/ s.live = {}
              THEN Result([s EXCEPT !.reading = FALSE], "eof")
              ELSE Result([s EXCEPT !.reading = TRUE], "pending")

Step(s, a) ==
    LET op == a[1]
    IN CASE op \in {"send", "drop"} -> SendOrDrop(s, a)
         [] op \in {"resume_send", "cancel_send"} -> Finish(s, a[2], op = "cancel_send")
         [] op = "close" -> Result([s EXCEPT !.closed = TRUE], "ok")
         [] op \in {"recv", "resume_recv"} -> Read(s, op = "resume_recv")
         [] op = "cancel_recv" -> IF s.reading
                                  THEN Result([s EXCEPT !.reading = FALSE], "cancelled")
                                  ELSE Result(s, "idle")

Track(events, label, r) ==
    Result(r.state, IF r.out \in {"idle", "pending"} THEN events
                    ELSE Append(events, <<label, r.out>>))

RECURSIVE Drain(_)
Drain(r) ==
    LET x == Track(r.out, "resume_send(A)", Finish(r.state, 0, FALSE))
        y == Track(x.out, "resume_send(B)", Finish(x.state, 1, FALSE))
        z == Track(y.out, "resume_recv()", Read(y.state, TRUE))
    IN IF Len(z.out) = Len(r.out) THEN z ELSE Drain(z)

Dispatch(s, a) ==
    LET r == Step(s, a)
    IN IF Eager THEN Drain(Result(r.state, <<r.out>>)) ELSE r
=============================================================================

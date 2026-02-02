class Election:
    """
    Ring based leader election (LCR – Le Lann–Chang–Roberts).
    Highest node_id wins.
    """

    def __init__(self, node_id, get_peers, send_func, on_leader_elected):
        self.node_id = node_id
        self.get_peers = get_peers      # -> list of peer ids
        self.send_func = send_func
        self.on_leader_elected = on_leader_elected

        self.participating = False
        self.leader_id = None

    # -------------------------------------------------

    def start_election(self):
        if self.participating:
            return

        print("[ELECTION] Starting election.")
        self.participating = True
        self.leader_id = None

        self._send_token(self.node_id)

    # -------------------------------------------------

    def _ring(self):
        nodes = list(self.get_peers())
        nodes.append(self.node_id)
        nodes = sorted(set(nodes))
        return nodes

    def _neighbor(self):
        ring = self._ring()

        if len(ring) == 1:
            return self.node_id

        i = ring.index(self.node_id)
        return ring[(i + 1) % len(ring)]

    # -------------------------------------------------

    def _send_token(self, candidate_id):
        n = self._neighbor()

        if n == self.node_id:
            self._announce_leader(self.node_id)
            return

        print(f"[ELECTION] Forwarding candidate {candidate_id} to {n}")

        self.send_func(n, {
            "type": "election",
            "candidate": candidate_id
        })

    # -------------------------------------------------

    def _announce_leader(self, leader_id):
        self.leader_id = leader_id
        self.participating = False

        print(f"[ELECTION] Leader elected: {leader_id}")
        self.on_leader_elected(leader_id)

        n = self._neighbor()
        if n != self.node_id:
            self.send_func(n, {
                "type": "leader",
                "leader_id": leader_id
            })

    # -------------------------------------------------

    def on_message(self, msg):
        mtype = msg.get("type")

        if mtype == "election":
            self._on_election(msg)

        elif mtype == "leader":
            self._on_leader(msg)

    # -------------------------------------------------

    def _on_election(self, msg):
        candidate = msg["candidate"]

        if not self.participating:
            self.participating = True

        if candidate > self.node_id:
            self._send_token(candidate)

        elif candidate < self.node_id:
            self._send_token(self.node_id)

        else:
            # my id came back
            self._announce_leader(self.node_id)

    # -------------------------------------------------

    def _on_leader(self, msg):
        leader_id = msg["leader_id"]

        if self.leader_id == leader_id:
            return

        print(f"[ELECTION] Leader announcement received: {leader_id}")

        self.leader_id = leader_id
        self.participating = False
        self.on_leader_elected(leader_id)

        n = self._neighbor()
        if n != self.node_id and n != leader_id:
            self.send_func(n, msg)

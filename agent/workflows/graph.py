"""A workflow as a graph: nodes do the work, edges say what is next, a save follows each."""
import json
import os

END = "end"


class TooManyNodes(Exception):
    """The graph ran more nodes than allowed: an edge that never ends?"""


class Graph:
    """nodes: name -> function(state) -> what changed. edges: name -> next, or a function."""

    def __init__(self, nodes, edges, start, path):
        self.nodes, self.edges, self.start, self.path = nodes, edges, start, path

    def load(self):
        """(state, next node) from the save file, or None if there is none."""
        if not os.path.exists(self.path):
            return None
        with open(self.path, encoding="utf-8") as f:
            saved = json.load(f)
        return saved["state"], saved["next"]

    def save(self, state, at):
        """Write beside, force to disk, then swap: the file is always whole, old or new."""
        beside = self.path + ".part"
        with open(beside, "w", encoding="utf-8", newline="\n") as f:
            f.write(f'{{"next": {json.dumps(at)},\n "state": {json.dumps(state)}}}\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(beside, self.path)

    def run(self, state, max_nodes=200):
        """Carry on from the save file if there is one. Node, edge, save, until the end."""
        state, at = self.load() or (dict(state), self.start)
        for _ in range(max_nodes):
            if at == END:
                break
            state = {**state, **self.nodes[at](state)}
            edge = self.edges[at]
            at = edge(state) if callable(edge) else edge
            self.save(state, at)
        if at != END:
            raise TooManyNodes(f"more than {max_nodes} nodes ran: an edge that never ends?")
        return state

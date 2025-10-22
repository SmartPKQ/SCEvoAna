import pickle
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple

from slither.core.cfg.node import Node as SlitherNode

from bits import ir_node_to_evm_blocks


class NodeType(Enum):
    NORMAL = 0
    ROOT = 1
    UNSAT = 2
    FRONTIER = 3


class Node:
    def __init__(self, addr=-1, choice=-1, label="-") -> None:
        self.addr = addr
        self.choice = choice
        self.label = label

        self.type = NodeType.NORMAL

        self.parent: Optional[Node] = None
        self.children: List[Node] = []

        self.marked = 0  # 0 unmark, 1 mark, 2 candidate

    def add_child(self, child: "Node") -> None:
        child.parent = self
        self.children += [child]

    def get_child_by_choice(self, choice: int) -> Optional["Node"]:
        for child in self.children:
            if child.choice == choice:
                return child
        return None

    def clear_children(self) -> None:
        self.children = []

    def unmark(self) -> None:
        self.marked = 0

    def mark(self) -> None:
        if self.is_candidate():
            return
        self.marked = 1

    def mark_as_candidate(self) -> None:
        self.marked = 2

    def is_mark(self) -> bool:
        return self.marked != 0

    def is_candidate(self) -> bool:
        return self.marked == 2


class Tree:
    def __init__(self) -> None:
        self.root = Node()
        self.root.type = NodeType.ROOT

    def nodes(self) -> List[Node]:
        _nodes = []
        stack = [self.root]
        while len(stack) > 0:
            node = stack[-1]
            stack.pop()
            _nodes += [node]
            for child in node.children:
                stack.append(child)
        return _nodes

    def candidate_nodes(
        self, impacted_nodes: Set[Tuple[SlitherNode, str]]
    ) -> List[Node]:
        _candidate_nodes: List[Node] = []
        _all_nodes: Dict[Tuple[int, str], List[Node]] = {}
        for node in self.nodes():
            _all_nodes.setdefault((node.addr, node.label), []).append(node)
        for node, label in impacted_nodes:
            for block in ir_node_to_evm_blocks(node):
                for instruction in block.instructions:
                    if instruction.opcode == "JUMPI":
                        if (instruction.address, label) in _all_nodes:
                            _candidate_nodes += _all_nodes[instruction.address, label]
        return _candidate_nodes

    def mark(self, candidate_nodes: List[Node]) -> None:
        for node in candidate_nodes:
            node.mark_as_candidate()
            while node is not None:
                node.mark()
                node = node.parent

    def unmark(self) -> None:
        stack = [self.root]
        while len(stack) > 0:
            node = stack.pop()
            node.unmark()
            for child in node.children:
                stack.append(child)

    @staticmethod
    def load(file: str) -> "Tree":
        with open(file, "rb") as f:
            tree: Tree = pickle.load(f)
            tree.unmark()
            return tree

    def dump(self, file: str) -> None:
        with open(file, "wb") as f:
            pickle.dump(self, f)

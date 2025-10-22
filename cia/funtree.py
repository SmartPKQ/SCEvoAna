from enum import Enum
from typing import Dict, Optional, Tuple, cast

from mythril.mythril import MythrilDisassembler
from slither.core.cfg.node import Node, NodeType
from slither.core.declarations import Function, FunctionContract

from bits import ir_node_to_evm_blocks, sol_contract_fun_name
from mse.tree import Tree

from .cia import change_impact_analyze


class FuntreeType(Enum):
    UNCHANGED = 0
    MODIFIED = 1
    ADDED = 2


class Funtree:
    def __init__(
        self, old_fun: Optional[Function], new_fun: Optional[Function]
    ) -> None:
        if new_fun is None:
            return
        self.fun = new_fun
        if old_fun is None:
            self.tree = Tree()
            self.type = FuntreeType.ADDED
        else:
            self.tree = Tree.load(sol_contract_fun_name(old_fun) + ".pkl")
            # self.tree = Tree()
            self.type = FuntreeType.UNCHANGED

            impacted_nodes = change_impact_analyze(old_fun, new_fun)
            # self.impacted_nodes = impacted_nodes
            candidate_nodes = self.tree.candidate_nodes(impacted_nodes)
            self.tree.mark(candidate_nodes)
            if impacted_nodes:
                self.type = FuntreeType.MODIFIED

        self.addr_to_nodelabel: Dict[int, Tuple[Node, str]] = {}
        for node in self.fun.nodes:
            if node.type in [NodeType.IF, NodeType.IFLOOP]:
                for son, label in [(node.son_true, "t"), (node.son_false, "f")]:
                    if son is not None:
                        i = -1 if son.type in [NodeType.ENDIF, NodeType.ENDLOOP] else 0
                        self.addr_to_nodelabel[
                            ir_node_to_evm_blocks(son)[i].start.address
                        ] = (son, label)

    def sol_file(self) -> str:
        return self.fun.source_mapping.filename.absolute

    def contract_name(self) -> str:
        return cast(FunctionContract, self.fun).contract.name

    def fun_hash(self) -> str:
        return MythrilDisassembler.hash_for_function_signature(self.fun.full_name)

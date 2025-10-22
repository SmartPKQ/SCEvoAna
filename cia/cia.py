from typing import List, Optional, Set, Tuple

from slither import Slither
from slither.core.cfg.node import Node, NodeType
from slither.core.declarations import Function


def get_label(father: Node, son: Node) -> str:
    label = "-"
    if father.type in [NodeType.IF, NodeType.IFLOOP]:
        label = "t" if son is father.son_true else "f"
    return label


def compare_node(node1: Node, node2: Node) -> bool:
    return str(node1) == str(node2)


def diff_cfg(old_fun: Function, new_fun: Function) -> Set[Node]:
    dangers: Set[Node] = set()
    safes: Set[Node] = set()

    def dfs(old_node: Node, new_node: Node) -> None:
        for old_son in old_node.sons:
            if old_son in safes:
                continue
            match = False  # is there a son `new_son` of `new_node` matching `old_son`
            old_label = get_label(old_node, old_son)
            for new_son in new_node.sons:
                new_label = get_label(new_node, new_son)
                if old_label != new_label or not compare_node(old_son, new_son):
                    continue
                match = True
                safes.add(old_son)
                dfs(old_son, new_son)
                break
            if not match:
                dangers.add(old_son)

    if old_fun.entry_point is not None and new_fun.entry_point is not None:
        dfs(old_fun.entry_point, new_fun.entry_point)
    return dangers


def change_impact_analyze(
    old_fun: Function, new_fun: Function
) -> Set[Tuple[Node, str]]:
    impacted_nodes: Set[Tuple[Node, str]] = set()
    visited_nodes: Set[Node] = set()

    def dfs(node: Node) -> None:
        visited_nodes.add(node)
        for father in node.fathers:
            if father.type in [NodeType.IF, NodeType.IFLOOP]:
                impacted_nodes.add((father, get_label(father, node)))
            elif father not in visited_nodes:
                dfs(father)

    dangers = diff_cfg(old_fun, new_fun)
    for danger in dangers:
        visited_nodes = set()
        dfs(danger)
    return impacted_nodes


from .funtree import Funtree, FuntreeType


def delta_analyze(
    old_slither: Optional[Slither], new_slither: Optional[Slither]
) -> Tuple[List[Funtree], List[Funtree], List[Funtree]]:
    unchanged_funs: List[Funtree] = []
    modified_funs: List[Funtree] = []
    added_funs: List[Funtree] = []
    if new_slither is None:
        return unchanged_funs, modified_funs, added_funs
    if old_slither is None:
        for new_contract in new_slither.contracts_derived:
            added_funs += [
                Funtree(None, new_fun) for new_fun in new_contract.functions_declared
            ]
        return unchanged_funs, modified_funs, added_funs
    old_contracts = {
        old_contract.name: old_contract
        for old_contract in old_slither.contracts_derived
    }
    for new_contract in new_slither.contracts_derived:
        if new_contract.name not in old_contracts:
            added_funs += [
                Funtree(None, new_fun) for new_fun in new_contract.functions_declared
            ]
            continue
        old_contract = old_contracts[new_contract.name]
        old_funs = {
            old_fun.full_name: old_fun for old_fun in old_contract.functions_declared
        }
        for new_fun in new_contract.functions_declared:
            if new_fun.full_name not in old_funs:
                added_funs += [Funtree(None, new_fun)]
                continue
            old_fun = old_funs[new_fun.full_name]
            fun = Funtree(old_fun, new_fun)
            if fun.type is FuntreeType.UNCHANGED:
                unchanged_funs += [fun]
            elif fun.type is FuntreeType.MODIFIED:
                modified_funs += [fun]
    return unchanged_funs, modified_funs, added_funs

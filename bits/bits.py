from typing import Dict, List, Optional, cast

from mythril.solidity.soliditycontract import SolidityContract, get_contracts_from_file
from slither.core.cfg.node import Node
from slither.core.declarations import Function, FunctionContract

from .evm import EvmBlock, EvmCFG, EvmInstruction
from .whichsolc import which_solc

_solidity_contract_pool: Dict[str, Dict[str, SolidityContract]] = {}
_evm_cfg_pool: Dict[str, Dict[str, EvmCFG]] = {}


def compile_to_solidity_contracts(
    sol_file: str, contract_name: Optional[str] = None
) -> List[SolidityContract]:
    if sol_file not in _solidity_contract_pool:
        _solidity_contract_pool[sol_file] = {}
        for contract in get_contracts_from_file(
            sol_file, solc_settings_json=None, solc_binary=which_solc(sol_file)
        ):
            _solidity_contract_pool[sol_file][contract.name] = contract
    return (
        [_solidity_contract_pool[sol_file][contract_name]]
        if contract_name in _solidity_contract_pool[sol_file]
        else list(_solidity_contract_pool[sol_file].values())
    )


def ir_node_to_evm_blocks(node: Node) -> List[EvmBlock]:
    sol_file: str = node.source_mapping.filename.absolute
    contract_name: str = cast(FunctionContract, node.function).contract.name

    contract = compile_to_solidity_contracts(sol_file, contract_name)[0]

    if sol_file not in _evm_cfg_pool:
        _evm_cfg_pool[sol_file] = {}
        for contract in _solidity_contract_pool[sol_file].values():
            _evm_cfg_pool[sol_file][contract.name] = EvmCFG(
                EvmInstruction(**i) for i in contract.disassembly.instruction_list
            )
    cfg = _evm_cfg_pool[sol_file][contract_name]

    blocks: Dict[int, EvmBlock] = {}
    for i, mapping in enumerate(contract.mappings):
        s = int(mapping.offset)
        l = int(mapping.length)
        f = int(mapping.solidity_file_idx)
        if (
            f != -1
            and node.source_mapping.start <= s
            and s + l <= node.source_mapping.end
        ):
            addr = contract.disassembly.instruction_list[i]["address"]
            if addr in cfg.basic_blocks:
                block = cfg.basic_blocks[addr]
                blocks[block.start.address] = block
    return list(blocks.values())


def sol_contract_fun_name(fun: Function) -> str:
    sol_file = fun.source_mapping.filename.absolute
    if sol_file.endswith(".sol"):
        sol_file = sol_file[:-4]
    contract_name = cast(FunctionContract, fun).contract.name
    fun_name = fun.full_name
    return f"{sol_file}.{contract_name}.{fun_name}"

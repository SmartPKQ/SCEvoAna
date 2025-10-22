import logging
from argparse import Namespace
from typing import Dict, List, Optional, Tuple

from mythril.mythril import MythrilAnalyzer, MythrilDisassembler
from slither import Slither
from slither.exceptions import SlitherError

from bits.bits import compile_to_solidity_contracts
from bits.whichsolc import which_solc
from cia import delta_analyze
from cia.funtree import Funtree, FuntreeType


def init_slither(sol_file: str) -> Slither:
    return Slither(sol_file, solc=which_solc(sol_file), solc_args="--optimize")


logging.getLogger("mythril").setLevel(logging.DEBUG)
result: Dict[str, Tuple[List[Funtree], List[Funtree], List[Funtree]]] = {}
exceptions: Dict[str, List[Exception]] = {}


def fire_mythril(funtree: Funtree) -> None:
    args = Namespace(
        max_depth=128,
        call_depth_limit=3,
        strategy="dfs",
        transaction_sequences=[[funtree.fun_hash()]],
        loop_bound=5,
        transaction_count=1,
        execution_timeout=86400,
        solver_timeout=10000,
        create_timeout=10,
        parallel_solving=funtree.type is FuntreeType.MODIFIED,
        solver_log=None,
        no_onchain_data=True,
        pruning_factor=1,
        unconstrained_storage=True,
        enable_iprof=False,
        disable_dependency_pruning=True,
        enable_coverage_strategy=False,
        enable_mutation_pruner=False,
        custom_modules_directory=None,
    )
    disassembler = MythrilDisassembler()
    disassembler.contracts += compile_to_solidity_contracts(
        funtree.sol_file(), funtree.contract_name()
    )
    analyzer = MythrilAnalyzer(
        strategy=args.strategy,
        disassembler=disassembler,
        address="0x0000000000000000000000000000000000000000",
        cmd_args=args,
    )
    report = analyzer.fire_lasers(
        transaction_count=args.transaction_count, funtree=funtree
    )


def g(sol_files: List[str]) -> None:
    global result
    global exceptions
    prev_slither: Optional[Slither] = None
    for curr_sol_file in sol_files:
        print(curr_sol_file)
        try:
            curr_slither = init_slither(curr_sol_file)
            unchanged_funs, modified_funs, added_funs = delta_analyze(
                prev_slither, curr_slither
            )
            if modified_funs or added_funs:
                result[curr_sol_file] = unchanged_funs, modified_funs, added_funs
            # for added_fun in added_funs:
            #     print(sol_contract_fun_name(added_fun.fun))
            #     fire_mythril(added_fun)
            # for modified_fun in modified_funs:
            #     print(sol_contract_fun_name(modified_fun.fun))
            #     fire_mythril(modified_fun)
            prev_slither = curr_slither
        except SlitherError as e:
            print(e)
        except Exception as e:
            print(e)
            exceptions.setdefault(curr_sol_file, []).append(e)


def main() -> None:
    import sys

    _, input_file, *_ = sys.argv

    # sol_files = ["../test/fact.sol", "../test/fact1.sol"]
    # sol_files = [os.path.realpath(_) for _ in sol_files]
    # g(sol_files)
    # return
    vers = {}
    with open(input_file) as f:
        for line in f:
            path, ver, _ = line.split("~")
            path = path.rstrip(".")
            ver = int(ver)
            if path not in vers:
                vers[path] = []
            vers[path] += [ver]
    for path in vers:
        vers[path] = sorted(vers[path])
    for path in vers:
        sol_files = [f"{path}.~{ver}~.sol" for ver in vers[path]]
        g(sol_files)


if __name__ == "__main__":
    main()

import logging
from argparse import Namespace
from typing import List, Optional

from mythril.analysis.report import Report
from mythril.mythril import MythrilAnalyzer, MythrilDisassembler
from slither import Slither
from slither.exceptions import SlitherError

from bits import compile_to_solidity_contracts, sol_contract_fun_name
from bits.whichsolc import which_solc
from cia import delta_analyze
from cia.funtree import Funtree, FuntreeType


def init_slither(sol_file: str) -> Slither:
    return Slither(sol_file, solc=which_solc(sol_file), solc_args="--optimize")


logging.getLogger("mythril").setLevel(logging.ERROR)


def fire_mythril(funtree: Funtree) -> Report:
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
    return report


def g(sol_files: List[str]) -> bool: # sol_files: 修改前后的两个 sol 文件
    ok = True
    prev_slither: Optional[Slither] = None
    for curr_sol_file in sol_files:
        print(curr_sol_file)
        try:
            curr_slither = init_slither(curr_sol_file)
            unchanged_funs, modified_funs, added_funs = delta_analyze( # delta_analyze delta 分析模块
                prev_slither, curr_slither
            )
            for added_fun in added_funs:
                print(f"added_fun {sol_contract_fun_name(added_fun.fun)}")
                # fire_mythril(added_fun) # 对新增的函数进行全量符号执行，会输出 mse 树
            for modified_fun in modified_funs:
                print(f"modified_fun {sol_contract_fun_name(modified_fun.fun)}")
                # fire_mythril(modified_fun) # 对修改的函数进行增量符号执行，会加载上面保存的 mse 树
            prev_slither = curr_slither
        except SlitherError as e:
            ok = False
            print(e)
        except Exception as e:
            ok = False
            print(e)
    return ok


def main() -> None:
    import csv
    import sys

    _, input_file, output_file, *_ = sys.argv
    ok_version_pairs = []
    with open(input_file) as f:
        for addr, vern in csv.reader(f):
            vern = int(vern)
            for i in range(1, vern, 2):
                sol_files = [
                    f"/data/lpy/mse/vers/a23187-openzeppelin/tmp/{addr}.{i}.sol",
                    f"/data/lpy/mse/vers/a23187-openzeppelin/tmp/{addr}.{i + 1}.sol",
                ]
                if g(sol_files[1:]) and g(sol_files):
                    ok_version_pairs += [(addr, i, i + 1)]
    with open(output_file, "w") as f:
        csv.writer(f, lineterminator="\n").writerows(ok_version_pairs)


if __name__ == "__main__":
    main()

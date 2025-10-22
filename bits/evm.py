from typing import Dict, Iterable, List, Optional


class EvmInstruction:
    END_INSTRUCTIONS = {
        "INVALID",
        "JUMP",
        "JUMPI",
        "RETURN",
        "REVERT",
        "SELFDESTRUCT",
        "STOP",
        "SUICIDE",
    }

    def __init__(
        self, address: int, opcode: str, argument: Optional[str] = None
    ) -> None:
        self.address = address
        self.opcode = opcode
        self.argument = argument


class EvmBlock:
    def __init__(self) -> None:
        self.instructions: List[EvmInstruction] = []

    @property
    def start(self) -> EvmInstruction:
        return self.instructions[0]

    @property
    def end(self) -> EvmInstruction:
        return self.instructions[-1]


class EvmCFG:
    def __init__(self, instructions: Iterable[EvmInstruction]) -> None:
        self.basic_blocks: Dict[int, EvmBlock] = {}
        self.build_basic_blocks(instructions)

    def build_basic_blocks(self, instructions: Iterable[EvmInstruction]) -> None:
        curr_basic_block = EvmBlock()
        for curr_instruction in instructions:
            if curr_instruction.opcode == "JUMPDEST":
                curr_basic_block = EvmBlock()

            curr_basic_block.instructions += [curr_instruction]
            self.basic_blocks[curr_instruction.address] = curr_basic_block

            if curr_instruction.opcode in EvmInstruction.END_INSTRUCTIONS:
                curr_basic_block = EvmBlock()

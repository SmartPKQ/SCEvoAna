def match(src_file: str, beg: int, end: int, res_file: str):
    """打印匹配源码 [beg, end) 的指令

    Parameters
    ----------
    src_file : str
    beg : int
    end : int
    res_file : str

    Returns
    -------
    None

    See Also
    ________
    https://docs.soliditylang.org/en/latest/internals/source_mappings.html
    """

    src = open(src_file).read()

    import json

    res = json.load(open(res_file))
    instructions = res["disassembly"]
    mappings = res["mappings"]

    for i, mapping in enumerate(mappings):
        s = int(mapping["s"])
        l = int(mapping["l"])
        f = int(mapping["f"])
        if beg <= s and s + l <= end:
            print(src[s : s + l], mappings[i])
            addr = instructions[i]["address"]
            opcode = instructions[i]["opcode"]
            if "argument" in instructions[i]:
                print(addr, opcode, instructions[i]["argument"])
            else:
                print(addr, opcode)

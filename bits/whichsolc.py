import os
import re
from typing import Dict, List, Optional

from semantic_version import NpmSpec, Version

solc_bins_dir = f"{os.path.dirname(os.path.realpath(__file__))}/solc_bins/"

all_solc_bins: Dict[str, str] = {
    solc_bin_file.split("-")[1]: solc_bins_dir + solc_bin_file
    for solc_bin_file in os.listdir(solc_bins_dir)
    if solc_bin_file.startswith("solc-")
}

all_solc_bin_versions: List[str] = sorted(all_solc_bins.keys())


def extract_version(sol_file: str) -> Optional[str]:
    version_line: Optional[str] = None
    with open(sol_file) as f:
        for line in f:
            if "pragma solidity" in line:
                version_line = line.strip()
                break
    if version_line is None:
        return None
    match = re.search(r"pragma solidity ([\d.^]*)", version_line)
    if match is None:
        return None
    version_spec = NpmSpec(match.group(1))
    for version in all_solc_bin_versions:
        if Version(version) in version_spec:
            return version
    return None


def which_solc(sol_file: str) -> str:
    version = extract_version(sol_file)
    return all_solc_bins[version] if version is not None else solc_bins_dir + "solc"

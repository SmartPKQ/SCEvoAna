#!/bin/bash

# pip install mythril
cd ../mythril/
pip install .
cd - &> /dev/null
rm -rf ../mythril/build/ ../mythril/mythril.egg-info/

# pip install memoise-mythril
pip install .
ln -s /home/a23187/projects/Ethereum-Smart-Contract/solc \
    /home/a23187/.local/lib/python3.8/site-packages/bits/solc_bins
rm -rf build/ memoise_mythril.egg-info/

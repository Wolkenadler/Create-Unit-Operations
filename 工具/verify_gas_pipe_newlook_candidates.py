# -*- coding: utf-8 -*-
"""
RETIRED (2026-12-28) -- candidate verification helper

The gas_pipe look was reskinned to mimic Create's fluid_pipe structure
(steel/teal gas palette) in 工具/gen_gas_pipe_mp.py.  This old-skin script
would only regenerate stale previews / old geometry, so it is kept as a
deprecation stub.

Use instead:
  python 工具/gen_gas_pipe_mp.py          # regenerate gas_pipe models/textures/blockstate
  python 工具/gen_gas_smart_pipe.py       # regenerate gas_smart_pipe models/textures
  python 工具/check_gas_pipe_uv.py        # model/texture/UV/state integrity
  python 工具/check_gas_pipe_zfight.py    # 70-state coplanar z-fight gate
"""
import sys

MSG = "verify_gas_pipe_newlook_candidates.py is retired (old skin). Run gen_gas_pipe_mp.py / check_gas_pipe_uv.py / check_gas_pipe_zfight.py instead."

if __name__ == "__main__":
    print(MSG)
    sys.exit(0)

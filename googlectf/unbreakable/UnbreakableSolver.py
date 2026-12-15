# Solve the challenge "unbreakable" with angr inside Ghidra
# @author gahyuncho
# @category MyScripts.Solver
# @keybinding Ctrl-Shift-F12
# @menupath Tools.UnbreakableSolver
# @toolbar
# @runtime PyGhidra

import logging

import angr
from angr import claripy  # angr 10부터 claripy가 angr 안에 포함됨

logging.getLogger("angr").setLevel("ERROR")

import sys

# Ghidra에서 실행하면 Ghidra가 열고 있는 바이너리 경로를,
# 터미널에서 실행하면 인자로 준 경로를 쓴다
try:
    program_path = str(getProgramFile())
except NameError:
    program_path = sys.argv[1] if len(sys.argv) > 1 else "./unbreakable"

START = 0x4005bd     # main에서 strncpy 끝난 직후 (체크 함수 호출 직전)
KEY_ADDR = 0x6042c0  # strncpy가 키를 복사해 두는 곳
KEY_LEN = 0x33       # 실제 검사 범위 0x6042c0~0x6042f2 (51바이트, XREF 기준)
FIND = 0x400830      # "Thank you - product activated!" 출력
AVOID = 0x400850     # "Product activation failure" 출력

proj = angr.Project(program_path, auto_load_libs=False)

# 1) 키를 "아직 모르는 값(심볼)"으로 만든다
my_argv1 = claripy.BVS("my_argv1", KEY_LEN * 8)

# 2) strncpy 직후 상태에서 시작하고, 0x6042c0에 심볼 키를 직접 넣어둔다
#    (변수 이름을 state로 하면 Ghidra 스크립트 기본 변수 state와 충돌해서 init_state로 씀)
init_state = proj.factory.blank_state(addr=START, add_options={angr.options.LAZY_SOLVES})
init_state.memory.store(KEY_ADDR, my_argv1)

# 3) 키보드로 입력 가능한 문자만 쓰도록 제약 추가
for b in my_argv1.chop(8):
    init_state.solver.add(b >= 0x20, b <= 0x7e)

# 4) simulation manager로 성공 지점까지 탐색
simgr = proj.factory.simulation_manager(init_state)
simgr.explore(find=FIND, avoid=AVOID)
print(simgr)

# 5) 성공 경로에서 키 값 꺼내기
if simgr.found:
    key = simgr.found[0].solver.eval(my_argv1, cast_to=bytes)
    print("product-key: " + key.decode())
else:
    print("못 찾음")

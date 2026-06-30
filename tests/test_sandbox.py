import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.sandbox import run_code_in_sandbox

ok = run_code_in_sandbox("print('hello')")
assert ok["exit_code"] == 0 and "hello" in ok["output"]

bad = run_code_in_sandbox("1/0")
assert bad["exit_code"] != 0 and "ZeroDivisionError" in bad["output"]

print("sandbox ok")

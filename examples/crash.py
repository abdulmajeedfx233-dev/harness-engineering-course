"""What happens when nobody catches a tool's error."""
from agent.tools.fs import Workspace

files = Workspace(".")
print("step 1: the model asks for shop/refund.py")
print(files.read_file("shop/refund.py"))
print("step 2: never reached")

"""Nobody left behind: how many of OUR server programs run before, during and after.

Counted by the command line of our own modules only. Only the numbers are printed."""
from agent.mcp.client import open_server
from examples import four_faults
from examples._procs import running


def main():
    print("our server programs before the run:", running())
    with open_server("orders") as server:
        server.call("get_order", {"order": 1042})
        print("during (one server open):", running())
    print("after a clean close:", running())
    for fault, label in four_faults.FAULTS:
        four_faults.ask_through_registry(fault)
    print("after all four faults of four_faults:", running())


if __name__ == "__main__":
    main()

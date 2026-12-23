"""A late answer. The server is slow on order 1041 (we arranged it: three seconds).

We give up after two seconds and ask for 1042. Our real client closes a server that does not
answer in time, so here both clients are told to keep the line open after giving up. Then a
late answer is really waiting in the tray when the next question goes out.
Timed: take it on a quiet PC. It prints its own seconds."""
import json
import queue
import time

from agent.mcp.client import Server, ServerFailed

WORDS = ["python", "-m", "examples._slow_server"]


class Keeps(Server):
    """Gives up on a slow question, but keeps the line open. WITH the number check."""

    def wait_for(self, number, limit):
        try:
            return super().wait_for(number, limit)
        except ServerFailed:
            return {"id": number, "result": {"gave up": True}}


class NoCheck(Keeps):
    """The same, but it takes the next line that arrives, whatever its number."""

    def wait_for(self, number, limit):
        try:
            return json.loads(self.lines.get(timeout=limit))
        except queue.Empty:
            return {"id": number, "result": {"gave up": True}}


def order_in(result):
    if "content" not in result:                # we gave up: no answer
        return None
    return json.loads(result["content"][0]["text"])["order"]


def run(kind, label):
    server = kind("orders", WORDS, seconds=2)
    print(label)
    server.start()                                # starting has its own, longer wait
    try:
        for number in (1041, 1042, 1043):
            began = time.monotonic()
            answer = server.ask("tools/call", name="get_order", arguments={"order": number})
            got = order_in(answer)
            seconds = time.monotonic() - began
            print(f"  asked {number}, got {got if got else 'nothing: gave up'}"
                  f"  ({seconds:.1f} seconds)")
            if number == 1041:                    # wait until the late answer is in the tray
                end = time.monotonic() + 8
                while server.lines.qsize() == 0 and time.monotonic() < end:
                    time.sleep(0.1)
        print(f"  answers put aside because their number was old: {server.aside}")
    finally:
        server.close()


def main():
    run(NoCheck, "without the number check:")
    print()
    run(Keeps, "with the number check:")


if __name__ == "__main__":
    main()

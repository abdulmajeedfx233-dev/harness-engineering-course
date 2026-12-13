"""Level 1 chat loop. The model only answers; the harness keeps everything else."""
import argparse

from agent.budget import BudgetExceeded, TokenBudget, estimate_tokens
from agent.messages import Conversation
from agent.model import ScriptExhausted, ScriptedModel
from agent.transcript import Transcript

SYSTEM_PROMPT = "You help maintain the example-shop code for example.com."

DEMO_ANSWERS = [
    "Nice to meet you, Sam.",
    "Your name is Sam.",
    "Order 1042 is three Example tees, 52.73 paid.",
]


def chat_turn(conv, model, user_text, budget=None, transcript=None):
    conv.add("user", user_text)
    request = conv.to_request()              # the WHOLE history, every time
    estimate = 0
    if budget:
        estimate = budget.check(request)     # BEFORE the call: nothing spent yet
    if transcript:
        transcript.log("request", {"messages": request})
    reply = model.complete(request)
    conv.add("assistant", reply.text)        # remember the reply for next time
    if budget:
        if reply.usage:                      # real numbers, if the provider sent them
            budget.record(reply.usage["input_tokens"], reply.usage["output_tokens"])
        else:                                # otherwise, our rough estimate
            budget.record(estimate, estimate_tokens(reply.text))
    if transcript:
        transcript.log("reply", {"text": reply.text, "stop_reason": reply.stop_reason})
    return reply


def make_parser():
    parser = argparse.ArgumentParser(description="Level 1 chat with a scripted model.")
    parser.add_argument("--budget", type=int, default=2000,
                        help="token limit for the whole run (estimated)")
    parser.add_argument("--transcript", default="runs/chat.jsonl",
                        help="where to append the log")
    return parser


def run(args, model=None, input_fn=input, print_fn=print):
    conv = Conversation(system=SYSTEM_PROMPT)
    if model is None:
        model = ScriptedModel(DEMO_ANSWERS)
    budget = TokenBudget(args.budget)
    transcript = Transcript(args.transcript)
    while True:
        try:
            text = input_fn("you> ")
        except EOFError:                     # input ran out (for example, a piped file)
            break
        if text.strip().lower() in ["", "quit", "exit"]:
            break
        try:
            reply = chat_turn(conv, model, text, budget, transcript)
        except (BudgetExceeded, ScriptExhausted) as err:
            print_fn(f"stopped: {err}")
            return 1
        print_fn(f"model> {reply.text}")
    print_fn(f"spent about {budget.spent} of {budget.limit} tokens")
    return 0


def main(argv=None):
    return run(make_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())

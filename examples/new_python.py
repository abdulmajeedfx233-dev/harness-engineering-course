"""Three bits of Python that Video 2 uses, each on its own."""


def greet(name):
    return "hello " + name


tools = {"greet": greet}            # a function stored in a dictionary
print(tools["greet"]("Sam"))        # look it up by name, then call it

args = {"name": "Sam"}
print(greet(**args))                # ** turns the dictionary into name="Sam"

try:
    print(tools["shout"])
except KeyError as err:
    print("no such tool:", err)     # handled: the program carries on

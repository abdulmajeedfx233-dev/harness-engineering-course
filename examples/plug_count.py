"""One plug instead of twelve: how many pieces do apps and systems need to meet?"""


def counts(apps, systems):
    """(pieces without an agreed plug, pieces with one)."""
    return apps * systems, apps + systems


def main():
    for apps, systems in ((3, 4), (10, 20), (1, 1)):
        alone, agreed = counts(apps, systems)
        print(f"{apps:>2} apps, {systems:>2} systems: {alone:>3} adapters on their own, "
              f"{agreed:>2} pieces with one agreed plug")
    print("One app and one system need 1 adapter, or 2 pieces:")
    print("for a single link that will never grow, a plain function is less work.")


if __name__ == "__main__":
    main()

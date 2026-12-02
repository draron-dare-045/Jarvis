"""Chat with Jarvis in the terminal:  python cli.py"""
from jarvis.brain import Brain


def main():
    brain = Brain()
    print(f"J.A.R.V.I.S. ({brain.mode} mode). Type 'exit' to quit.\n")
    while True:
        try:
            text = input("You: ")
        except (EOFError, KeyboardInterrupt):
            break
        if text.strip().lower() in ("exit", "quit", "bye"):
            break
        result = brain.respond(text)
        print(f"Jarvis: {result['reply']}")
        for a in result["actions"]:
            if a["type"] == "open_url":
                print(f"        -> {a['url']}")
    print("Goodbye.")


if __name__ == "__main__":
    main()

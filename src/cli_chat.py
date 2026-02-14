from src.chatbot import FAQChatbot


def main() -> None:
    bot = FAQChatbot()
    print("FAQ Chatbot CLI. Type 'exit' to quit.")
    while True:
        q = input("> ").strip()
        if not q:
            continue
        if q.lower() in {"exit", "quit"}:
            break
        out = bot.ask(q)
        print(out["answer"])
        print(f"[lang={out['language']} fallback={out['fallback_triggered']}]")


if __name__ == "__main__":
    main()

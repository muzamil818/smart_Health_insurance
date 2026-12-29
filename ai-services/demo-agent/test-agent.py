from agent import agent_reply

while True:
    question = input("\nYou: ").strip()

    if question.lower() in ["exit", "quit"]:
        break

    if not question:
        continue

    answer = agent_reply(question)

    print("\nAgent:", answer)
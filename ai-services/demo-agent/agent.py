
from tools import search_policy, rag

MODEL_NAME = "gemini-3.5-flash-lite"


def decide_action(question):
    """Decide whether the question needs policy retrieval."""

    prompt = f"""
You are the decision-maker for a health insurance AI agent.

Decide whether the user's question requires information
from the insurance policy.

Return exactly one word:
POLICY - if the question concerns coverage, eligibility,
limits, exclusions, documents, or insurance rules.
GENERAL - for greetings, introductions, or general conversation.

User question: {question}

Decision:
"""

    response = rag.gemini.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    decision = (response.text or "").strip().upper()

    if "POLICY" in decision:
        return "POLICY"

    return "GENERAL"


def agent_reply(question):
    """Main agent function."""

    action = decide_action(question)

    print(f"\n[Agent decision: {action}]")

    if action == "POLICY":

        print("[Agent tool: Searching insurance policy...]")

        chunks = search_policy(question)

        if not chunks:
            return (
                "I could not find sufficient information "
                "in the available insurance policy to answer "
                "that question."
            )

        answer = rag.ask_gemini(question, chunks)

        return answer

    else:

        prompt = f"""
You are a friendly Smart Health Insurance Assistant.

You can answer greetings and general conversational
questions.

Do not invent insurance policy information.
For policy-specific questions, use the policy retrieval tool.

User: {question}

Assistant:
"""

        response = rag.gemini.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        return response.text or "I could not generate a response."

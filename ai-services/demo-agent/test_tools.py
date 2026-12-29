from tools import search_policy

question = "What documents are required for hospitalization?"

results = search_policy(question)

print("\nRetrieved policy information:")

for item in results:
    print("-", item)
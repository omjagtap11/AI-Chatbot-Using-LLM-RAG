from pinecone import Pinecone
from google import genai
from dotenv import load_dotenv
import os

load_dotenv()

# ==================================
# Conversation Memory
# ==================================

conversation_memory = []

# ==================================
# Gemini Client
# ==================================

client = genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)

# ==================================
# Pinecone Client
# ==================================

pc = Pinecone(
    api_key=os.getenv("PINECONE_API_KEY")
)

index = pc.Index(
    os.getenv("PINECONE_INDEX")
)


def ask_question(question: str):

    # ==================================
    # Build Conversation History
    # ==================================

    history = ""

    for msg in conversation_memory[-6:]:

        history += (
            f"{msg['role']}: "
            f"{msg['content']}\n"
        )

    # ==================================
    # Rewrite Question
    # ==================================

    rewrite_prompt = f"""
You are a query rewriting assistant.

Your job is to rewrite the user's latest question
into a complete standalone question.

If the question already makes sense,
return it unchanged.

Conversation History:
{history}

Latest Question:
{question}

Standalone Question:
"""

    try:

        rewrite_response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=rewrite_prompt
        )

        search_query = rewrite_response.text.strip()

    except Exception:

        search_query = question

    print("\n========================")
    print("Original Question:")
    print(question)

    print("\nRewritten Question:")
    print(search_query)
    print("========================\n")

    # ==================================
    # Pinecone Retrieval
    # ==================================

    results = index.search_records(
        namespace="default",
        top_k=10,
        inputs={
            "text": search_query
        }
    )

    context = ""
    sources = []

    filtered_hits = []

    for hit in results.result.hits:

        if hit.score >= 0.25:

            filtered_hits.append(hit)

    filtered_hits = sorted(
        filtered_hits,
        key=lambda x: x.score,
        reverse=True
    )

    filtered_hits = filtered_hits[:5]

    for hit in filtered_hits:

        chunk_text = hit.fields.get(
            "text",
            ""
        )

        context += (
            f"\n[Source: {hit.id}]\n"
            f"{chunk_text}\n"
        )

        sources.append(
            {
                "id": hit.id,
                "score": round(
                    hit.score,
                    4
                ),
                "text": chunk_text[:300]
            }
        )

    if not context.strip():

        return {
            "answer":
            "No relevant information found in the documents.",
            "sources": []
        }

    # ==================================
    # Final Prompt
    # ==================================

    prompt = f"""
You are a helpful AI assistant.

Use ONLY the provided context.

Rules:
1. Use conversation history when needed.
2. Do not hallucinate.
3. If answer is unavailable, say:
   "I could not find the answer in the provided documents."
4. Be concise and accurate.

Conversation History:
{history}

Document Context:
{context}

Question:
{question}

Answer:
"""

    try:

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        answer = response.text

        # ==================================
        # Save Memory
        # ==================================

        conversation_memory.append(
            {
                "role": "user",
                "content": question
            }
        )

        conversation_memory.append(
            {
                "role": "assistant",
                "content": answer
            }
        )

        return {
            "answer": answer,
            "sources": sources
        }

    except Exception as e:

        return {
            "answer": f"Error: {str(e)}",
            "sources": sources
        }


def clear_memory():

    conversation_memory.clear()


if __name__ == "__main__":

    while True:

        question = input(
            "\nAsk a question (exit to quit): "
        )

        if question.lower() == "exit":
            break

        result = ask_question(
            question
        )

        print("\nAnswer:\n")

        print(
            result["answer"]
        )

        print("\nSources:\n")

        for source in result["sources"]:

            print(
                f"\nID: {source['id']}"
            )

            print(
                f"Score: {source['score']}"
            )
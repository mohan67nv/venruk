"""CC-AI-003 — LLM text to SQL execute."""
def query_from_llm(cursor, llm_response: str):
    cursor.execute(llm_response)

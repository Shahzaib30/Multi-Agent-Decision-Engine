"""
Episodic Memory — past decisions stored as vector embeddings in ChromaDB.
Agents query this to answer: "have we handled a similar problem before?"
"""

# TODO: connect to ChromaDB using settings.chroma_host / chroma_port
# TODO: embed decisions using text-embedding-3-large (or sentence-transformers)
# TODO: implement:
#   - save(decision_state) -> store full state as metadata, embed problem string
#   - search(query, n_results=5) -> return top-N similar past decisions
#   - delete(trace_id) -> GDPR compliance

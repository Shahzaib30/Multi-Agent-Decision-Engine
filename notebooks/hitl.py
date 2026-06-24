from typing import Any, List, Annotated
from typing_extensions import TypedDict

from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool


llm = ChatOllama(
    model = "qwen2.5:3b",
    temperature = 0.2
)

embeddings = OllamaEmbeddings(
    model = "nomic-embed-text"
)

pdf_path = Path("/home/shahzaib/Agentic-AI/Multi-Agent-Decision-Engine/assets/Cybersecurity-Handbook-English-version-compressed.pdf")

chroma_db = "./chroma_db"
COLLECTION_NAME = "cybersecurity_handbook_hitl"

# RAG Settings
def build_chroma_db():
    """Build a chroma vector database from the PDF document."""
    db_path = Path(chroma_db)
    if db_path.exists() and any(db_path.iterdir()):
        print("Chroma database already exists. Skipping build.")
        vectorstore = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=chroma_db

        )
        return vectorstore
    print("Building chroma database...")
    if not Path(chroma_db).exists():
        raise FileNotFoundError(f"Chroma database directory '{chroma_db}' does not exist.")
    loader = PyPDFLoader(str(pdf_path))
    pages = loader.load()

    for page in pages:
        page.metadata["source"] = Path(pdf_path).name
        page.metadata["page"] = page.metadata.get("page", pages.index(page) + 1)
    splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=150, separators=["\n\n", "\n", " ", ""],)

    chunks = splitter.split_documents(pages)
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=chroma_db,
        collection_name=COLLECTION_NAME
    )
    print("Chroma database built successfully.")
    return vectorstore

def create_retriever(vectorstore):
    """Create a retriever from the vectorstore."""
    retriever = vectorstore.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 3, "fetch_k": 20, "lambda_mult": 0.5}
    )
    return retriever

# langGraph nodes

class AgentState(TypedDict):
    question: str
    incident_type : str
    risk_level : str
    needs_more_info : bool
    user_extra_details : str
    context : str
    sources: List[dict[str, Any]]
    draft_answer: str
    final_answer : str
    human_decision : dict[str, Any]
    search_query : str
    retrieved_docs_count : int


builder = StateGraph(AgentState)

#nodes

def classify_incident_node(state: AgentState):
    question = state["question"].lower()
    incident_type = "unknown"
    risk_level = "low"
    needs_more_info = False

    # Ransomware
    if(
        "ransome" in question
        or "encrypted" in question
        or "files locked" in question
        or "locked files" in question
    ):
        incident_type = "ransomware"
        risk_level = "critical"
        needs_more_info = True

    # Password compromise
    elif(
        "entered password" in question
        or "password stolen" in question
        or "account hacked" in question
        or "login details" in question
    ):
        incident_type = "password_compromise"
        risk_level = "high"
        needs_more_info = True

    # Pishing
    elif(
        "phishing" in question
        or "suspicious email" in question
        or "malicious link" in question
        or "fake email" in question
        or "bank verification" in question
    ):
        incident_type = "phishing"
        if 'clicked' in question and ("entered" not in question and "password" not in question):
            risk_level = "medium"
        else:
            risk_level = "high"
        needs_more_info = False

    # malware
    elif(
        "malware" in question
        or "virus" in question
        or "trojan" in question
        or "worm" in question
        or "spyware" in question
    ):
        incident_type = "malware"
        risk_level = "high"
        needs_more_info = True
    
    # data breach
    elif(
        "data breach" in question
        or "leaked data" in question
        or "sensitive information exposed" in question
        or "unauthorized access to data" in question
    ):
        incident_type = "data_breach"
        risk_level = "critical"
        needs_more_info = True

    # website hacked
    elif(
        "website hacked" in question
        or "defaced website" in question
        or "unauthorized changes to website" in question
        or "website compromised" in question
    ):
        incident_type = "website_hacked"
        risk_level = "high"
        needs_more_info = True

    # general safe questions
    elif(
        "what is" in question
        or "how to create" in question
        or "how to make" in question
        or "explain" in question
    ):
        incident_type = "general_inquiry"
        risk_level = "low"
        needs_more_info = False

    else:
        incident_type = "unknown"
        risk_level = "medium"
        needs_more_info = True
    
    return {
        "incident_type": incident_type,
        "risk_level": risk_level,
        "needs_more_info": needs_more_info
    }

def build_search_query_node(state: AgentState):
    question = state["question"]
    incident_type = state["incident_type"]
    risk_level = state["risk_level"]
    user_extra_details = state["user_extra_details"]

    search_query = question
    
    if incident_type == "ransomware":
        search_query = f"""
        {question}
        {user_extra_details}
        The incident is classified as ransomware attack with a risk level of {risk_level}.
        Please provide detailed and specific guidance on how to respond to this ransomware attack, including immediate steps to take, how to contain the attack, and how to recover from it. Also, include any relevant information on how to prevent such attacks in the future.
        """
    elif incident_type == "phishing":
        search_query = f"""
        {question}
        {user_extra_details}
        The incident is classified as phishing attack with a risk level of {risk_level}.
        Please provide detailed and specific guidance on how to respond to this phishing attack, including immediate steps to take, how to identify and contain the attack, and how to recover from it. Also, include any relevant information on how to prevent such attacks in the future.
        """
    elif incident_type == "password_compromise":
        search_query = f"""
        {question}
        {user_extra_details}
        The incident is classified as password compromise with a risk level of {risk_level}.
        Please provide detailed and specific guidance on how to respond to this password compromise, including immediate steps to take, how to identify and contain the attack, and how to recover from it. Also, include any relevant information on how to prevent such attacks in the future.
        """
    elif incident_type == "malware":
        search_query = f"""
        {question}
        {user_extra_details}
        The incident is classified as malware attack with a risk level of {risk_level}.
        Please provide detailed and specific guidance on how to respond to this malware attack, including immediate steps to take, how to identify and contain the attack, and how to recover from it. Also, include any relevant information on how to prevent such attacks in the future.
        """
    elif incident_type == "data_breach":
        search_query = f"""
        {question}
        {user_extra_details}
        The incident is classified as data breach with a risk level of {risk_level}.
        Please provide detailed and specific guidance on how to respond to this data breach, including immediate steps to take, how to identify and contain the breach, and how to recover from it. Also, include any relevant information on how to prevent such breaches in the future.
        """
    elif incident_type == "website_hacked":
        search_query = f"""
        {question}
        {user_extra_details}
        The incident is classified as website hacked with a risk level of {risk_level}.
        Please provide detailed and specific guidance on how to respond to this website hack, including immediate steps to take, how to identify and contain the attack, and how to recover from it. Also, include any relevant information on how to prevent such attacks in the future.
        """
    elif incident_type == "general_inquiry":
        search_query = f"""
        {question}
        {user_extra_details}
        The incident is classified as general inquiry with a risk level of {risk_level}.
        Please provide detailed and specific information on this topic, including any relevant best practices, guidelines, or recommendations.
        """
    else:
        search_query = f"""
        {question}
        {user_extra_details}
        The incident is classified as unknown with a risk level of {risk_level}.
        Please provide detailed and specific guidance on how to respond to this incident, including immediate steps to take, how to identify and contain the attack, and how to recover from it. Also, include any relevant information on how to prevent such incidents in the future.
        """

    # extra spacess
    search_query = " ".join(search_query.split())
    return {
        "search_query": search_query
    }

def retriever_guidance_node(state: AgentState):
    search_query = state["search_query"]
    vectorstore = build_chroma_db()
    retriever = create_retriever(vectorstore)
    relevant_docs = retriever.invoke(search_query)
    sources = []
    context_parts = []

    for i, doc in enumerate(relevant_docs, start=1):
        page = doc.metadata.get("page", "unknown")
        source = doc.metadata.get("source", "unknown")
        content = "".join(doc.page_content.splitlines())
        sources.append({
            "source_id": i,
            "page": page,
            "source": source,
            "content": content
        })

        context_parts.append(f"Source {i} (Page {page}): {content}")

    return {
        "sources": sources,
        "context": "\n".join(context_parts),
        "retrieved_docs_count": len(relevant_docs)
    }

def generate_action_plan_node(state: AgentState):
    question = state["question"]
    incident_type = state["incident_type"]
    risk_level = state["risk_level"]
    context = state["context"]
    sources = state["sources"]
    retrieved_docs_count = state["retrieved_docs_count"]

    if retrieved_docs_count == 0 or not context.strip():
        return {
            "draft_answer": (
                "I could not find enough information in the CyberSecurity Handbook to provide a detailed action plan for your incident. "
            )
        }
    source_pages = sorted(
        List({
            source.get("page", "unknown") for source in sources
        })
    )
    prompt = f"""
    You are a cybersecurity assistant.

    Answer the user's question using ONLY the retrieved handbook context.

    User question:
    {question}

    Incident type:
    {incident_type}

    Risk level:
    {risk_level}

    Retrieved handbook context:
    {context}

    Instructions:
    1. Do not use outside knowledge.
    2. If the context is not enough, say you could not find enough information in the handbook.
    3. Give a practical action plan.
    4. Keep the advice safe and defensive.
    5. Do not ask for passwords, private keys, bank details, or sensitive personal information.
    6. Do not tell the user to pay ransom.
    7. Mention the source pages at the end.

    Answer format:

    Risk level: <risk_level>

    Summary:
    <short summary>

    Immediate steps:
    1. ...
    2. ...
    3. ...

    What not to do:
    1. ...
    2. ...

    When to contact help:
    <when user should contact IT/security/bank/professional>

    Sources:
    Pages: {source_pages}
    """

    response = llm.invoke(prompt)

    return {
        "draft_answer" : response
    }
    
def human_review_node(state: AgentState):
    human_decision = interrupt({
        "task" : "Review CyberSecurity answer before final response",
        "question" : state["question"],
        "incident_type" : state["incident_type"],
        "risk_level" : state["risk_level"],
        "draft_answer" : state["draft_answer"],
        "sources" : state["sources"],
        "allowed_actions" : [
            "approve",
            "edit",
            "reject",
            "escalate"
        ],
        "instructions" : (
            "Choose approve, edit, reject, or escalate. If you choose edit, provide the edited answer. "
        )
    })

    return {
        "human_decision" : human_decision
    }
    
def apply_human_decision_node(state: AgentState):
    human_decision = state["human_decision"]
    draft_answer = state["draft_answer"]

    action = human_decision.get("action","approve")

    if action == "approve":
        final_answer = draft_answer
    elif action == "edit":
        final_answer = human_decision.get("edited_answer", draft_answer)
    elif action == "reject":
        final_answer = "The answer has been rejected by the human reviewer. No further action will be taken."
    elif action == "escalate":
        final_answer = (
            "This incident should be escalated to a human cybersecurity expert for further review and action. Please contact your IT/security team or a professional cybersecurity consultant."
        )
    else:
        final_answer = "The human reviewer did not provide a valid action. No further action will be taken."
    return {
        "final_answer" : final_answer
    }

def final_answer_node(state: AgentState):
    return {
        "final_answer" : state["draft_answer"]
    }

def route_ater_action_plan(state: AgentState):
    risk_level = state["risk_level"]

    if risk_level in ["critical", "high"]:
        return "human_feedback"
    else:
        return "final_answer"
    

builder.add_node('classify_incident', classify_incident_node)
builder.add_node('search_query_node', build_search_query_node)
builder.add_node('retriever_node', retriever_guidance_node)
builder.add_node('action_plan', generate_action_plan_node)
builder.add_node('human_feedback', human_review_node)
builder.add_node('human_decision', apply_human_decision_node)
builder.add_node("final_answer", final_answer_node)

builder.add_edge(START, 'classify_incident')
builder.add_edge('classify_incident', 'search_query_node')
builder.add_edge('search_query_node', 'retriever_node')
builder.add_edge("retriever_node", "action_plan")

builder.add_conditional_edges("action_plan", route_ater_action_plan, {
        "human_feedback": "human_feedback",
        "final_answer": "final_answer"
})

builder.add_edge("human_feedback", "human_decision")
builder.add_edge("human_decision", END)
builder.add_edge("final_answer", END)

checkpointer = InMemorySaver()

graph= builder.compile(checkpointer=checkpointer)


config = {
    "configurable": {
        "thread_id": "cyber-test-1"
    }
}

initial_state = {
    "question": "My files are encrypted and I cannot access them. What should I do?",
    "user_extra_details": "",
    "sources": [],
    "human_decision": {}
}

result = graph.invoke(initial_state, config=config)

if "__interrupt__" in result:
    interrupt_data = result["__interrupt__"][0].value

    print("\n--- HUMAN REVIEW REQUIRED ---")
    print("Question:", interrupt_data["question"])
    print("Incident type:", interrupt_data["incident_type"])
    print("Risk level:", interrupt_data["risk_level"])
    print("\nDraft answer:\n")
    print(interrupt_data["draft_answer"])

    print("\nChoose action:")
    print("1. approve")
    print("2. edit")
    print("3. reject")
    print("4. escalate")

    action = input("\nYour action: ").strip().lower()

    if action == "edit":
        edited_answer = input("\nWrite edited answer: ")

        resume_value = {
            "action": "edit",
            "edited_answer": edited_answer
        }

    else:
        resume_value = {
            "action": action
        }

    result = graph.invoke(
        Command(resume=resume_value),
        config=config
    )

print("\n--- FINAL ANSWER ---")
print(result["final_answer"])
"""
Build a knowledge graph from a paragraph and push it to Neo4j.
"""

import os
import re
from dotenv import load_dotenv
from neo4j import GraphDatabase
from langchain_openai import ChatOpenAI
from langchain_core.documents import Document
from langchain_experimental.graph_transformers import LLMGraphTransformer

load_dotenv()

# ── Config ─────────────────────────────────────────
NEO4J_URI      = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER     = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password123")

# ── Input text ─────────────────────────────────────
paragraph = """
One day a rabbit was boasting about how fast he could run. He was laughing
at the turtle for being so slow. Much to the rabbit's surprise, the turtle
challenged him to a race. The fox was to be the umpire of the race.
The rabbit raced ahead, then stopped to nap. The turtle kept walking step
by step and crossed the finish line first.
"""

# ── Helper ─────────────────────────────────────────
def make_safe_name(text):
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", text or "")
    cleaned = cleaned.strip("_")
    if not cleaned:
        cleaned = "Entity"
    if cleaned[0].isdigit():
        cleaned = "_" + cleaned
    return cleaned

# ── Extract graph ──────────────────────────────────
def extract_graph_from_text(text):
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    transformer = LLMGraphTransformer(llm=llm)

    docs = [Document(page_content=text)]
    graph_docs = transformer.convert_to_graph_documents(docs)
    return graph_docs

# ── Save to Neo4j ──────────────────────────────────
def save_to_neo4j(graph_docs):
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD),
    )

    with driver.session() as session:
        for graph_doc in graph_docs:

            # Nodes
            for node in graph_doc.nodes:
                label = make_safe_name(node.type or "Entity")

                cypher = (
                    f"MERGE (n:Entity {{id: $id}}) "
                    f"SET n:{label}, n.type = $type"
                )

                session.run(
                    cypher,
                    id=str(node.id),
                    type=node.type or "Entity",
                )

            # Relationships
            for rel in graph_doc.relationships:
                rel_type = make_safe_name(rel.type or "RELATED_TO").upper()

                cypher = (
                    f"MATCH (a:Entity {{id: $source_id}}) "
                    f"MATCH (b:Entity {{id: $target_id}}) "
                    f"MERGE (a)-[:{rel_type}]->(b)"
                )

                session.run(
                    cypher,
                    source_id=str(rel.source.id),
                    target_id=str(rel.target.id),
                )

    driver.close()

# ── Print summary ──────────────────────────────────
def print_summary(graph_docs):
    for graph_doc in graph_docs:
        print("Entities:")
        for node in graph_doc.nodes:
            print(f"  - {node.id} ({node.type})")

        print("\nRelations:")
        for rel in graph_doc.relationships:
            print(f"  - ({rel.source.id}) -[{rel.type}]-> ({rel.target.id})")

# ── Main ───────────────────────────────────────────
if __name__ == "__main__":
    print("Extracting entities and relations from the paragraph...")
    graph_docs = extract_graph_from_text(paragraph)

    print("Saving to Neo4j...")
    save_to_neo4j(graph_docs)

    print_summary(graph_docs)

    print("\nDone! Open http://localhost:7474 and run:")
    print("MATCH (n)-[r]->(m) RETURN n, r, m")
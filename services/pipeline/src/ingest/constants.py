BATCH = 500                 # messages per database batch
GRAPH_BATCH = 2000          # rows per Neo4j UNWIND
EMBED_BATCH = 100           # texts per embeddings call
LLM_CONCURRENCY = 8         # parallel Gemini NER calls
MAX_ENTITIES_PER_MESSAGE = 15
BODY_CHARS_FOR_NER = 4000
BODY_CHARS_FOR_EMBED = 3000
ENTITY_KINDS = ("PERSON", "ORG", "GPE", "MONEY", "PRODUCT", "EVENT", "LAW")

import os
try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams, PointStruct
    from sentence_transformers import SentenceTransformer
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False

class MemoryService:
    def __init__(self):
        self.client = None
        self.encoder = None
        self.collection_name = "nova_ai_memories"
        
        if QDRANT_AVAILABLE:
            try:
                # Initialize Qdrant and SentenceTransformer
                qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
                self.client = QdrantClient(url=qdrant_url)
                self.encoder = SentenceTransformer("all-MiniLM-L6-v2")
                
                # Check / Create Collection
                collections = self.client.get_collections().collections
                exists = any(c.name == self.collection_name for c in collections)
                if not exists:
                    self.client.create_collection(
                        collection_name=self.collection_name,
                        vectors_config=VectorParams(size=384, distance=Distance.COSINE)
                    )
            except Exception as e:
                print(f"Failed to connect to Qdrant: {e}")

    def save_memory(self, memory_id: str, content: str, metadata: dict = None):
        if QDRANT_AVAILABLE and self.client and self.encoder:
            try:
                vector = self.encoder.encode(content).tolist()
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=[
                        PointStruct(
                            id=memory_id,
                            vector=vector,
                            payload={"content": content, **(metadata or {})}
                        )
                    ]
                )
                print(f"Memory saved: {memory_id}")
            except Exception as e:
                print(f"Qdrant save failed: {e}")

    def search_memory(self, query: str, limit: int = 3) -> list:
        if QDRANT_AVAILABLE and self.client and self.encoder:
            try:
                vector = self.encoder.encode(query).tolist()
                results = self.client.search(
                    collection_name=self.collection_name,
                    query_vector=vector,
                    limit=limit
                )
                return [hit.payload for hit in results]
            except Exception as e:
                print(f"Qdrant search failed: {e}")
                return []
        return []

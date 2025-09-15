import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from app.core.config import settings
from app.services.text_processor import TextChunk


class VectorStoreService:
    def __init__(self):
        self.persist_directory = settings.chroma_persist_directory
        self.collection_name = "shakespeare_works"

        # Initialize embeddings
        self.embeddings = OpenAIEmbeddings(
            model=settings.embedding_model, openai_api_key=settings.openai_api_key
        )

        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(anonymized_telemetry=False, allow_reset=True),
        )

        # Initialize or get collection
        self.setup_collection()

    def setup_collection(self):
        """Setup or get existing collection"""
        print(f"ChromaDB persist directory: {self.persist_directory}")
        try:
            # Check if collection exists
            collections = [c.name for c in self.client.list_collections()]
            print(f"Available collections: {collections}")
            if self.collection_name in collections:
                self.collection = self.client.get_collection(self.collection_name)
                collection_count = self.collection.count()
                print(
                    f"Using existing collection: {self.collection_name} with {collection_count} documents"
                )
            else:
                self.collection = self.client.create_collection(
                    name=self.collection_name, metadata={"hnsw:space": "cosine"}
                )
                print(f"Created new collection: {self.collection_name}")
        except Exception as e:
            print(f"Error setting up collection: {e}")
            self.collection = self.client.create_collection(
                name=self.collection_name, metadata={"hnsw:space": "cosine"}
            )
            print(f"Created new collection: {self.collection_name}")

    def add_chunks(self, chunks: List[TextChunk], batch_size: int = 100):
        """Add text chunks to vector store"""
        documents = []
        metadatas = []
        ids = []

        for chunk in chunks:
            documents.append(chunk.content)
            metadatas.append(chunk.metadata)
            ids.append(chunk.chunk_id)

        # Process in batches
        total_chunks = len(chunks)
        for i in range(0, total_chunks, batch_size):
            batch_end = min(i + batch_size, total_chunks)
            batch_docs = documents[i:batch_end]
            batch_meta = metadatas[i:batch_end]
            batch_ids = ids[i:batch_end]

            # Get embeddings
            embeddings = self.embeddings.embed_documents(batch_docs)

            # Add to collection
            self.collection.add(
                documents=batch_docs,
                embeddings=embeddings,
                metadatas=batch_meta,
                ids=batch_ids,
            )

            print(
                f"Added batch {i//batch_size + 1}/{(total_chunks + batch_size - 1)//batch_size}"
            )

        print(f"Successfully added {total_chunks} chunks to vector store")

    def search(
        self, query: str, k: int = 5, filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar chunks"""
        # Get query embedding
        query_embedding = self.embeddings.embed_query(query)

        # Build filter
        where_clause = None
        if filter_dict:
            where_clause = {
                "$and": [{key: {"$eq": value}} for key, value in filter_dict.items()]
            }

        # Search
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where=where_clause,
            include=["documents", "metadatas", "distances"],
        )

        # Format results
        formatted_results = []
        for i in range(len(results["ids"][0])):
            formatted_results.append(
                {
                    "chunk_id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "score": 1
                    - results["distances"][0][i],  # Convert distance to similarity
                }
            )

        return formatted_results

    def get_langchain_retriever(self, k: int = 5):
        """Get a LangChain-compatible retriever"""
        vectorstore = Chroma(
            client=self.client,
            collection_name=self.collection_name,
            embedding_function=self.embeddings,
        )
        return vectorstore.as_retriever(search_kwargs={"k": k})

    def delete_collection(self):
        """Delete the entire collection"""
        self.client.delete_collection(self.collection_name)
        print(f"Deleted collection: {self.collection_name}")

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the collection"""
        count = self.collection.count()

        # Get sample of metadata to understand content
        sample = self.collection.get(limit=10, include=["metadatas"])

        work_types = {}
        work_titles = set()

        if sample and sample["metadatas"]:
            for metadata in sample["metadatas"]:
                work_type = metadata.get("work_type", "unknown")
                work_types[work_type] = work_types.get(work_type, 0) + 1
                work_titles.add(metadata.get("work_title", "unknown"))

        return {
            "total_chunks": count,
            "work_types_sample": work_types,
            "work_titles_sample": list(work_titles)[:10],
        }

    def search_by_character(
        self, character_name: str, k: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for chunks containing specific character"""
        # This would search metadata for character mentions
        results = self.collection.get(
            where={"characters": {"$contains": character_name}},
            limit=k,
            include=["documents", "metadatas"],
        )

        formatted_results = []
        if results and results["ids"]:
            for i in range(len(results["ids"])):
                formatted_results.append(
                    {
                        "chunk_id": results["ids"][i],
                        "content": results["documents"][i],
                        "metadata": results["metadatas"][i],
                    }
                )

        return formatted_results

    def search_by_work(self, work_title: str, k: int = 10) -> List[Dict[str, Any]]:
        """Search for chunks from a specific work"""
        results = self.collection.get(
            where={"work_title": {"$eq": work_title}},
            limit=k,
            include=["documents", "metadatas"],
        )

        formatted_results = []
        if results and results["ids"]:
            for i in range(len(results["ids"])):
                formatted_results.append(
                    {
                        "chunk_id": results["ids"][i],
                        "content": results["documents"][i],
                        "metadata": results["metadatas"][i],
                    }
                )

        return formatted_results

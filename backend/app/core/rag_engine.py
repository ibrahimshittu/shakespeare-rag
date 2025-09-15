from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from app.core.config import settings
from app.services.vector_store import VectorStoreService


class ShakespeareRAGEngine:
    """
    Simplified RAG engine for fast, straightforward Shakespeare Q&A.
    """

    def __init__(self):
        self.vector_store = VectorStoreService()

        # Single LLM instance with optimized settings
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            openai_api_key=settings.openai_api_key,
        )

    def query(
        self,
        question: str,
        k: int = 5,
    ) -> Dict[str, Any]:
        """
        Simple, fast query processing for Shakespeare questions.
        """
        # Step 1: Search for relevant context
        search_results = self.vector_store.search(query=question, k=k, filter_dict=None)

        # Step 2: Prepare context
        context_parts = []
        sources = []
        work_set = set()

        for result in search_results:
            metadata = result["metadata"]
            content = result["content"]

            # Track unique works
            work_title = metadata.get("work_title", "Unknown")
            work_set.add(work_title)

            # Format source citation
            if metadata.get("work_type") == "play":
                source = f"{work_title}, Act {metadata.get('act', '?')}, Scene {metadata.get('scene', '?')}"
            elif metadata.get("work_type") == "sonnet":
                source = f"{work_title}"
            else:
                source = work_title

            context_parts.append(f"[Source: {source}]\n{content}")
            sources.append(
                {
                    "content": content,
                    "metadata": metadata,
                    "score": result.get("score", 0),
                }
            )

        context = "\n\n---\n\n".join(context_parts)

        # Step 3: Simple prompt template
        prompt_template = """You are a Shakespeare expert. Answer the question based on the provided context from Shakespeare's works.

            CONTEXT FROM SHAKESPEARE'S WORKS:
            {context}

            QUESTION: {question}

            INSTRUCTIONS:
            - Provide a clear, comprehensive answer
            - Cite specific plays, acts, and scenes when referencing the text
            - Include relevant quotes to support your points
            - Be accurate to Shakespeare's actual text

            ANSWER:"""

        prompt = PromptTemplate(
            template=prompt_template, input_variables=["context", "question"]
        )

        # Step 4: Generate answer
        response = self.llm.invoke(prompt.format(context=context, question=question))

        # Step 5: Return response
        return {
            "question": question,
            "answer": response.content,
            "sources": sources,
            "metadata": {
                "works_referenced": list(work_set),
                "total_sources_found": len(search_results),
            },
        }

from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.schema import Document
from app.core.config import settings
from app.services.vector_store import VectorStoreService
import json


class ShakespeareRAGEngine:
    def __init__(self):
        self.vector_store = VectorStoreService()
        
        # Initialize LLM
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            openai_api_key=settings.openai_api_key
        )
        
        # Create custom prompt template
        self.prompt_template = """You are an expert on Shakespeare's works with deep knowledge of all his plays, sonnets, and poems. 
        You have access to the complete text of Shakespeare's works and can provide detailed, accurate answers about characters, 
        themes, plot points, literary devices, and historical context.

        Use the following pieces of context from Shakespeare's works to answer the question. 
        Always cite the specific work, act, and scene when referencing the text.
        If you cannot find the answer in the provided context, say so honestly.

        Context:
        {context}

        Question: {question}

        Please provide a comprehensive answer that:
        1. Directly addresses the question
        2. Cites specific works, acts, and scenes where relevant
        3. Provides quotes when appropriate
        4. Offers literary analysis and interpretation where helpful
        5. Maintains accuracy to Shakespeare's original text

        Answer:"""
        
        self.prompt = PromptTemplate(
            template=self.prompt_template,
            input_variables=["context", "question"]
        )
    
    def query(
        self,
        question: str,
        k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
        return_sources: bool = True
    ) -> Dict[str, Any]:
        """Query the RAG system with a question"""
        
        # Search for relevant chunks
        search_results = self.vector_store.search(
            query=question,
            k=k,
            filter_dict=filter_dict
        )
        
        # Prepare context from search results
        context_parts = []
        sources = []
        
        for result in search_results:
            metadata = result['metadata']
            content = result['content']
            
            # Format source citation
            if metadata.get('work_type') == 'play':
                source = f"{metadata.get('work_title', 'Unknown')}, Act {metadata.get('act', '?')}, Scene {metadata.get('scene', '?')}"
            else:
                source = metadata.get('work_title', 'Unknown')
            
            context_parts.append(f"[Source: {source}]\n{content}")
            sources.append({
                'content': content,
                'metadata': metadata,
                'score': result.get('score', 0)
            })
        
        context = "\n\n---\n\n".join(context_parts)
        
        # Generate answer using LLM
        response = self.llm.invoke(
            self.prompt.format(context=context, question=question)
        )
        
        result = {
            'question': question,
            'answer': response.content,
            'sources': sources if return_sources else None
        }
        
        return result
    
    def query_with_chain(self, question: str, k: int = 5) -> Dict[str, Any]:
        """Alternative query method using LangChain's RetrievalQA chain"""
        retriever = self.vector_store.get_langchain_retriever(k=k)
        
        qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=retriever,
            return_source_documents=True,
            chain_type_kwargs={"prompt": self.prompt}
        )
        
        result = qa_chain({"query": question})
        
        # Format sources
        sources = []
        for doc in result.get('source_documents', []):
            sources.append({
                'content': doc.page_content,
                'metadata': doc.metadata
            })
        
        return {
            'question': question,
            'answer': result['result'],
            'sources': sources
        }
    
    def analyze_character(self, character_name: str) -> Dict[str, Any]:
        """Analyze a specific character across all works"""
        question = f"""Provide a comprehensive analysis of the character {character_name} in Shakespeare's works. 
        Include: 
        1. Which plays they appear in
        2. Their role and significance
        3. Key quotes and speeches
        4. Character development and themes
        5. Relationships with other characters"""
        
        return self.query(question, k=10)
    
    def compare_works(self, work1: str, work2: str, aspect: str = "themes") -> Dict[str, Any]:
        """Compare two Shakespeare works"""
        question = f"""Compare and contrast {work1} and {work2} in terms of their {aspect}. 
        Provide specific examples from both works to support your analysis."""
        
        return self.query(question, k=8)
    
    def find_quote(self, partial_quote: str) -> Dict[str, Any]:
        """Find the source of a quote"""
        question = f"""Find the complete quote that contains '{partial_quote}' and identify:
        1. The exact complete quote
        2. Which work it's from
        3. Who speaks it
        4. The context in which it's spoken
        5. Its significance in the play"""
        
        return self.query(question, k=5)
    
    def explore_theme(self, theme: str) -> Dict[str, Any]:
        """Explore a theme across Shakespeare's works"""
        question = f"""Explore the theme of {theme} across Shakespeare's works. 
        Provide examples from multiple plays and sonnets showing how Shakespeare 
        develops and presents this theme. Include specific quotes and references."""
        
        return self.query(question, k=10)
    
    def get_scene_summary(self, play: str, act: int, scene: int) -> Dict[str, Any]:
        """Get a summary of a specific scene"""
        question = f"""Provide a detailed summary of Act {act}, Scene {scene} from {play}. 
        Include: the setting, characters present, key events, important dialogue, 
        and the scene's significance to the overall plot."""
        
        filter_dict = {
            'work_title': play,
            'act': act,
            'scene': scene
        }
        
        return self.query(question, k=3, filter_dict=filter_dict)
    
    def suggest_similar_works(self, work_title: str) -> Dict[str, Any]:
        """Suggest similar works based on themes and style"""
        question = f"""Based on {work_title}, suggest other Shakespeare works that share 
        similar themes, style, or subject matter. Explain the connections and similarities 
        between the works."""
        
        return self.query(question, k=8)
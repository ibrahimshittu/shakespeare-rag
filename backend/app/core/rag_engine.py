from typing import List, Dict, Any, Optional, Tuple
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from app.core.config import settings
from app.services.vector_store import VectorStoreService
import re
import json


class ShakespeareRAGEngine:
    """
    Enhanced RAG engine that can handle complex, multi-faceted questions about Shakespeare.
    Single endpoint that intelligently determines question type and provides comprehensive answers.
    """

    def __init__(self):
        self.vector_store = VectorStoreService()

        # Initialize LLM with optimized settings
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=0.3,  # Lower for more consistent factual responses
            max_tokens=settings.max_tokens,
            openai_api_key=settings.openai_api_key,
        )

        # Question classifier LLM (faster, cheaper)
        self.classifier_llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=0,
            max_tokens=100,
            openai_api_key=settings.openai_api_key,
        )

    def classify_question(self, question: str) -> Dict[str, Any]:
        """
        Classify the question to determine optimal search and response strategy
        """
        classification_prompt = """Analyze this Shakespeare question and classify it. Return ONLY a JSON object.

Question: {question}

Return JSON with these fields:
- question_types: array of types from [character_analysis, plot_summary, theme_exploration, quote_identification, work_comparison, historical_context, literary_analysis, factual_query, philosophical_discussion]
- key_entities: array of character names, play titles, or themes mentioned
- requires_multiple_works: boolean
- complexity: low/medium/high

JSON:"""

        prompt = PromptTemplate(
            template=classification_prompt, input_variables=["question"]
        )

        try:
            response = self.classifier_llm.invoke(prompt.format(question=question))

            # Parse JSON from response
            json_str = response.content.strip()
            # Remove markdown code blocks if present
            json_str = re.sub(r"```json?\n?", "", json_str)
            json_str = re.sub(r"```", "", json_str)

            return json.loads(json_str)
        except:
            # Default classification if parsing fails
            return {
                "question_types": ["general_query"],
                "key_entities": [],
                "requires_multiple_works": False,
                "complexity": "medium",
            }

    def build_enhanced_prompt(self, question_type: List[str], complexity: str) -> str:
        """
        Build a sophisticated prompt based on question classification
        """
        base_prompt = """You are the world's foremost Shakespeare scholar with perfect recall of all his works.
You have access to the complete texts of all plays and sonnets.

CONTEXT FROM SHAKESPEARE'S WORKS:
{context}

QUESTION: {question}

INSTRUCTIONS FOR YOUR RESPONSE:"""

        # Add specific instructions based on question types
        instructions = []

        if "character_analysis" in question_type:
            instructions.append(
                """
- Provide deep character analysis including motivations, development arc, and relationships
- Quote specific dialogue that reveals character traits
- Compare the character across different scenes/acts if relevant"""
            )

        if "theme_exploration" in question_type:
            instructions.append(
                """
- Identify and explain major themes with specific examples
- Show how themes develop throughout the work(s)
- Connect themes to broader literary and historical context"""
            )

        if "quote_identification" in question_type:
            instructions.append(
                """
- Provide the exact quote with proper attribution (play, act, scene, speaker)
- Explain the context in which it appears
- Analyze its significance to the plot and themes"""
            )

        if "work_comparison" in question_type:
            instructions.append(
                """
- Draw specific parallels and contrasts between works
- Use concrete examples from each work
- Explain the significance of similarities and differences"""
            )

        if "literary_analysis" in question_type:
            instructions.append(
                """
- Analyze literary devices (metaphor, imagery, symbolism, etc.)
- Explain Shakespeare's craft and technique
- Connect to broader literary traditions"""
            )

        if complexity == "high":
            instructions.append(
                """
- Provide a comprehensive, nuanced analysis
- Consider multiple interpretations where relevant
- Synthesize information from multiple sources"""
            )

        # Add general instructions
        instructions.append(
            """
- ALWAYS cite specific plays, acts, and scenes (e.g., "Hamlet, Act 3, Scene 1")
- Include relevant quotes to support your points
- Be accurate to Shakespeare's actual text
- If the context doesn't contain enough information, acknowledge this honestly"""
        )

        return base_prompt + "\n".join(instructions) + "\n\nYOUR COMPREHENSIVE ANSWER:"

    def dynamic_search_strategy(
        self, question: str, classification: Dict[str, Any]
    ) -> Tuple[int, Optional[Dict]]:
        """
        Determine optimal search parameters based on question classification
        """
        # Base search parameters
        k = 5  # default number of chunks
        filter_dict = None

        # Adjust based on complexity
        if classification["complexity"] == "high":
            k = 10  # Get more context for complex questions
        elif classification["complexity"] == "low":
            k = 3  # Fewer chunks for simple questions

        # Adjust for multi-work questions
        if classification["requires_multiple_works"]:
            k = min(k * 2, 15)  # Get more diverse sources

        # Apply filters if specific works are mentioned
        entities = classification.get("key_entities", [])
        for entity in entities:
            # Check if entity is a known play title
            if any(
                play_indicator in entity.lower()
                for play_indicator in [
                    "hamlet",
                    "macbeth",
                    "romeo",
                    "juliet",
                    "lear",
                    "othello",
                    "tempest",
                ]
            ):
                # Could add work_title filter here if needed
                k = min(k + 2, 12)  # Get more from specific work
                break

        return k, filter_dict

    def process_complex_query(
        self,
        question: str,
        override_k: Optional[int] = None,
        return_sources: bool = True,
        include_analysis: bool = True,
    ) -> Dict[str, Any]:
        """
        Main method for processing any complex Shakespeare question.
        This single method handles all question types intelligently.
        """

        # Step 1: Classify the question
        classification = self.classify_question(question)

        # Step 2: Determine search strategy
        k, filter_dict = self.dynamic_search_strategy(question, classification)
        if override_k:
            k = override_k

        # Step 3: Search for relevant context
        search_results = self.vector_store.search(
            query=question, k=k, filter_dict=filter_dict
        )

        # Step 4: Prepare enhanced context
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
                location = metadata.get("location", "")
                if location:
                    source += f" ({location})"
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

        # Step 5: Build enhanced prompt
        prompt_template = self.build_enhanced_prompt(
            classification.get("question_types", ["general_query"]),
            classification.get("complexity", "medium"),
        )

        prompt = PromptTemplate(
            template=prompt_template, input_variables=["context", "question"]
        )

        # Step 6: Generate comprehensive answer
        response = self.llm.invoke(prompt.format(context=context, question=question))

        # Step 7: Prepare enhanced response
        result = {
            "question": question,
            "answer": response.content,
            "sources": (
                sources[:5] if return_sources else None
            ),  # Limit sources for readability
            "metadata": {
                "question_classification": classification if include_analysis else None,
                "works_referenced": list(work_set),
                "total_sources_found": len(search_results),
                "search_parameters": {"k": k, "filter": filter_dict},
            },
        }

        return result

    def suggest_follow_up_questions(
        self, original_question: str, answer: str
    ) -> List[str]:
        """
        Generate intelligent follow-up questions based on the conversation
        """
        prompt = """Based on this Shakespeare Q&A, suggest 3 relevant follow-up questions that would deepen understanding.

Original Question: {question}
Answer Summary: {answer_summary}

Provide 3 follow-up questions that:
1. Explore a different aspect of the topic
2. Dive deeper into something mentioned
3. Connect to related themes or works

Return ONLY the 3 questions, one per line:"""

        # Truncate answer for prompt
        answer_summary = answer[:500] + "..." if len(answer) > 500 else answer

        suggestion_prompt = PromptTemplate(
            template=prompt, input_variables=["question", "answer_summary"]
        )

        try:
            response = self.classifier_llm.invoke(
                suggestion_prompt.format(
                    question=original_question, answer_summary=answer_summary
                )
            )

            questions = [
                q.strip() for q in response.content.strip().split("\n") if q.strip()
            ]
            return questions[:3]  # Ensure we return exactly 3
        except:
            # Default suggestions if generation fails
            return [
                "How does this theme appear in other Shakespeare works?",
                "What was the historical context when Shakespeare wrote this?",
                "How have modern interpretations differed from traditional ones?",
            ]

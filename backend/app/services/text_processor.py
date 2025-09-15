import json
import os
from typing import List, Dict, Any
from dataclasses import dataclass
import hashlib


@dataclass
class TextChunk:
    """Represents a chunk of text with metadata"""
    chunk_id: str
    content: str
    metadata: Dict[str, Any]
    embedding: List[float] = None


class ShakespeareTextProcessor:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.chunks = []
    
    def process_shakespeare_data(self, data_path: str) -> List[TextChunk]:
        """Process the complete Shakespeare dataset into chunks"""
        with open(data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        all_chunks = []
        
        for work in data.get('works', []):
            if work['type'] == 'play':
                chunks = self.process_play(work)
            elif work['type'] == 'poetry':
                chunks = self.process_poetry(work)
            else:
                continue
            
            all_chunks.extend(chunks)
        
        return all_chunks
    
    def process_play(self, play: Dict) -> List[TextChunk]:
        """Process a play into chunks"""
        chunks = []
        play_title = play['title']
        
        for act in play.get('acts', []):
            act_num = act['act']
            
            for scene in act.get('scenes', []):
                scene_num = scene['scene']
                location = scene.get('location', '')
                
                # Group speeches by scene for context
                scene_text = []
                current_chunk_text = []
                current_chunk_size = 0
                
                for speech in scene.get('speeches', []):
                    speaker = speech['speaker']
                    text = speech['text']
                    
                    # Format speech
                    formatted_speech = f"{speaker}: {text}"
                    speech_size = len(formatted_speech)
                    
                    # Check if adding this speech would exceed chunk size
                    if current_chunk_size + speech_size > self.chunk_size and current_chunk_text:
                        # Create chunk from accumulated speeches
                        chunk_content = '\n\n'.join(current_chunk_text)
                        chunk = self.create_chunk(
                            content=chunk_content,
                            metadata={
                                'work_title': play_title,
                                'work_type': 'play',
                                'act': act_num,
                                'scene': scene_num,
                                'location': location,
                                'characters': ', '.join(self.extract_speakers(current_chunk_text))  # Convert list to string
                            }
                        )
                        chunks.append(chunk)
                        
                        # Start new chunk with overlap
                        if self.chunk_overlap > 0 and current_chunk_text:
                            # Keep last speech for context
                            current_chunk_text = [current_chunk_text[-1], formatted_speech]
                            current_chunk_size = len(current_chunk_text[0]) + speech_size
                        else:
                            current_chunk_text = [formatted_speech]
                            current_chunk_size = speech_size
                    else:
                        current_chunk_text.append(formatted_speech)
                        current_chunk_size += speech_size
                
                # Add remaining speeches as final chunk
                if current_chunk_text:
                    chunk_content = '\n\n'.join(current_chunk_text)
                    chunk = self.create_chunk(
                        content=chunk_content,
                        metadata={
                            'work_title': play_title,
                            'work_type': 'play',
                            'act': act_num,
                            'scene': scene_num,
                            'location': location,
                            'characters': ', '.join(self.extract_speakers(current_chunk_text))  # Convert list to string
                        }
                    )
                    chunks.append(chunk)
        
        return chunks
    
    def process_poetry(self, poetry: Dict) -> List[TextChunk]:
        """Process poetry (sonnets) into chunks"""
        chunks = []

        for poem in poetry.get('poems', []):
            # Each sonnet becomes its own chunk
            chunk = self.create_chunk(
                content=poem['text'],
                metadata={
                    'work_title': poem['title'],
                    'work_type': 'sonnet',
                    'collection': poetry['title'],
                    'number': poem.get('number', 0)
                }
            )
            chunks.append(chunk)

        return chunks
    
    def create_chunk(self, content: str, metadata: Dict[str, Any]) -> TextChunk:
        """Create a text chunk with unique ID"""
        # Generate unique ID based on content
        chunk_id = hashlib.md5(content.encode()).hexdigest()[:12]
        
        return TextChunk(
            chunk_id=chunk_id,
            content=content,
            metadata=metadata
        )
    
    def extract_speakers(self, speeches: List[str]) -> List[str]:
        """Extract unique speakers from speeches"""
        speakers = set()
        for speech in speeches:
            if ':' in speech:
                speaker = speech.split(':')[0].strip()
                if speaker and speaker != 'STAGE DIRECTION':
                    speakers.add(speaker)
        return list(speakers)
    
    def save_chunks(self, chunks: List[TextChunk], output_path: str):
        """Save processed chunks to JSON"""
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        chunks_data = []
        for chunk in chunks:
            chunks_data.append({
                'chunk_id': chunk.chunk_id,
                'content': chunk.content,
                'metadata': chunk.metadata
            })
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(chunks_data, f, indent=2, ensure_ascii=False)
        
        print(f"Saved {len(chunks)} chunks to {output_path}")
    
    def load_chunks(self, chunks_path: str) -> List[TextChunk]:
        """Load chunks from JSON"""
        with open(chunks_path, 'r', encoding='utf-8') as f:
            chunks_data = json.load(f)
        
        chunks = []
        for chunk_data in chunks_data:
            chunk = TextChunk(
                chunk_id=chunk_data['chunk_id'],
                content=chunk_data['content'],
                metadata=chunk_data['metadata']
            )
            chunks.append(chunk)
        
        return chunks
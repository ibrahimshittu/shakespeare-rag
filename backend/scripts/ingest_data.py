#!/usr/bin/env python3
"""
Script to ingest Shakespeare data into the vector store
Run this after downloading the data with download_shakespeare.py
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Ensure we're running from the backend directory
backend_dir = Path(__file__).parent.parent
os.chdir(str(backend_dir))

from app.services.text_processor import ShakespeareTextProcessor
from app.services.vector_store import VectorStoreService
from app.core.config import settings


def main():
    # Paths relative to the backend directory
    backend_dir = Path(__file__).parent.parent
    raw_data_path = backend_dir / "data" / "raw" / "shakespeare_complete.json"
    processed_data_path = backend_dir / "data" / "processed" / "shakespeare_chunks.json"

    # Ensure processed directory exists
    processed_data_path.parent.mkdir(parents=True, exist_ok=True)

    # Check if raw data exists
    if not raw_data_path.exists():
        print(f"Raw data not found at {raw_data_path}")
        print("Please run download_shakespeare.py first to download the data.")
        return

    print("Starting Shakespeare data ingestion pipeline...")
    print(f"Using ChromaDB directory: {settings.chroma_persist_directory}")
    print(f"Current working directory: {os.getcwd()}")

    # Step 1: Process text into chunks
    print("\n1. Processing text into chunks...")
    processor = ShakespeareTextProcessor(
        chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap
    )

    chunks = processor.process_shakespeare_data(str(raw_data_path))
    print(f"Created {len(chunks)} chunks from Shakespeare's works")

    # Save processed chunks
    processor.save_chunks(chunks, str(processed_data_path))

    # Step 2: Initialize vector store
    print("\n2. Initializing vector store...")
    vector_store = VectorStoreService()

    # Get current stats
    stats = vector_store.get_collection_stats()
    print(f"Current collection has {stats['total_chunks']} chunks")

    # Clear existing data for fresh ingestion
    print("\nClearing existing data for fresh ingestion...")
    vector_store.delete_collection()
    vector_store.setup_collection()
    print("Collection cleared and recreated")

    # Step 3: Add chunks to vector store
    print("\n3. Adding chunks to vector store...")
    print("This may take a few minutes depending on your OpenAI API rate limits...")

    try:
        vector_store.add_chunks(chunks, batch_size=50)

        # Verify ingestion
        stats = vector_store.get_collection_stats()
        print(
            f"\nIngestion complete! Collection now has {stats['total_chunks']} chunks"
        )
        print(f"Sample works: {', '.join(stats['work_titles_sample'])}")

        # Test with a sample query
        print("\n4. Testing with a sample query...")
        test_query = "To be or not to be"
        results = vector_store.search(test_query, k=3)

        if results:
            print(f"\nTest query: '{test_query}'")
            print(f"Found {len(results)} relevant chunks:")
            for i, result in enumerate(results, 1):
                print(
                    f"\n{i}. {result['metadata'].get('work_title', 'Unknown')} - "
                    f"Act {result['metadata'].get('act', '?')}, "
                    f"Scene {result['metadata'].get('scene', '?')}"
                )
                print(f"   Score: {result['score']:.3f}")
                print(f"   Preview: {result['content'][:100]}...")

        print("\n✅ Data ingestion completed successfully!")
        print(
            "You can now start the FastAPI server and begin querying Shakespeare's works."
        )

    except Exception as e:
        print(f"\n❌ Error during ingestion: {e}")
        print("Please check your OpenAI API key and try again.")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())

#!/usr/bin/env python3
"""
Build Index Script - Phase 4
One-time script to build the FAISS index
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.retrieval.vector_store import vector_store
from app.utils.logger import logger


def main():
    parser = argparse.ArgumentParser(
        description="Build FAISS index from stored embeddings"
    )
    parser.add_argument(
        "--index-name",
        type=str,
        default="default",
        help="Name for the index (default: default)"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List existing documents in the index"
    )

    args = parser.parse_args()

    # Load existing index
    index_path = Path(__file__).parent.parent / "vector_db" / f"{args.index_name}.faiss"
    if index_path.exists():
        try:
            vector_store.load(args.index_name)
            logger.info(f"Loaded existing index: {args.index_name}")
        except Exception as e:
            logger.warning(f"Could not load index: {e}")

    if args.list:
        stats = vector_store.get_stats()
        print(f"""
Index Statistics:
- Documents: {stats['num_documents']}
- Chunks: {stats['num_chunks']}
- Dimension: {stats['embedding_dimension']}
- Index type: {stats['index_type']}
""")
        if stats['documents']:
            print("Documents:")
            for doc_id in stats['documents']:
                print(f"  - {doc_id}")
    else:
        # Save the index
        saved_path = vector_store.save(args.index_name)
        logger.info(f"Index saved to: {saved_path}")

        stats = vector_store.get_stats()
        print(f"""
Index built successfully!

Documents: {stats['num_documents']}
Chunks: {stats['num_chunks']}
Index: {saved_path}
""")


if __name__ == "__main__":
    main()

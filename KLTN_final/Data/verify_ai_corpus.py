import json
import sys
import os
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

def main():
    base_dir = 'd:/data/ai_corpus'
    rag_file = os.path.join(base_dir, 'rag_knowledge_corpus.jsonl')
    qa_file = os.path.join(base_dir, 'ai_qa_dataset.jsonl')
    triplets_file = os.path.join(base_dir, 'graph_triplets.csv')
    cards_dir = os.path.join(base_dir, 'markdown_cards')

    print("Checking AI Knowledge Corpus Files:")
    print(f"  - RAG Corpus (jsonl):    {os.path.getsize(rag_file):,} bytes")
    print(f"  - Q&A Dataset (jsonl):   {os.path.getsize(qa_file):,} bytes")
    print(f"  - Graph Triplets (csv):  {os.path.getsize(triplets_file):,} bytes")
    print(f"  - Markdown Cards (files): {len(os.listdir(cards_dir))} files")

    print("\n" + "="*70)
    print("SAMPLE RAG DOCUMENT PASSAGE FOR AI EMBEDDINGS / VECTOR DB")
    print("="*70)
    with open(rag_file, 'r', encoding='utf-8') as f:
        first_doc = json.loads(f.readline())
        print(first_doc.get('content'))

    print("\n" + "="*70)
    print("SAMPLE Q&A PAIR FOR AI FINE-TUNING / RAG FEW-SHOT")
    print("="*70)
    with open(qa_file, 'r', encoding='utf-8') as f:
        for i in range(3):
            line = f.readline()
            if line:
                qa = json.loads(line)
                print(f"Q{i+1}: {qa.get('instruction')}")
                print(f"A{i+1}: {qa.get('response')}\n")

    print("="*70)
    print("SAMPLE GRAPH TRIPLETS FOR GraphRAG / Neo4j")
    print("="*70)
    df_tr = pd.read_csv(triplets_file)
    print(df_tr.head(10).to_string(index=False))

if __name__ == '__main__':
    main()

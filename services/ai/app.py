# services/ai/app.py
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('ai-service')

app = FastAPI(title='VitaLink AI Service')

class EmbeddingReq(BaseModel):
    texts: List[str]

class EmbeddingResp(BaseModel):
    vectors: List[List[float]]

# Try to import sentence-transformers; if not available, fallback to zeros
try:
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('all-MiniLM-L6-v2')
    def embed_texts(texts):
        return model.encode(texts).tolist()
    logger.info('Loaded sentence-transformers model')
except Exception as e:
    logger.warning('sentence-transformers not available, using zero vectors: %s', e)
    def embed_texts(texts):
        return [[0.0]*384 for _ in texts]  # model-free fallback


@app.post('/v1/embeddings', response_model=EmbeddingResp)
def embeddings(req: EmbeddingReq):
    vectors = embed_texts(req.texts)
    return {'vectors': vectors}


class RAGReq(BaseModel):
    query: str

@app.post('/v1/rag')
def rag(req: RAGReq):
    # In a real implementation, you'd use vector DB search + LLM. Here we return a template.
    return {'answer': 'RAG stub: send query to embeddings + vector DB + LLM (replace with real implementation).'}
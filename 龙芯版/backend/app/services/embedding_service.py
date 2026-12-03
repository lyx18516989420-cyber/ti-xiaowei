"""Embedding 服务：支持通过 LLM API 生成文本向量，实现语义检索。

支持两种模式：
1. 如果 LLM API 支持 /embeddings 端点 → 使用真实 embedding
2. 如果不支持 → 降级为 TF-IDF 风格的增强语义匹配
"""

import json
import math
import re
from collections import Counter
from typing import Any

import httpx

from app.core.config import settings


class EmbeddingClient:
    """调用 OpenAI 兼容的 /embeddings 端点生成文本向量。"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.llm_api_key
        self.base_url = base_url if base_url is not None else settings.llm_base_url
        # embedding 模型可以与对话模型不同，默认用 text-embedding-3-small
        self.model = model or "text-embedding-3-small"
        self.timeout = timeout

    def is_available(self) -> bool:
        return bool(self.api_key and self.base_url)

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        """批量生成 embedding。返回 None 表示不可用。"""
        if not self.is_available() or not texts:
            return None

        url = f"{self.base_url.rstrip('/')}/embeddings"
        payload = {"model": self.model, "input": texts}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
            embeddings = [item["embedding"] for item in data["data"]]
            return embeddings
        except Exception:
            return None


# ── TF-IDF 降级方案 ──

def _tokenize(text: str) -> list[str]:
    """中英文混合分词。"""
    text = text.lower().strip()
    # 提取中文2-gram和英文单词
    tokens = []
    # 英文单词
    for word in re.findall(r"[a-z]{2,}", text):
        tokens.append(word)
    # 中文2-gram
    for phrase in re.findall(r"[\u4e00-\u9fff]+", text):
        if len(phrase) == 1:
            tokens.append(phrase)
        else:
            for i in range(len(phrase) - 1):
                tokens.append(phrase[i : i + 2])
    return tokens


def _compute_idf(all_chunks_tokens: list[list[str]]) -> dict[str, float]:
    """计算逆文档频率。"""
    N = len(all_chunks_tokens)
    if N == 0:
        return {}
    df = Counter()
    for tokens in all_chunks_tokens:
        for token in set(tokens):
            df[token] += 1
    idf = {}
    for token, count in df.items():
        idf[token] = math.log((N + 1) / (count + 1)) + 1
    return idf


def _tfidf_vector(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    """计算 TF-IDF 向量（稀疏表示）。"""
    tf = Counter(tokens)
    total = sum(tf.values()) or 1
    vec = {}
    for token, count in tf.items():
        weight = (count / total) * idf.get(token, 1.0)
        if weight > 0:
            vec[token] = weight
    return vec


def _cosine_similarity_sparse(v1: dict[str, float], v2: dict[str, float]) -> float:
    """计算两个稀疏向量的余弦相似度。"""
    if not v1 or not v2:
        return 0.0
    # 交叉点积
    if len(v1) > len(v2):
        v1, v2 = v2, v1
    dot = sum(v1[k] * v2.get(k, 0.0) for k in v1)
    if dot == 0:
        return 0.0
    norm1 = math.sqrt(sum(v * v for v in v1.values()))
    norm2 = math.sqrt(sum(v * v for v in v2.values()))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)


def _cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """计算两个稠密向量的余弦相似度。"""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)


class SemanticSearchService:
    """语义检索服务：优先用 embedding，降级用 TF-IDF。"""

    def __init__(self) -> None:
        self._embedding_client = EmbeddingClient()
        self._use_embedding = False
        self._tfidf_ready = False
        self._idf: dict[str, float] = {}
        self._chunk_vectors: dict[int, dict[str, float]] = {}  # chunk_id -> tfidf vec
        self._chunk_embeddings: dict[int, list[float]] = {}  # chunk_id -> embedding vec
        self._built = False

    def _check_embedding_available(self) -> bool:
        """检测 LLM API 是否支持 embedding 端点。"""
        if not self._embedding_client.is_available():
            return False
        try:
            result = self._embedding_client.embed(["test"])
            return result is not None and len(result) > 0
        except Exception:
            return False

    def build_index(self, chunks: list[dict]) -> None:
        """构建检索索引。

        Args:
            chunks: [{"id": int, "content": str, "title": str, ...}]
        """
        if not chunks:
            self._built = True
            return

        # 尝试 embedding 方案
        self._use_embedding = self._check_embedding_available()
        if self._use_embedding:
            # 批量生成 embedding（每批最多100条）
            batch_size = 100
            all_texts = [
                f"{c.get('title', '')} {c.get('content', '')}".strip() for c in chunks
            ]
            for i in range(0, len(all_texts), batch_size):
                batch_texts = all_texts[i : i + batch_size]
                batch_chunks = chunks[i : i + batch_size]
                embeddings = self._embedding_client.embed(batch_texts)
                if embeddings:
                    for chunk, emb in zip(batch_chunks, embeddings):
                        self._chunk_embeddings[chunk["id"]] = emb
                else:
                    # embedding 失败，降级
                    self._use_embedding = False
                    break

        # TF-IDF 降级方案（或作为后备）
        if not self._use_embedding:
            all_tokens = []
            for c in chunks:
                text = f"{c.get('title', '')} {c.get('content', '')}".strip()
                tokens = _tokenize(text)
                all_tokens.append(tokens)

            self._idf = _compute_idf(all_tokens)
            self._chunk_vectors = {}
            for c, tokens in zip(chunks, all_tokens):
                self._chunk_vectors[c["id"]] = _tfidf_vector(tokens, self._idf)
            self._tfidf_ready = True

        self._built = True

    def search(
        self,
        query: str,
        chunks: list[dict],
        top_k: int = 5,
    ) -> list[dict]:
        """语义检索。

        Args:
            query: 查询文本
            chunks: [{"id": int, "content": str, "title": str, ...}]
            top_k: 返回前k条

        Returns:
            [{"chunk_id": int, "score": float, ...}]
        """
        if not self._built or not chunks:
            self.build_index(chunks)

        if not chunks:
            return []

        results = []

        if self._use_embedding and self._chunk_embeddings:
            # embedding 语义检索
            query_emb = self._embedding_client.embed([query])
            if query_emb and query_emb[0]:
                qv = query_emb[0]
                for c in chunks:
                    cid = c["id"]
                    emb = self._chunk_embeddings.get(cid)
                    if emb:
                        score = _cosine_similarity(qv, emb)
                        if score > 0:
                            results.append({**c, "score": round(score, 4)})
            else:
                # embedding 失败，降级
                self._use_embedding = False

        if not results:
            # TF-IDF 降级
            if not self._tfidf_ready:
                all_tokens = []
                for c in chunks:
                    text = f"{c.get('title', '')} {c.get('content', '')}".strip()
                    all_tokens.append(_tokenize(text))
                self._idf = _compute_idf(all_tokens)
                self._chunk_vectors = {}
                for c, tokens in zip(chunks, all_tokens):
                    self._chunk_vectors[c["id"]] = _tfidf_vector(tokens, self._idf)
                self._tfidf_ready = True

            query_tokens = _tokenize(query)
            query_vec = _tfidf_vector(query_tokens, self._idf)

            for c in chunks:
                cid = c["id"]
                cv = self._chunk_vectors.get(cid, {})
                score = _cosine_similarity_sparse(query_vec, cv)
                if score > 0:
                    results.append({**c, "score": round(score, 4)})

        results.sort(key=lambda x: x.get("score", 0), reverse=True)
        return results[:top_k]

    @property
    def mode(self) -> str:
        if not self._built:
            return "not_built"
        return "embedding" if self._use_embedding else "tfidf"

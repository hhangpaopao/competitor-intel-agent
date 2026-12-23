import asyncio
from typing import List

from loguru import logger
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams
from qdrant_client.models import PointStruct
from app.conf.app_config import app_config
from app.entities.metric_info import MetricInfo


class MetricsRepository:
    collection_name: str = 'metric_info_collection'
    def __init__(self, client: AsyncQdrantClient):
        self.client = client

    async def enable_collection(self):
        if not await self.client.collection_exists(self.collection_name):
            await self.client.create_collection(collection_name=self.collection_name,
                                                vectors_config=VectorParams(size=app_config.qdrant.embedding_size,
                                                                            distance=Distance.DOT), )

    async def upsert(self, ids, embeddings, playloads):
        points: List[PointStruct] = [PointStruct(id=id, vector=embedding, payload=playload)
                                     for id, embedding, playload in zip(ids, embeddings, playloads)]
        batch_size = 10
        for i in range(0, len(points), batch_size):
            await  self.client.upsert(collection_name=self.collection_name, points=points[i:i + batch_size])

    async def search(self, embedding: list[float], score_threshold: float = 0.6, limit: int = 20) -> list[MetricInfo]:
        # 快速失败：云端 Qdrant 抖动时降级为空召回，让问数图走 low_confidence
        # 分支（已有 fallback_preview 兜底），不整图崩溃、不触发 agent 重试等待。
        try:
            result = await asyncio.wait_for(
                self.client.query_points(
                    collection_name=self.collection_name,
                    query=embedding,
                    limit=limit,
                    score_threshold=score_threshold
                ),
                timeout=5.0,
            )
            return [MetricInfo(**point.payload) for point in result.points]
        except Exception as e:
            logger.warning(f"[qdrant] 指标召回降级为空：{type(e).__name__}: {e}")
            return []



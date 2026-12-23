import uuid
from typing import List
from dataclasses import asdict
from pathlib import Path

import os

from langchain_openai import OpenAIEmbeddings
from omegaconf import OmegaConf
from app.core.log import logger
from app.conf.app_config import app_config
from app.conf.meta_config import MetaConfig
from app.entities import value_info
from app.entities.column_info import ColumnInfo
from app.entities.column_metric import ColumnMetric
from app.entities.metric_info import MetricInfo
from app.entities.table_info import TableInfo
from app.entities.value_info import ValueInfo
from app.models.column_info_mysql import ColumnInfoMySQL
from app.models.table_info_mysql import TableInfoMySQL
from app.repositories.es import value_es_repository
from app.repositories.es.value_es_repository import ValueEsRepository
from app.repositories.mysql.dw.dw_mysql_repository import DwMysqlRepository
from app.repositories.mysql.meta.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant import column_qdrant_repository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricsRepository


class MetaKnowledgeService:
    def __init__(self,meta_mysql_repository:MetaMysqlRepository,dw_mysql_repository:DwMysqlRepository,column_qdrant_repository:ColumnQdrantRepository,
                 embedding_client:OpenAIEmbeddings,value_es_repository:ValueEsRepository,metric_qdrant_repository: MetricsRepository):
        self.dw_mysql_repository=dw_mysql_repository
        self.meta_mysql_repository = meta_mysql_repository
        self.column_qdrant_repository = column_qdrant_repository
        self.embedding_client=embedding_client
        self.value_es_repository=value_es_repository
        self.metric_qdrant_repository=metric_qdrant_repository

    async def _save_tables_to_meta_db(self,meta_config:MetaConfig)->List[ColumnInfo]:
        table_infos: List[TableInfo] = []
        column_infos: List[ColumnInfo] = []

        for table in meta_config.tables:
            # table->table_info
            table_info = TableInfo(id=table.name,
                                   name=table.name,
                                   role=table.role,
                                   description=table.description, )
            table_infos.append(table_info)
            # 查询字段type
            column_types = await  self.dw_mysql_repository.get_column_types(table.name)
            for column in table.columns:
                # 查询字段example
                column_values = await self.dw_mysql_repository.get_column_values(column.name, table.name, 10)
                # colum->colum_info
                column_info = ColumnInfo(id=f"{table.name}.{column.name}",
                                         name=column.name,
                                         type=column_types[column.name],
                                         role=column.role,
                                         description=column.description,
                                         examples=column_values,
                                         alias=column.alias,
                                         table_id=table.name, )
                column_infos.append(column_info)
        # 保存数据
        async with self.meta_mysql_repository.session.begin():
            self.meta_mysql_repository.save_table_info(table_infos)
            self.meta_mysql_repository.save_column_info(column_infos)
        return column_infos
    async def _save_column_to_qdrant(self,column_infos:List[ColumnInfo]):
        await self.column_qdrant_repository.enable_collection()

        points: list[dict] = []
        for column_info in column_infos:
            points.append({
                "id": uuid.uuid4(),
                "embedding_text": column_info.name,
                "payload": asdict(column_info)
            })
            points.append({
                "id": uuid.uuid4(),
                "embedding_text": column_info.description,
                "payload": asdict(column_info)
            })
            for alia in column_info.alias:
                points.append({
                    "id": uuid.uuid4(),
                    "embedding_text": alia,
                    "payload": asdict(column_info)
                })
        # 向量化
        embeddings: list[list[float]] = []
        embeddings_text = [point["embedding_text"] for point in points]
        embedding_batch_size = int(os.environ.get("EMBEDDING_BATCH_SIZE", "20"))
        for i in range(0, len(embeddings_text), embedding_batch_size):
            batch_ebedding_texts = embeddings_text[i:i + embedding_batch_size]
            batch_embaddings = await self.embedding_client.aembed_documents(batch_ebedding_texts)
            embeddings.extend(batch_embaddings)

        ids = [point["id"] for point in points]
        playloads = [point["payload"] for point in points]
        await self.column_qdrant_repository.upsert(ids, embeddings, playloads)
    async def _save_values_to_es(self,meta_config:MetaConfig):
        await self.value_es_repository.enable_index()
        value_infos: list[ValueInfo] = []
        for table in meta_config.tables:
            for column in table.columns:
                if column.sync:
                    # 查询取值
                    current_column_values = await self.dw_mysql_repository.get_column_values(table_name=table.name,
                                                                                             column_name=column.name,
                                                                                             limit=100000)
                    value_info = [ValueInfo(id=f"{table.name}.{column.name
                    }.{current_column_value}",
                                            value=f"{current_column_value}",
                                            column_id=f"{table.name}.{column.name}") for current_column_value in
                                  current_column_values]
                    value_infos.extend(value_info)
        await self.value_es_repository.index(value_infos)
    async def  _save_metrics_to_meta_db(self,meta_config:MetaConfig)->List[MetricInfo]:
        metric_infos: List[MetricInfo] = []
        column_metrics: List[ColumnMetric] = []

        for metric in meta_config.metrics:
            # metric->metric_info
            metric_info = MetricInfo(id=metric.name,
                                     name=metric.name,
                                     description=metric.description,
                                     relevant_columns=metric.relevant_columns,
                                     alias=metric.alias,
                                     )

            metric_infos.append(metric_info)

            for column in metric.relevant_columns:

                # column->colum_metric
                column_metric=ColumnMetric(
                    column_id=column,
                    metric_id=metric.name,
                )

                column_metrics.append(column_metric)
        # 保存数据
        async with self.meta_mysql_repository.session.begin():
            self.meta_mysql_repository.save_metric_info(metric_infos)
            self.meta_mysql_repository.save_column_metric(column_metrics)
        return metric_infos
    async def _save_metric_to_qdrant(self,metric_infos:List[MetricInfo]):
        await self.metric_qdrant_repository.enable_collection()

        points: list[dict] = []
        for metric_info in metric_infos:
            points.append({
                "id": uuid.uuid4(),
                "embedding_text": metric_info.name,
                "payload": asdict(metric_info)
            })
            points.append({
                "id": uuid.uuid4(),
                "embedding_text":metric_info.description,
                "payload": asdict(metric_info)
            })
            for alia in metric_info.alias:
                points.append({
                    "id": uuid.uuid4(),
                    "embedding_text": alia,
                    "payload": asdict(metric_info)
                })
        # 向量化
        embeddings: list[list[float]] = []
        embeddings_text = [point["embedding_text"] for point in points]
        embedding_batch_size = int(os.environ.get("EMBEDDING_BATCH_SIZE", "20"))
        for i in range(0, len(embeddings_text), embedding_batch_size):
            batch_ebedding_texts = embeddings_text[i:i + embedding_batch_size]
            batch_embaddings = await self.embedding_client.aembed_documents(batch_ebedding_texts)
            embeddings.extend(batch_embaddings)
        ids = [point["id"] for point in points]
        playloads = [point["payload"] for point in points]
        await self.metric_qdrant_repository.upsert(ids, embeddings, playloads)

    async def build(self,config_path:Path):
       #1 读取配置文件
        context = OmegaConf.load(config_path)  # 类型是个字典
        schema = OmegaConf.structured(MetaConfig)
        meta_config: MetaConfig = OmegaConf.to_object(OmegaConf.merge(schema, context))
        logger.info("加载配置信息成功")
        #2 根据配置文件同步指定的表指息
        if meta_config.tables:
            #2.1 将表与字段信息保存到meta数据库
            column_infos = await self._save_tables_to_meta_db(meta_config)
            logger.info("保存表与字段信息成功")
            #2.2 对字段信息建立向量索引
            await self._save_column_to_qdrant(column_infos)
            logger.info("建立字段向量索引成功")
            #2.3 对指定的维度字段取值建立全文索引
            await self._save_values_to_es(meta_config)
            logger.info("建立全文索引成功")
        #3.根据配置文件同步指定的指标指息
        if meta_config.metrics:
            #3.1 将指标信息保存到meta数据库
            metric_infos=await self._save_metrics_to_meta_db(meta_config)
            logger.info("指标信息保存成功")
            #3.2 对字段信息建立向量索引
            await self._save_metric_to_qdrant(metric_infos=metric_infos)
            logger.info("字段信息向量索引成功")


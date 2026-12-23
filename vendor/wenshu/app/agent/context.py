from typing import TypedDict

from langchain_openai import OpenAIEmbeddings

from app.client import embedding_client_manage
from app.repositories.es.value_es_repository import ValueEsRepository
from app.repositories.mysql.dw.dw_mysql_repository import DwMysqlRepository
from app.repositories.mysql.meta.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricsRepository


class DataAgentContext(TypedDict):
    column_qdrant_repository: ColumnQdrantRepository
    mertic_qdrant_repository: MetricsRepository
    value_es_repository :ValueEsRepository
    meta_mysql_repository:MetaMysqlRepository
    dw_mysql_repository:DwMysqlRepository
    embedding_client:OpenAIEmbeddings


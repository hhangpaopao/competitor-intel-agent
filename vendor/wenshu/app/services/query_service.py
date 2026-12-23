import json

from langchain_openai import OpenAIEmbeddings

from app.agent.context import DataAgentContext
from app.agent.graph import graph
from app.agent.state import DataAgentState
from app.client.embedding_client_manage import EmbeddingClientManager
from app.repositories.es.value_es_repository import ValueEsRepository
from app.repositories.mysql.dw.dw_mysql_repository import DwMysqlRepository
from app.repositories.mysql.meta.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricsRepository


class QueryService:
    def __init__(self,meta_mysql_repository : MetaMysqlRepository,
        dw_mysql_repository :DwMysqlRepository,
        column_qdrant_repository : ColumnQdrantRepository,
        value_es_repository : ValueEsRepository,
        metric_qdrant_repository :MetricsRepository,
        embedding_client : OpenAIEmbeddings):
        self.meta_mysql_repository = meta_mysql_repository
        self.dw_mysql_repository = dw_mysql_repository
        self.column_qdrant_repository = column_qdrant_repository
        self.value_es_repository = value_es_repository
        self.metric_qdrant_repository = metric_qdrant_repository
        self.embedding_client = embedding_client

    async def query(self,query):

        state = DataAgentState(query="统计华北地区的销售总额", error=None)
        context = DataAgentContext(column_qdrant_repository=self.column_qdrant_repository,
                                   embedding_client=self.embedding_client,
                                   metric_qdrant_repository=self.metric_qdrant_repository,
                                   value_es_repository=self.value_es_repository,
                                   meta_mysql_repository=self.meta_mysql_repository,
                                   dw_mysql_repository=self.dw_mysql_repository)

        try:
            async for chunk in graph.astream(input=state, context=context, stream_mode=['updates','custom']):
                mode,data=chunk
                yield f"data:{json.dumps(data,ensure_ascii=False,default=str)}\n\n"
        except Exception as e:
            error = {"type":"error","message":str(e)}
            yield f"data:{json.dumps(error,ensure_ascii=False,default=str)}\n;"

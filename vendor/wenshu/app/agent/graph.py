import asyncio

from langgraph.constants import START, END
from langgraph.graph import StateGraph

from app.agent.context import DataAgentContext
from app.agent.nodes.add_extra_context import add_extra_context
from app.agent.nodes.correct_sql import correct_sql
from app.agent.nodes.extract_keywords import extract_keywords
from app.agent.nodes.filter_metric import filter_metric
from app.agent.nodes.filter_table import filter_table
from app.agent.nodes.generate_sql import generate_sql
from app.agent.nodes.merge_retrieved import merge_retrieved
from app.agent.nodes.recall_column import recall_column
from app.agent.nodes.recall_metric import recall_metric
from app.agent.nodes.recall_value import recall_value
from app.agent.nodes.run_sql import run_sql
from app.agent.nodes.validate_sql import validate_sql

from app.agent.state import DataAgentState
from app.client import mysql_client_manage
from app.client.embedding_client_manage import embedding_client_manager
from app.client.es_client_manage import es_client_manager
from app.client.mysql_client_manage import meta_mysql_client_manager, dw_mysql_client_manager
from app.client.qdrant_client_manage import qdrant_client_manager
from app.repositories.es.value_es_repository import ValueEsRepository
from app.repositories.mysql.dw.dw_mysql_repository import DwMysqlRepository
from app.repositories.mysql.meta import meta_mysql_repository
from app.repositories.mysql.meta.meta_mysql_repository import MetaMysqlRepository

from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricsRepository

graph_builder = StateGraph(state_schema=DataAgentState, context_schema=DataAgentContext)

# 添加节点
graph_builder.add_node("extract_keywords", extract_keywords)
graph_builder.add_node("recall_column", recall_column)
graph_builder.add_node("recall_value", recall_value)
graph_builder.add_node("recall_metric", recall_metric)
graph_builder.add_node("merge_retrieved_info", merge_retrieved)
graph_builder.add_node("filter_metric", filter_metric)
graph_builder.add_node("filter_table", filter_table)
graph_builder.add_node("add_extra_context", add_extra_context)
graph_builder.add_node("generate_sql", generate_sql)
graph_builder.add_node("validate_sql", validate_sql)
graph_builder.add_node("correct_sql", correct_sql)
graph_builder.add_node("run_sql", run_sql)

# 添加关系
graph_builder.add_edge(START, "extract_keywords")
graph_builder.add_edge("extract_keywords", "recall_column")
graph_builder.add_edge("extract_keywords", "recall_value")
graph_builder.add_edge("extract_keywords", "recall_metric")
graph_builder.add_edge("recall_column", "merge_retrieved_info")
graph_builder.add_edge("recall_value", "merge_retrieved_info")
graph_builder.add_edge("recall_metric", "merge_retrieved_info")
graph_builder.add_edge("merge_retrieved_info", "filter_table")
graph_builder.add_edge("merge_retrieved_info", "filter_metric")
graph_builder.add_edge("filter_table", "add_extra_context")
graph_builder.add_edge("filter_metric", "add_extra_context")
graph_builder.add_edge("add_extra_context", "generate_sql")
graph_builder.add_edge("generate_sql", "validate_sql")
graph_builder.add_conditional_edges(source="validate_sql",
                                    path= lambda state: "run_sql" if state["error"] is None else "correct_sql",
                                    path_map={"run_sql": "run_sql","correct_sql": "correct_sql",})
graph_builder.add_edge("correct_sql","run_sql")
graph_builder.add_edge("run_sql",END)
graph=graph_builder.compile()
# 打印图的可视化结构
if __name__ == "__main__":
    async def test():
        qdrant_client_manager.init()
        es_client_manager.init()
        embedding_client_manager.init()
        meta_mysql_client_manager.init()
        column_qdrant_repository=ColumnQdrantRepository(qdrant_client_manager.client)
        dw_mysql_client_manager.init()


        async with meta_mysql_client_manager.session_factoryy() as meta_session, dw_mysql_client_manager.session_factoryy() as dw_session:
            meta_mysql_repository = MetaMysqlRepository(meta_session)
            dw_mysql_repository = DwMysqlRepository(dw_session)
            column_qdrant_repository = ColumnQdrantRepository(qdrant_client_manager.client)
            value_es_repository = ValueEsRepository(es_client_manager.client)
            metric_qdrant_repository = MetricsRepository(qdrant_client_manager.client)
            state = DataAgentState(query="统计华北地区的销售总额", error=None)
            context = DataAgentContext(column_qdrant_repository=column_qdrant_repository,
                                       embedding_client=embedding_client_manager.client,
                                       metric_qdrant_repository=metric_qdrant_repository,
                                       value_es_repository=value_es_repository,
                                       meta_mysql_repository=meta_mysql_repository,
                                       dw_mysql_repository=dw_mysql_repository)

            async for chunk in graph.astream(input=state, context=context, stream_mode='custom'):
                print(chunk)
            await dw_mysql_client_manager.close()
            await meta_mysql_client_manager.close()
            await es_client_manager.close()
            await qdrant_client_manager.close()


    asyncio.run(test())



  
    

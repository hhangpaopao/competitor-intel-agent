import argparse
import asyncio
from pathlib import Path


from app.client import embedding_client_manage, es_client_manage
from app.client.embedding_client_manage import embedding_client_manager
from app.client.es_client_manage import es_client_manager
from app.client.mysql_client_manage import meta_mysql_client_manager, dw_mysql_client_manager
from app.client.qdrant_client_manage import qdrant_client_manager
from app.repositories.es import value_es_repository
from app.repositories.es.value_es_repository import ValueEsRepository

from app.repositories.mysql.dw.dw_mysql_repository import DwMysqlRepository
from app.repositories.mysql.meta import meta_mysql_repository
from app.repositories.mysql.meta.meta_mysql_repository import MetaMysqlRepository
from app.repositories.qdrant import column_qdrant_repository, metric_qdrant_repository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricsRepository
from app.services.meta_knowledge_service import MetaKnowledgeService






async def build(config_path:Path):
    meta_mysql_client_manager.init()
    dw_mysql_client_manager.init()
    qdrant_client_manager.init()
    embedding_client_manager.init()
    es_client_manager.init()
    async with meta_mysql_client_manager.session_factoryy() as session,dw_mysql_client_manager.session_factoryy() as dw_session:
        dw_mysql_repository=DwMysqlRepository(dw_session)
        meta_mysql_repository=MetaMysqlRepository(session)
        column_qdrant_repository=ColumnQdrantRepository(qdrant_client_manager.client)
        value_es_repository=ValueEsRepository(es_client_manager.client)
        metric_qdrant_repository=MetricsRepository(qdrant_client_manager.client)


        meta_knowledge_service = MetaKnowledgeService(meta_mysql_repository=meta_mysql_repository,
                                                      dw_mysql_repository=dw_mysql_repository,
                                                      column_qdrant_repository=column_qdrant_repository,
                                                      embedding_client=embedding_client_manager.client,
                                                      value_es_repository=value_es_repository,
                                                      metric_qdrant_repository=metric_qdrant_repository)

        await meta_knowledge_service.build(config_path)

    await meta_mysql_client_manager.close()
    await dw_mysql_client_manager.close()
    await qdrant_client_manager.close()

    await es_client_manager.close()
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('-c', '--conf')  # 接受一个值的选项
    args = parser.parse_args()
    config_path=args.conf
    asyncio.run(build(config_path))


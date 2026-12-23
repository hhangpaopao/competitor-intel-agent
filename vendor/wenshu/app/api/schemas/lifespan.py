from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.client.embedding_client_manage import embedding_client_manager
from app.client.es_client_manage import es_client_manager
from app.client.mysql_client_manage import meta_mysql_client_manager, dw_mysql_client_manager
from app.client.qdrant_client_manage import qdrant_client_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
  # FastAPI 应用启动前执行
  embedding_client_manager.init()
  qdrant_client_manager.init()
  es_client_manager.init()
  meta_mysql_client_manager.init()
  dw_mysql_client_manager.init()
  yield
  # FastAPI 应用结束前执行

  await qdrant_client_manager.close()
  await es_client_manager.close()
  await meta_mysql_client_manager.close()
  await dw_mysql_client_manager.close()
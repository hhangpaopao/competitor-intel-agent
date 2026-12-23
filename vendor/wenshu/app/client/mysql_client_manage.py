import asyncio
from urllib.parse import quote

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.conf.app_config import DBConfig, app_config


class MysqlClientManager:
    def __init__(self,config):
        self.engine=None  #->连接池
        self.config: DBConfig=config
    def _get_url(self):
        password = quote(self.config.password, safe="")
        return f"mysql+asyncmy://{self.config.user}:{password}@{self.config.host}:{self.config.port}/{self.config.database}?charset=utf8mb4"

    def init(self):
        self.engine=create_async_engine(self._get_url(),pool_size=10,pool_pre_ping=True)
        self.session_factoryy=async_sessionmaker(self.engine,autoflush=True,expire_on_commit=False)
    async def close(self):
        await self.engine.dispose()
meta_mysql_client_manager=MysqlClientManager(app_config.db_meta)
dw_mysql_client_manager=MysqlClientManager(app_config.db_dw)


if __name__ == '__main__':
    dw_mysql_client_manager.init()
    meta_mysql_client_manager.init()
    engine= dw_mysql_client_manager.engine

    async def test():
        # async with AsyncSession(engine,autoflush=True,expire_on_commit=False) as session:
        async with dw_mysql_client_manager.session_factoryy() as session:
            sql="select * from fact_order limit 10;"
            result=await session.execute(text(sql))
            rows=result.fetchall()   #里面的row对象是元组\列表
            rows1=result.mappings().fetchall()   #这个将row对象封装成键值对->要真正转为{}要dict(row)
            print(rows)
    asyncio.run(test())
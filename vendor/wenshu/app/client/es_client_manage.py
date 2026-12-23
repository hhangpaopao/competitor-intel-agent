import asyncio

from elasticsearch import AsyncElasticsearch

from app.conf.app_config import ESConfig, app_config


class ESClientManager:
    def __init__(self,config):
        self.client:AsyncElasticsearch | None=None
        self.config :ESConfig=config
    def _get_url(self):
        return f"http://{self.config.host}:{self.config.port}"
    def init(self):
        self.client = AsyncElasticsearch( self._get_url())
    async def close(self):
        await self.client.close()

es_client_manager=ESClientManager(app_config.es)
if __name__=="__main__":
    es_client_manager.init()
    client=es_client_manager.client
    async def test():
        #创建index
        resp =await client.indices.create(
            index="books1",
        )
        #添加数据进index
        resp =await client.index(
            index="books1",
            document={
                "name": "The Great Gatsby",
                "author": "F. Scott Fitzgerald",
                "release_date": "1925-04-10",
                "page_count": 180,
                "language": "EN"
            },
        )
        #自动映射->类似字段类型约束
        resp =await client.indices.get_mapping(
            index="books1",
        )
        #查询
        resp = await client.search(
            index="books1",
        )
        await  client.close()
        print(resp)
    asyncio.run(test())
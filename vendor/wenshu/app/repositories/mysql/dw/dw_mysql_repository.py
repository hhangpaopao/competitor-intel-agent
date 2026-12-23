from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.expression import text


class       DwMysqlRepository():
    def __init__(self,session:AsyncSession):
        self.session=session
    async def get_column_types(self, table_name):
        sql=f"show columns from {table_name};"
        result=await self.session.execute(text(sql))
        result_dict=result.mappings().fetchall()

        return{row["Field"]:row["Type"]      for row in result_dict  }
    async def get_column_values(self,column_name,table_name,limit=10):
        sql=f"select distinct {column_name} from {table_name} limit {limit}"
        result=await self.session.execute(text(sql))
        return [ row[0] for row in result.fetchall() ]

    async def validate(self, sql):
        sql=f'explain {sql}'
        await self.session.execute(text(sql))

    async def run(self, sql):
        result=await self.session.execute(text(sql))
        return  [ dict(row) for row in result.mappings().fetchall()]

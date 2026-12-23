from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.expression import text

from app.entities.column_info import ColumnInfo
from app.entities.table_info import TableInfo
from app.models.column_info_mysql import ColumnInfoMySQL
from app.models.table_info_mysql import TableInfoMySQL
from app.repositories.mysql.meta.mappers.column_info_mapper import ColumnInfoMapper
from app.repositories.mysql.meta.mappers.column_metric_mapper import ColumnMetricMapper
from app.repositories.mysql.meta.mappers.metric_info_mapper import MetricInfoMapper
from app.repositories.mysql.meta.mappers.table_info_mapper import TableInfoMapper





class       MetaMysqlRepository():
    def __init__(self,session:AsyncSession):
        self.session=session

    def save_table_info(self, table_infos):
        self.session.add_all([TableInfoMapper.to_model(table_info) for table_info in table_infos])

    def save_column_info(self, column_infos):
        self.session.add_all([ColumnInfoMapper.to_model(column_info) for column_info in column_infos])

    def save_column_metric(self, column_metrics):
        self.session.add_all([ColumnMetricMapper.to_model(column_metric) for column_metric in column_metrics])

    def save_metric_info(self, metric_infos):
        self.session.add_all([  MetricInfoMapper.to_model(metric_info) for metric_info in metric_infos])

    async def get_column_info_by_id(self, id:str)->ColumnInfo| None:
        column_infos : ColumnInfoMySQL |None =await self.session.get(ColumnInfoMySQL,id)
        if column_infos is None:
            return None
        else:
            return ColumnInfoMapper.to_entity(column_infos)

    async def get_table_info_by_id(self, table_id: str) -> TableInfo | None:
        result: TableInfoMySQL | None = await self.session.get(TableInfoMySQL, table_id)

        if result:
              return TableInfoMapper.to_entity(result)
        return None

     

    async def get_key_columns_by_table_id(self, table_id: str) -> list[ColumnInfo]:
        sql = """
          select * 
          from column_info 
          where table_id = :table_id 
          and role in ('primary_key', 'foreign_key')
        """

        result = await self.session.execute(text(sql), {"table_id": table_id})
        return [ColumnInfo(**row) for row in result.mappings().fetchall()]
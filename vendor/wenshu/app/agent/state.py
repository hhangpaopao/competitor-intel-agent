from typing import TypedDict, List

from sqlalchemy.sql.annotation import Annotated

from app.entities.column_info import ColumnInfo
from app.entities.metric_info import MetricInfo
from app.entities.value_info import ValueInfo

class MetricInfoState(TypedDict):
    name: str
    description: str
    relevant_columns: list[str]
    alias: list[str]


class ColumnInfoState(TypedDict):
    name: str
    type: str
    role: str
    examples: list
    description: str
    alias: list[str]


class TableInfoState(TypedDict):
    name: str
    role: str
    description: str
    columns: list[ColumnInfoState]

class DateInfoState(TypedDict):
  date: str
  weekday: str
  quarter: str

class DBInfoState(TypedDict):
 dialect: str
 version: str

class DataAgentState(TypedDict):
    error: str # 校验sql是否存在错误
    query: str # 用户输入的查询
    keywords :str
    retrieved_metric_infos: list[MetricInfo]
    retrieved_column_infos: list[ColumnInfo]
    retrieved_value_infos: list[ValueInfo]
    metric_infos: List[MetricInfoState]
    column_info_state: List[ColumnInfoState]
    table_infos: List[TableInfoState]
    date_info_state: DateInfoState
    db_info_state: DBInfoState
    sql:str
    query_result: list[dict]
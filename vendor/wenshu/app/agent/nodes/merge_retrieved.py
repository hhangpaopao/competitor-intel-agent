from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, ColumnInfoState, TableInfoState, MetricInfoState
from app.entities.column_info import ColumnInfo
from app.entities.metric_info import MetricInfo
from app.entities.table_info import TableInfo
from app.entities.value_info import ValueInfo
from app.core.log import logger


async  def merge_retrieved(state: DataAgentState,runtime: Runtime[DataAgentContext]):
    retrieved_column_infos: list[ColumnInfo] = state["retrieved_column_infos"]
    retrieved_metric_infos: list[MetricInfo] = state["retrieved_metric_infos"]
    retrieved_value_infos: list[ValueInfo] = state["retrieved_value_infos"]

    meta_mysql_repository = runtime.context["meta_mysql_repository"]
    table_infos: list[TableInfoState] = []
    # 处理表信息
    # 将指标信息的相关字段信息添加到字段信息中
    retrieved_column_infos_map: dict[str, ColumnInfo] = {retrieved_column_info.id: retrieved_column_info for
                                                         retrieved_column_info in retrieved_column_infos}
    for retrieved_metric_info in retrieved_metric_infos:
        for relevant_column in retrieved_metric_info.relevant_columns:
            if relevant_column not in retrieved_column_infos_map:
                column_info: ColumnInfo = await meta_mysql_repository.get_column_info_by_id(relevant_column)
                retrieved_column_infos_map[relevant_column] = column_info

    # 将字段取值加入到其所属字段的examples中
    # 按照表对字段信息进行分组，整理成目标格式
    # table_infos: list[TableInfoState]

    # 将字段取值合并到字段信息列表
    # 注意：以下四行必须在 for 循环体内——空召回时循环不执行，
    # 若缩进到循环外，retrieved_value 从未赋值，会抛 UnboundLocalError。
    for retrieved_value in retrieved_value_infos:
        column_id = retrieved_value.column_id
        column_value = retrieved_value.value
        if column_id not in retrieved_column_infos_map:
            column_info = await meta_mysql_repository.get_column_info_by_id(column_id)
            retrieved_column_infos_map[column_id] = column_info
        if column_value not in retrieved_column_infos_map[column_id].examples:
            retrieved_column_infos_map[column_id].examples.append(column_value)

     # 按照字段所属的表id进行分组，得到table_id->columns映射
    table_to_columns_map: dict[str, list[ColumnInfo]] = {}
    for column in retrieved_column_infos_map.values():
        table_id = column.table_id
        if table_id not in table_to_columns_map:
            table_to_columns_map[table_id] = []
            table_to_columns_map[table_id].append(column)

     # 显式的添加每个表的主外键
    for table_id in table_to_columns_map.keys():
         # 查询主外键字段
        key_columns: list[ColumnInfo] = await meta_mysql_repository.get_key_columns_by_table_id(table_id)

         # 当前表已有的所有列的ID
        column_ids = [column.id for column in table_to_columns_map[table_id]]

        for key_column in key_columns:
            if key_column.id not in column_ids:
                table_to_columns_map[table_id].append(key_column)

         # 将table_id->columns映射 转换为 list[TableInfoState]
        for table_id, columns in table_to_columns_map.items():
            table: TableInfo = await meta_mysql_repository.get_table_info_by_id(table_id)
            columns = [
        ColumnInfoState(name=column.name, type=column.type, role=column.role, examples=column.examples,
        description = column.description, alias = column.alias)
            for column in columns]
            table_info_state = TableInfoState(name=table.name,
        role = table.role,
        description = table.description,
        columns = columns)
            table_infos.append(table_info_state)

         # 处理指标信息
        metric_infos: list[MetricInfoState] = [
        MetricInfoState(name=metric_info.name, description=metric_info.description,
        relevant_columns = metric_info.relevant_columns, alias = metric_info.alias)
        for metric_info in retrieved_metric_infos]
        writer=runtime.stream_writer
        writer({"type": "progress", "step": "合并召回信息", "status": "success"})
        logger.info(
        f"合并召回信息: 表信息-{[table_info['name'] for table_info in table_infos]},指标信息-{[metric_info['name'] for metric_info in metric_infos]}")

        return {"table_infos": table_infos, "metric_infos": metric_infos}
    #     except Exception as e:
    #     writer({"type": "progress", "step": "合并召回信息", "status": "error"})
    #     logger.error(f"合并召回信息失败: {str(e)}")
    #     raise
    # # 处理指标信息
    # # metric_infos: list[MetricInfoState]

from datetime import datetime

import jieba.analyse
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, DateInfoState, DBInfoState
from app.core.log import  logger

async  def add_extra_context(state: DataAgentState,runtime: Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "添加额外上下文信息", "status": "running"})




         # 当前的时间信息
    today = datetime.today()
         # 日期
    date = today.strftime("%Y-%m-%d")
         # 星期
    weekday = today.strftime("%A")
         # 季度
    quarter = f"Q{(today.month - 1) // 3 + 1}"

    date_info = DateInfoState(date=date, weekday=weekday, quarter=quarter)

    return {
        "date_info_state": date_info,
        "db_info_state": DBInfoState(dialect="mysql", version="8.0.44"),
    }
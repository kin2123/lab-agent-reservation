from datetime import datetime
import json

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.user import User
from app.services import equipment_service, kb_service, lab_service


def build_tools(db: Session, current_user: User):
    """把 db、current_user 用闭包传进去，避免工具函数里到处传 Session。"""

    @tool
    def search_lab_docs(query: str) -> str:
        """根据用户的提问检索知识库"""
        try:
            return kb_service.search(query) or "没有检索到相关的资料"
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    @tool
    def list_open_labs(keywords: str = "") -> str:
        """查询开放的实验室列表"""
        try:
            keywords = keywords.strip() or None
            page = lab_service.get_lab_page_list(
                db, page=1, page_size=10, keywords=keywords, status=1
            )
            rows = [
                {
                    "id": item.id,
                    "name": item.name,
                    "location": item.location,
                    "capacity": item.capacity,
                    "open_time": item.open_time,
                    "close_time": item.close_time,
                }
                for item in page.list
            ]
            return json.dumps({"total": page.total, "labs": rows}, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    @tool
    def list_lab_equipments(lab_id: int, keywords: str = "") -> str:
        """查询某个实验室的设备列表"""
        try:
            keywords = keywords.strip() or None
            page = equipment_service.get_equipment_page_list(
                db, page=1, page_size=10, lab_id=int(lab_id), keywords=keywords
            )
            rows = [
                {
                    "id": item.id,
                    "name": item.name,
                    "lab_id": item.lab_id,
                    "lab_name": item.lab_name,
                    "sepc": item.spec,
                    "quantity": item.quantity,
                    "status": item.status,
                }
                for item in page.list
            ]
            return json.dumps(
                {"total": page.total, "equipments": rows}, ensure_ascii=False
            )
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    # 方案 B：原「直接写库」工具保留作对照，但不再注册给 Agent。
    # 原因：让模型传日期/时段会重演「23日被脑补成 2023 年」「复述与落库不一致」的问题。
    # 现在预约日期由前端日历控件产生，走 REST 接口 /api/reservation 落库。
    @tool
    def create_lab_reservation(
        lab_id: int,
        date: str,
        start_time: str,
        end_time: str,
        equipment_id: int | None = None,
        remark: str | None = None,
    ) -> str:
        """[已停用，仅对照] 直接创建预约单——方案B改由前端日历提交，勿在Agent中调用"""
        return json.dumps(
            {"ok": False, "error": "该工具已停用，请引导用户在页面日历中选择日期并提交"},
            ensure_ascii=False,
        )

    @tool
    def propose_lab_reservation(lab_id: int) -> str:
        """当用户想预约某个实验室时调用：只查询并锁定要预约的实验室信息，不实际写库。
        日期与时段由用户在页面日历中选择。"""
        try:
            lab = lab_service.get_lab(db, lab_id)
            return json.dumps(
                {
                    "ok": True,
                    "lab_id": lab.id,
                    "lab_name": lab.name,
                    "open_time": lab.open_time,
                    "close_time": lab.close_time,
                    "need_date": True,
                },
                ensure_ascii=False,
            )
        except BusinessException as exc:
            return json.dumps({"ok": False, "error": exc.message}, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False)

    @tool
    def get_today() -> str:
        """获取服务器当前的日期  2026-09-20"""
        now = datetime.now()
        return now.strftime("%Y-%m-%d")

    return [
        search_lab_docs,
        list_open_labs,
        list_lab_equipments,
        propose_lab_reservation,
        get_today,
    ]

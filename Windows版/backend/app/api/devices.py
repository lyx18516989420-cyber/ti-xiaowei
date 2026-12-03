from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.auth import get_current_active_user, require_roles
from app.core.database import get_db
from app.models.fault import FaultReport
from app.models.user import User
from app.schemas.device import DeviceCreate, DeviceResponse, DeviceUpdate
from app.services.device_service import DeviceService

# ── 设备部件定义 ──
# 根据设备类型定义部件列表，每个部件有 key（标识）、name（中文名）、keywords（用于匹配故障描述/故障码的关键词）
DEVICE_COMPONENTS = {
    "traction_elevator": [
        {"key": "car",              "name": "轿厢",       "keywords": ["轿厢", "车厢", "car", "cabin"]},
        {"key": "door",             "name": "门系统",     "keywords": ["门", "door", "门机", "门刀", "门锁", "关门", "开门"]},
        {"key": "traction_machine", "name": "曳引机",     "keywords": ["曳引机", "牵引", "traction", "电机", "主机"]},
        {"key": "counterweight",    "name": "对重",       "keywords": ["对重", "配重", "counterweight"]},
        {"key": "guide_rail",       "name": "导轨",       "keywords": ["导轨", "轨道", "rail"]},
        {"key": "control_cabinet",  "name": "控制柜",     "keywords": ["控制柜", "控制", "柜", "cabinet", "主板", "PLC", "变频"]},
        {"key": "speed_governor",   "name": "限速器",     "keywords": ["限速器", "speed", "governor"]},
        {"key": "safety_gear",      "name": "安全钳",     "keywords": ["安全钳", "safety", "gear"]},
        {"key": "buffer",           "name": "缓冲器",     "keywords": ["缓冲器", "buffer", "油压"]},
        {"key": "cable",            "name": "钢丝绳",     "keywords": ["钢丝绳", "绳", "cable", "wire", "曳引绳"]},
    ],
    "hydraulic_elevator": [
        {"key": "car",              "name": "轿厢",       "keywords": ["轿厢", "车厢", "car", "cabin"]},
        {"key": "door",             "name": "门系统",     "keywords": ["门", "door", "门机", "门锁"]},
        {"key": "hydraulic_pump",   "name": "液压泵站",   "keywords": ["液压", "泵", "pump", "油泵", "动力单元"]},
        {"key": "cylinder",         "name": "液压缸",     "keywords": ["缸", "cylinder", "柱塞"]},
        {"key": "control_cabinet",  "name": "控制柜",     "keywords": ["控制柜", "控制", "柜", "cabinet"]},
        {"key": "guide_rail",       "name": "导轨",       "keywords": ["导轨", "轨道", "rail"]},
        {"key": "safety_gear",      "name": "安全钳",     "keywords": ["安全钳", "safety"]},
        {"key": "buffer",           "name": "缓冲器",     "keywords": ["缓冲器", "buffer"]},
    ],
    "escalator": [
        {"key": "step",             "name": "梯级",       "keywords": ["梯级", "踏板", "step", "阶梯"]},
        {"key": "handrail",         "name": "扶手带",     "keywords": ["扶手", "handrail", "扶手带", "胶带"]},
        {"key": "comb_plate",       "name": "梳齿板",     "keywords": ["梳齿", "comb", "梳板"]},
        {"key": "drive_chain",      "name": "驱动链",     "keywords": ["驱动链", "链条", "chain", "链轮"]},
        {"key": "main_drive",       "name": "主驱动",     "keywords": ["主驱动", "主机", "电机", "驱动", "motor"]},
        {"key": "truss",            "name": "桁架",       "keywords": ["桁架", "truss", "骨架"]},
        {"key": "control_cabinet",  "name": "控制柜",     "keywords": ["控制柜", "控制", "cabinet"]},
        {"key": "brake",            "name": "制动器",     "keywords": ["制动", "刹车", "brake", "抱闸"]},
        {"key": "skirt_guard",      "name": "围裙板",     "keywords": ["围裙", "裙板", "skirt"]},
    ],
    "moving_walkway": [
        {"key": "pallet",           "name": "踏板",       "keywords": ["踏板", "pallet", "板带"]},
        {"key": "handrail",         "name": "扶手带",     "keywords": ["扶手", "handrail"]},
        {"key": "comb_plate",       "name": "梳齿板",     "keywords": ["梳齿", "comb"]},
        {"key": "drive_chain",      "name": "驱动链",     "keywords": ["驱动链", "链条", "chain"]},
        {"key": "main_drive",       "name": "主驱动",     "keywords": ["主驱动", "电机", "motor"]},
        {"key": "control_cabinet",  "name": "控制柜",     "keywords": ["控制柜", "控制", "cabinet"]},
        {"key": "brake",            "name": "制动器",     "keywords": ["制动", "刹车", "brake"]},
    ],
}

router = APIRouter(prefix="/api/devices", tags=["devices"])


def success(data: dict | list | None = None, message: str = "success") -> dict:
    return {"code": 200, "message": message, "data": data or {}}


@router.post("", response_model=DeviceResponse)
def create_device(
    payload: DeviceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "auditor"])),
):
    try:
        device = DeviceService.create_device(db, payload, current_user.id)
        return success(data=DeviceService.to_dict(device))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库操作失败：{exc}",
        ) from exc


@router.get("", response_model=DeviceResponse)
def list_devices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    keyword: str | None = None,
    device_type: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        total, items = DeviceService.list_devices(
            db=db,
            page=page,
            page_size=page_size,
            keyword=keyword,
            device_type=device_type,
            status=status,
        )
        return success(
            data={
                "total": total,
                "page": page,
                "page_size": page_size,
                "items": [DeviceService.to_dict(item) for item in items],
            }
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库查询失败：{exc}",
        ) from exc


@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(
    device_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    device = DeviceService.get_by_id(db, device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="设备不存在")
    return success(data=DeviceService.to_dict(device))


@router.put("/{device_id}", response_model=DeviceResponse)
def update_device(
    device_id: int,
    payload: DeviceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "auditor"])),
):
    try:
        device = DeviceService.update_device(db, device_id, payload)
        return success(data=DeviceService.to_dict(device))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库操作失败：{exc}",
        ) from exc


@router.get("/{device_id}/components", response_model=DeviceResponse)
def get_device_components(
    device_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """获取设备各部件的运行状态（基于关联的故障报告推导）。"""
    device = DeviceService.get_by_id(db, device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="设备不存在")

    device_type = device.device_type or "traction_elevator"
    component_defs = DEVICE_COMPONENTS.get(device_type, DEVICE_COMPONENTS["traction_elevator"])

    # 查询该设备关联的所有未关闭故障报告
    fault_reports = (
        db.query(FaultReport)
        .filter(FaultReport.device_id == device_id)
        .filter(FaultReport.status.notin_(["closed", "resolved"]))
        .all()
    )

    # 设备整体状态
    device_status = device.status or "normal"

    # 为每个部件推导状态
    components = []
    for comp_def in component_defs:
        comp_status = "normal"
        fault_list = []
        description = "运行正常"

        # 匹配故障报告中的故障描述和故障码
        for fr in fault_reports:
            text = f"{fr.fault_description or ''} {fr.fault_code or ''} {fr.location or ''}".lower()
            matched = any(kw.lower() in text for kw in comp_def["keywords"])
            if matched:
                fault_list.append({
                    "report_no": fr.report_no,
                    "fault_code": fr.fault_code,
                    "description": fr.fault_description[:80] if fr.fault_description else "",
                    "status": fr.status,
                })

        if fault_list:
            # 有未解决的故障 → 故障状态
            comp_status = "fault"
            description = f"存在 {len(fault_list)} 个未解决故障"
        elif device_status == "maintenance":
            # 设备整体在维保中 → 部件也算维保中
            comp_status = "maintenance"
            description = "设备维保中"
        elif device_status == "fault":
            # 设备整体故障但未匹配到具体部件 → 标记为需关注
            comp_status = "warning"
            description = "设备存在故障，请关注"
        elif device_status == "disabled":
            comp_status = "disabled"
            description = "设备已停用"

        components.append({
            "key": comp_def["key"],
            "name": comp_def["name"],
            "status": comp_status,
            "description": description,
            "faults": fault_list,
        })

    return success(data={
        "device_id": device_id,
        "device_type": device_type,
        "device_status": device_status,
        "components": components,
    })
def delete_device(
    device_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    try:
        DeviceService.delete_device(db, device_id)
        return success(data={"device_id": device_id}, message="删除成功")
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库操作失败：{exc}",
        ) from exc

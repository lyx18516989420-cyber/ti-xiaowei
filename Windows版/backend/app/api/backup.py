import json
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.auth import get_current_active_user, require_roles
from app.core.database import Base, get_db, engine
from app.models.user import User

router = APIRouter(prefix="/api/backup", tags=["backup"])

# 白名单：仅允许导出的表名（审计日志表体积大，跳过）
EXPORT_TABLES = {
    "users", "roles", "devices", "inspection_templates", "inspection_template_steps",
    "inspection_orders", "inspection_order_steps", "fault_reports", "fault_images",
    "maintenance_records", "repair_cases", "case_audit_records",
    "knowledge_files", "knowledge_chunks", "qa_records",
}


def _safe_table_name(table_name: str) -> str:
    """验证表名是否在白名单中，防止 SQL 注入。"""
    if table_name not in EXPORT_TABLES:
        raise ValueError(f"不允许操作表: {table_name}")
    return table_name


@router.post("/export")
def export_backup(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    """导出所有表数据为 JSON"""
    try:
        inspector = inspect(engine)
        all_tables = inspector.get_table_names()
        backup_data = {}

        for table_name in all_tables:
            if table_name not in EXPORT_TABLES:
                continue
            # 使用白名单验证后的表名（兼容 SQLite/MySQL 引号）
            q = '"' if engine.dialect.name == "sqlite" else "`"
            result = db.execute(text(f"SELECT * FROM {q}{_safe_table_name(table_name)}{q}"))
            columns = list(result.keys())
            rows = []
            for row in result.fetchall():
                row_dict = {}
                for col_name, val in zip(columns, row):
                    if isinstance(val, (bytes,)):
                        row_dict[col_name] = val.hex() if val else None
                    elif hasattr(val, 'isoformat'):
                        row_dict[col_name] = val.isoformat()
                    else:
                        row_dict[col_name] = val
                rows.append(row_dict)
            backup_data[table_name] = rows

        return JSONResponse(content={
            "code": 200,
            "message": "success",
            "data": backup_data,
        })
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))


@router.post("/import")
def import_backup(
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    """从 JSON 文件恢复数据（先清空目标表再插入，确保数据完全覆盖）"""
    if not file.filename or not file.filename.endswith('.json'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请上传 .json 备份文件")

    try:
        content = file.file.read()
        backup_data = json.loads(content)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="文件格式错误，无法解析 JSON")

    # 兼容两种格式：裸 {table: rows} 或 {code, message, data: {table: rows}}
    if "data" in backup_data and isinstance(backup_data["data"], dict):
        backup_data = backup_data["data"]

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    # 导入顺序：先无外键依赖的表，后有依赖的
    IMPORT_ORDER = [
        "roles", "users",
        "devices", "inspection_templates", "inspection_template_steps",
        "inspection_orders", "inspection_order_steps",
        "fault_reports", "fault_images",
        "maintenance_records", "repair_cases", "case_audit_records",
        "knowledge_files", "knowledge_chunks", "qa_records",
    ]

    imported = 0
    errors = []

    dialect_name = engine.dialect.name
    q = '"' if dialect_name == "sqlite" else "`"

    for table_name in IMPORT_ORDER:
        if table_name not in backup_data:
            continue
        rows = backup_data[table_name]
        if not isinstance(rows, list) or not rows:
            continue
        if table_name not in existing_tables:
            errors.append(f"表 '{table_name}' 不存在，已跳过")
            continue

        columns = list(rows[0].keys())
        safe_columns = [col for col in columns if col.isidentifier()]
        if not safe_columns:
            errors.append(f"表 '{table_name}' 列名无效，已跳过")
            continue

        safe_table = f"{q}{_safe_table_name(table_name)}{q}"
        col_names = ", ".join([f"{q}{col}{q}" for col in safe_columns])
        placeholders = ", ".join([f":{col}" for col in safe_columns])

        try:
            # 先清空表（DELETE 比 TRUNCATE 兼容性好，SQLite 不支持 TRUNCATE）
            db.execute(text(f"DELETE FROM {safe_table}"))

            # 逐行插入
            for row in rows:
                # 只取 safe_columns 中的字段，避免多余字段报错
                row_data = {col: row.get(col) for col in safe_columns}
                db.execute(
                    text(f"INSERT INTO {safe_table} ({col_names}) VALUES ({placeholders})"),
                    row_data,
                )
            db.commit()
            imported += len(rows)
        except (SQLAlchemyError, ValueError) as exc:
            db.rollback()
            errors.append(f"导入表 '{table_name}' 失败: {exc}")

    # 处理 backup_data 中有但不在 IMPORT_ORDER 中的表
    for table_name, rows in backup_data.items():
        if table_name in IMPORT_ORDER:
            continue
        if not isinstance(rows, list) or not rows:
            continue
        if table_name not in EXPORT_TABLES:
            errors.append(f"表 '{table_name}' 不在白名单中，已跳过")
            continue
        if table_name not in existing_tables:
            errors.append(f"表 '{table_name}' 不存在，已跳过")
            continue

        columns = list(rows[0].keys())
        safe_columns = [col for col in columns if col.isidentifier()]
        if not safe_columns:
            continue

        safe_table = f"{q}{_safe_table_name(table_name)}{q}"
        col_names = ", ".join([f"{q}{col}{q}" for col in safe_columns])
        placeholders = ", ".join([f":{col}" for col in safe_columns])

        try:
            db.execute(text(f"DELETE FROM {safe_table}"))
            for row in rows:
                row_data = {col: row.get(col) for col in safe_columns}
                db.execute(
                    text(f"INSERT INTO {safe_table} ({col_names}) VALUES ({placeholders})"),
                    row_data,
                )
            db.commit()
            imported += len(rows)
        except (SQLAlchemyError, ValueError) as exc:
            db.rollback()
            errors.append(f"导入表 '{table_name}' 失败: {exc}")

    return {
        "code": 200,
        "message": f"成功导入 {imported} 条记录" + (f"，{len(errors)} 个错误" if errors else ""),
        "data": {"imported": imported, "errors": errors},
    }

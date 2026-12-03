import sys

from sqlalchemy import inspect, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import Base, engine
from app.core.security import get_password_hash
from app.models import (
    CaseAuditRecord,
    Device,
    FaultImage,
    FaultReport,
    InspectionOrder,
    InspectionOrderStep,
    InspectionTemplate,
    InspectionTemplateStep,
    MaintenanceRecord,
    Role,
    RepairCase,
    User,
)


DEFAULT_ROLES = [
    {"name": "admin", "description": "管理员"},
    {"name": "worker", "description": "维保人员"},
    {"name": "auditor", "description": "审核员"},
]

DEFAULT_ADMIN = {
    "username": "admin",
    "password": "admin123456",
    "real_name": "系统管理员",
}


def ensure_knowledge_chunk_file_id_nullable() -> None:
    inspector = inspect(engine)
    columns = inspector.get_columns("knowledge_chunks")
    file_id_column = next((column for column in columns if column["name"] == "file_id"), None)
    if file_id_column is None or file_id_column.get("nullable"):
        return

    if engine.dialect.name == "mysql":
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE knowledge_chunks MODIFY COLUMN file_id INT NULL"))
        print("已将 knowledge_chunks.file_id 调整为可空，用于检修案例入库")
    elif engine.dialect.name == "sqlite":
        # SQLite 不支持 ALTER COLUMN，建表时模型已定义 nullable=True 即可
        print("SQLite: knowledge_chunks.file_id 可空性由模型定义决定，跳过迁移")
    else:
        print(f"跳过 knowledge_chunks.file_id 可空迁移：不支持的数据库 {engine.dialect.name}")


def ensure_knowledge_indexes() -> None:
    """为 knowledge_chunks 创建全文索引和复合索引以优化搜索性能"""
    if engine is None:
        return

    dialect = engine.dialect.name

    if dialect == "mysql":
        with engine.begin() as connection:
            try:
                connection.execute(text(
                    "CREATE FULLTEXT INDEX IF NOT EXISTS ft_knowledge_chunks_content "
                    "ON knowledge_chunks(content)"
                ))
                print("已创建 knowledge_chunks.content 全文索引")
            except SQLAlchemyError:
                print("knowledge_chunks.content 全文索引已存在或创建失败")

            try:
                connection.execute(text(
                    "CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_file_chunk "
                    "ON knowledge_chunks(file_id, chunk_index)"
                ))
                print("已创建 knowledge_chunks(file_id, chunk_index) 复合索引")
            except SQLAlchemyError:
                print("knowledge_chunks 复合索引已存在")
    elif dialect == "sqlite":
        with engine.begin() as connection:
            try:
                connection.execute(text(
                    "CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_content "
                    "ON knowledge_chunks(content)"
                ))
                print("已创建 knowledge_chunks.content 索引(SQLite)")
            except SQLAlchemyError:
                print("knowledge_chunks.content 索引已存在")

            try:
                connection.execute(text(
                    "CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_file_chunk "
                    "ON knowledge_chunks(file_id, chunk_index)"
                ))
                print("已创建 knowledge_chunks(file_id, chunk_index) 复合索引")
            except SQLAlchemyError:
                print("knowledge_chunks 复合索引已存在")


def init_roles(db: Session) -> dict[str, Role]:
    roles: dict[str, Role] = {}
    for role_data in DEFAULT_ROLES:
        role = db.scalar(select(Role).where(Role.name == role_data["name"]))
        if role is None:
            role = Role(**role_data)
            db.add(role)
            db.flush()
            print(f"已创建角色：{role.name}")
        else:
            print(f"角色已存在：{role.name}")
        roles[role.name] = role
    return roles


def init_default_admin(db: Session, admin_role: Role) -> None:
    admin = db.scalar(select(User).where(User.username == DEFAULT_ADMIN["username"]))
    if admin is not None:
        print("默认管理员已存在：admin")
        return

    admin = User(
        username=DEFAULT_ADMIN["username"],
        password_hash=get_password_hash(DEFAULT_ADMIN["password"]),
        real_name=DEFAULT_ADMIN["real_name"],
        role_id=admin_role.id,
        is_active=True,
    )
    db.add(admin)
    print("已创建默认管理员：admin / admin123456")


def init_database() -> None:
    if engine is None:
        print("数据库未配置，请先在 .env 中设置 DATABASE_URL")
        sys.exit(1)

    try:
        Base.metadata.create_all(bind=engine)
        ensure_knowledge_chunk_file_id_nullable()
        ensure_knowledge_indexes()
        with Session(engine) as db:
            roles = init_roles(db)
            init_default_admin(db, roles["admin"])
            db.commit()
        print("数据库初始化完成")
    except SQLAlchemyError as exc:
        print(f"数据库初始化失败：{exc}")
        sys.exit(1)


if __name__ == "__main__":
    init_database()

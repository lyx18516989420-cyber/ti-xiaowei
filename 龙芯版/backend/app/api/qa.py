from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.auth import get_current_active_user
from app.core.database import get_db
from app.models.knowledge import KnowledgeChunk, KnowledgeFile
from app.models.user import User
from app.models.qa import QARecord
from app.schemas.qa import RepairAdviceRequest, RepairAdviceResponse
from app.services.qa_service import QAService
from datetime import datetime
import os
import tempfile
from pathlib import Path

router = APIRouter(prefix="/api/qa", tags=["qa"])


def success(data: dict | list | None = None, message: str = "success") -> dict:
    return {"code": 200, "message": message, "data": data or {}}


@router.post("/repair-advice", response_model=RepairAdviceResponse)
def generate_repair_advice(
    payload: RepairAdviceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        record, references = QAService.generate_repair_advice(
            db=db,
            user_id=current_user.id,
            device_name=payload.device_name,
            device_model=payload.device_model,
            fault_description=payload.fault_description,
            top_k=payload.top_k,
        )
        return success(
            data={
                "record_id": record.id,
                "answer": record.answer,
                "references": references,
            }
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库操作失败：{exc}",
        ) from exc


@router.post("/repair-advice/multimodal")
async def generate_repair_advice_multimodal(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    text: str = Form(..., description="故障现象文字描述"),
    device_model: str | None = Form(default=None, description="设备型号"),
    device_name: str | None = Form(default=None, description="设备名称"),
    top_k: int = Form(default=5, ge=1, le=20),
    image: UploadFile | None = File(default=None, description="故障现场图片"),
):
    """多模态检修建议生成：图片 + 文本 + 设备型号 → 视觉分析 → 知识库检索 → LLM 生成检修建议。

    融合多模态故障检索与智能检修建议生成，一次调用完成「检索+建议」闭环。
    - 若提供图片：自动调用视觉模型分析图片内容，与文字描述组合检索知识库
    - 若未提供图片：退化为纯文本检索 + 建议生成
    - 返回：检修建议、视觉识别结果、知识库参考来源、QA记录ID
    """
    text = text.strip()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="故障现象文字描述不能为空",
        )

    image_path: Path | None = None
    tmp_path: Path | None = None

    # 若提供图片，先保存为临时文件
    if image:
        image_data = await image.read()
        if image_data:
            suffix = Path(image.filename or "upload.jpg").suffix.lower() or ".jpg"
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(image_data)
                    tmp_path = Path(tmp.name)
                image_path = tmp_path
            except OSError:
                image_path = None

    try:
        record, references, vision_result = QAService.generate_repair_advice_multimodal(
            db=db,
            user_id=current_user.id,
            fault_description=text,
            device_name=device_name,
            device_model=device_model,
            image_path=image_path,
            top_k=top_k,
        )
        return success(
            data={
                "record_id": record.id,
                "answer": record.answer,
                "references": references,
                "vision_result": vision_result,
                "status": record.status,
            }
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库操作失败：{exc}",
        ) from exc
    finally:
        if tmp_path and tmp_path.exists():
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


@router.get("/records")
def list_qa_records(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    keyword: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """获取检修建议历史记录列表"""
    try:
        query = db.query(QARecord).order_by(QARecord.created_at.desc())

        if status_filter:
            query = query.filter(QARecord.status == status_filter)

        if keyword:
            like_pattern = f"%{keyword}%"
            query = query.filter(
                (QARecord.fault_description.like(like_pattern))
                | (QARecord.device_name.like(like_pattern))
                | (QARecord.answer.like(like_pattern))
            )

        total = query.count()
        records = query.offset((page - 1) * page_size).limit(page_size).all()

        items = []
        for r in records:
            # 查关联用户名
            user = db.query(User).filter(User.id == r.user_id).first()
            items.append({
                "id": r.id,
                "user_id": r.user_id,
                "username": user.username if user else "-",
                "device_name": r.device_name,
                "device_model": r.device_model,
                "fault_description": r.fault_description,
                "answer": r.answer,
                "references_json": r.references_json,
                "llm_model": r.llm_model,
                "status": r.status,
                "error_message": r.error_message,
                "is_correct": r.is_correct,
                "correction": r.correction,
                "correction_note": r.correction_note,
                "corrected_at": r.corrected_at,
                "saved_to_knowledge": r.saved_to_knowledge,
                "created_at": r.created_at,
            })

        return success(data={
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": items,
        })
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库查询失败：{exc}",
        ) from exc


@router.get("/records/{record_id}")
def get_qa_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """获取单条检修建议记录详情"""
    record = db.query(QARecord).filter(QARecord.id == record_id).first()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在")

    user = db.query(User).filter(User.id == record.user_id).first()
    return success(data={
        "id": record.id,
        "user_id": record.user_id,
        "username": user.username if user else "-",
        "device_name": record.device_name,
        "device_model": record.device_model,
        "fault_description": record.fault_description,
        "retrieved_context": record.retrieved_context,
        "answer": record.answer,
        "references_json": record.references_json,
        "llm_model": record.llm_model,
        "status": record.status,
        "error_message": record.error_message,
        "is_correct": record.is_correct,
        "correction": record.correction,
        "correction_note": record.correction_note,
        "corrected_at": record.corrected_at,
        "saved_to_knowledge": record.saved_to_knowledge,
        "created_at": record.created_at,
    })


@router.put("/records/{record_id}/annotate")
def annotate_qa_record(
    record_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """对 LLM 输出进行标注与修正。

    请求体：
    {
        "is_correct": "correct" | "partial" | "incorrect",   // 标注结果
        "correction": "修正后的建议内容",                      // 可选，用户修正的文本
        "correction_note": "标注说明",                        // 可选，标注备注
        "save_to_knowledge": false                            // 可选，是否将修正内容回写知识库
    }
    """
    record = db.query(QARecord).filter(QARecord.id == record_id).first()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在")

    is_correct = payload.get("is_correct")
    if is_correct not in ("correct", "partial", "incorrect"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="is_correct 必须为 correct / partial / incorrect",
        )

    correction = payload.get("correction", "").strip()
    correction_note = payload.get("correction_note", "").strip()
    save_to_knowledge = payload.get("save_to_knowledge", False)

    record.is_correct = is_correct
    record.correction = correction if correction else None
    record.correction_note = correction_note if correction_note else None
    record.corrected_by = current_user.id
    record.corrected_at = datetime.now()

    # 如果需要回写知识库
    if save_to_knowledge and correction:
        # 创建新的知识库 chunk，将修正内容作为知识沉淀
        knowledge_chunk = KnowledgeChunk(
            file_id=None,  # 不关联文件，作为独立知识片段
            chunk_index=0,
            title=f"检修建议修正 - {record.device_name or record.fault_description[:30]}",
            content=correction,
            metadata_json={
                "source": "qa_annotation",
                "qa_record_id": record.id,
                "annotated_by": current_user.username,
                "device_name": record.device_name,
                "device_model": record.device_model,
                "fault_description": record.fault_description,
                "is_correct": is_correct,
                "correction_note": correction_note,
            },
        )
        db.add(knowledge_chunk)
        record.saved_to_knowledge = True

    try:
        db.commit()
        db.refresh(record)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库操作失败：{exc}",
        ) from exc

    return success(data={
        "id": record.id,
        "is_correct": record.is_correct,
        "correction": record.correction,
        "correction_note": record.correction_note,
        "corrected_at": record.corrected_at,
        "saved_to_knowledge": record.saved_to_knowledge,
        "message": "标注成功" + ("，修正内容已回写知识库" if record.saved_to_knowledge else ""),
    })

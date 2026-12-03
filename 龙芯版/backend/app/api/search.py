import base64
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.auth import get_current_active_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.search import SearchRequest, SearchResponse
from app.services.search_service import SearchService
from app.services.vision_client import VisionClient

router = APIRouter(prefix="/api/search", tags=["search"])


def success(data: dict | list | None = None, message: str = "success") -> dict:
    return {"code": 200, "message": message, "data": data or {}}


# 多模态检索的视觉分析提示词
MULTIMODAL_VISION_PROMPT = """请分析这张电梯/扶梯设备图片，重点识别：
1. 图片中可见的设备类型（电梯或扶梯）
2. 图片中可见的部件名称（如门系统、轿厢、梯级、扶手带、梳齿板、控制柜等）
3. 可见的故障现象或异常状态（如有）
4. 图片中出现的文字信息（如故障码、型号铭牌、标签等）
请用简洁的关键词和短句输出识别结果，便于后续知识库检索。"""


@router.post("", response_model=SearchResponse)
def search_knowledge(
    payload: SearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    try:
        results = SearchService.search(
            db=db,
            query=payload.query,
            top_k=payload.top_k,
            document_type=payload.document_type,
            file_id=payload.file_id,
        )
        return success(
            data={
                "query": payload.query,
                "total": len(results),
                "results": [item.to_dict() for item in results],
            }
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库查询失败：{exc}",
        ) from exc


@router.post("/semantic")
def semantic_search(
    payload: SearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """语义检索：基于 embedding 或 TF-IDF 的语义匹配，超越关键词精确匹配。

    自动选择最优策略：
    - 如果 LLM API 支持 /embeddings 端点 → 使用 embedding 语义检索
    - 否则 → 使用 TF-IDF 增强语义匹配（中文2-gram + 逆文档频率）
    """
    from app.models.knowledge import KnowledgeChunk, KnowledgeFile
    from app.services.embedding_service import SemanticSearchService
    from sqlalchemy import or_, select

    try:
        # 加载所有 chunk
        stmt = (
            select(KnowledgeChunk, KnowledgeFile)
            .outerjoin(KnowledgeFile, KnowledgeChunk.file_id == KnowledgeFile.id)
        )
        if payload.document_type:
            stmt = stmt.where(KnowledgeFile.document_type == payload.document_type)
        if payload.file_id:
            stmt = stmt.where(KnowledgeChunk.file_id == payload.file_id)

        all_rows = db.execute(stmt).all()
        if not all_rows:
            return success(data={
                "query": payload.query,
                "mode": "none",
                "total": 0,
                "results": [],
            })

        chunks = []
        for chunk, kf in all_rows:
            chunks.append({
                "id": chunk.id,
                "chunk_id": chunk.id,
                "file_id": chunk.file_id,
                "source_file_name": kf.original_filename if kf else "repair_case",
                "document_type": kf.document_type if kf else "fault_case",
                "chunk_index": chunk.chunk_index,
                "title": chunk.title,
                "content": chunk.content,
            })

        # 语义检索
        service = SemanticSearchService()
        results = service.search(
            query=payload.query,
            chunks=chunks,
            top_k=payload.top_k,
        )

        return success(data={
            "query": payload.query,
            "mode": service.mode,
            "total": len(results),
            "results": results,
        })
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库查询失败：{exc}",
        ) from exc


@router.post("/multimodal")
async def multimodal_search(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    text: str | None = Form(default=None, description="可选的文本描述"),
    device_model: str | None = Form(default=None, description="设备型号"),
    top_k: int = Form(default=5, ge=1, le=50),
    image: UploadFile | None = File(default=None, description="故障现场图片"),
):
    """多模态知识检索：支持文本+图片+设备型号输入，实现跨模态匹配。

    流程：
    1. 如有图片 → 调用视觉模型分析图片，提取文字描述
    2. 将图片识别结果 + 用户文本 + 设备型号组合为增强查询
    3. 用增强查询进行知识库检索
    4. 返回检索结果 + 图片识别结果
    """
    if not text and not image:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请至少提供文本描述或图片",
        )

    vision_result = None
    combined_query_parts = []

    # 处理图片
    if image:
        # 读取图片数据
        image_data = await image.read()
        if not image_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="图片数据为空",
            )

        # 写入临时文件
        suffix = Path(image.filename or "upload.jpg").suffix.lower() or ".jpg"
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(image_data)
                tmp_path = Path(tmp.name)

            # 调用视觉模型分析图片
            try:
                vision_client = VisionClient()
                vision_result = vision_client.analyze_image(
                    image_path=tmp_path,
                    prompt=MULTIMODAL_VISION_PROMPT,
                )
                if vision_result:
                    combined_query_parts.append(vision_result)
            except RuntimeError as exc:
                # 视觉模型不可用时降级：仅使用文本检索
                vision_result = f"[视觉分析失败: {str(exc)[:100]}]"
        finally:
            if tmp_path and tmp_path.exists():
                os.unlink(tmp_path)

    # 组合用户文本
    if text:
        combined_query_parts.append(text.strip())

    # 组合设备型号
    if device_model:
        combined_query_parts.append(f"设备型号:{device_model.strip()}")

    # 构建增强查询
    combined_query = " ".join(combined_query_parts)
    if not combined_query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="组合查询内容为空",
        )

    try:
        results = SearchService.search(
            db=db,
            query=combined_query,
            top_k=top_k,
        )
        return success(
            data={
                "query": combined_query,
                "vision_result": vision_result,
                "text_input": text,
                "device_model": device_model,
                "total": len(results),
                "results": [item.to_dict() for item in results],
            }
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"数据库查询失败：{exc}",
        ) from exc

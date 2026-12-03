from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.qa import QARecord
from app.services.llm_client import LLMClient
from app.services.search_service import SearchResult, SearchService
from app.services.vision_client import VisionClient


class QAService:
    SYSTEM_PROMPT = (
        '你是电梯/扶梯维保知识助手，面向持证维保人员提供检修辅助建议。\n'
        '\n'
        '核心规则（必须严格遵守）：\n'
        '1. 先检索知识库，仅基于知识库中已有的内容回答。如果知识库中没有相关信息，'
        '明确告知「当前知识库未收录该故障的相关资料」，不要猜测或编造。\n'
        '2. 不要编造不存在的标准编号（如GB7588）、法规条款、厂家手册章节号、故障码含义。\n'
        '3. 不要使用「百分百确定」「绝对安全」「保证解决」等绝对化表达。\n'
        '4. 不要输出 markdown 格式符号（不要用 #、**、-、*、` 等标记），'
        '用纯文本自然段落表达。\n'
        '5. 回答要简洁，每部分3-5句话即可，避免冗长。'
    )

    @staticmethod
    def _build_references(results: list[SearchResult]) -> list[dict]:
        return [
            {
                "chunk_id": item.chunk_id,
                "file_id": item.file_id,
                "source_file_name": item.source_file_name,
                "document_type": item.document_type,
                "chunk_index": item.chunk_index,
                "score": item.score,
            }
            for item in results
        ]

    @staticmethod
    def _build_context(results: list[SearchResult]) -> str:
        if not results:
            return "当前知识库未检索到直接相关资料。"

        context_items = []
        for index, item in enumerate(results, start=1):
            content = item.content.strip()
            if len(content) > 1200:
                content = f"{content[:1200]}..."
            context_items.append(
                f"[{index}] 来源文件：{item.source_file_name}，文档类型：{item.document_type}，"
                f"chunk_id：{item.chunk_id}，内容：{content}"
            )
        return "\n\n".join(context_items)

    @staticmethod
    def _build_user_prompt(
        device_name: str | None,
        device_model: str | None,
        fault_description: str,
        context: str,
        has_context: bool,
    ) -> str:
        if not has_context:
            return (
                f'设备名称：{device_name or "未提供"}\n'
                f'设备型号：{device_model or "未提供"}\n'
                f'故障现象：{fault_description}\n'
                '\n'
                '当前知识库未检索到与该故障直接相关的资料。'
                '请用2-3句话简要说明该故障的常见可能原因，'
                '并强调「建议查阅设备厂家维修手册或联系技术支持」，不要编造具体检修步骤。'
            )
        return (
            f'设备名称：{device_name or "未提供"}\n'
            f'设备型号：{device_model or "未提供"}\n'
            f'故障现象：{fault_description}\n'
            '\n'
            f'知识库检索结果（仅基于以下内容回答）：\n{context}\n'
            '\n'
            '请严格按以下结构输出（纯文本，不要用 markdown 符号如 #、**、- 等）：\n'
            '1. 故障概述（1-2句）\n'
            '2. 可能原因（列出2-3条，每条一句话）\n'
            '3. 检修步骤（列出2-4步，每步一句话）\n'
            '4. 安全提示（1-2条关键提醒）\n'
            '5. 参考来源（注明来自知识库中哪个文件）\n'
            '\n'
            '要求：简洁扼要，总计不超过300字。如果某部分知识库中没有信息，写明「知识库未收录该部分内容」。'
        )

    @staticmethod
    def _save_record(
        db: Session,
        user_id: int,
        device_name: str | None,
        device_model: str | None,
        fault_description: str,
        retrieved_context: str,
        references: list[dict],
        answer: str | None,
        status: str,
        error_message: str | None = None,
    ) -> QARecord:
        record = QARecord(
            user_id=user_id,
            device_name=device_name,
            device_model=device_model,
            fault_description=fault_description,
            retrieved_context=retrieved_context,
            answer=answer,
            references_json=references,
            llm_model=settings.llm_model,
            status=status,
            error_message=error_message,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def generate_repair_advice(
        db: Session,
        user_id: int,
        device_name: str | None,
        device_model: str | None,
        fault_description: str,
        top_k: int = 5,
    ) -> tuple[QARecord, list[dict]]:
        search_results = SearchService.search(db=db, query=fault_description, top_k=top_k)
        references = QAService._build_references(search_results)
        context = QAService._build_context(search_results)
        has_context = bool(search_results)

        # 防幻觉：知识库无匹配时，不调用 LLM，直接返回安全提示
        if not has_context:
            safe_answer = (
                "当前知识库未收录与该故障相关的资料，无法提供具体检修建议。\n"
                "建议：\n"
                "1. 查阅设备厂家提供的维修手册或技术图纸\n"
                "2. 联系设备厂家技术支持热线\n"
                "3. 参考同型号设备的历史维修记录\n"
                "4. 所有检修操作必须由持证维保人员执行"
            )
            record = QAService._save_record(
                db=db,
                user_id=user_id,
                device_name=device_name,
                device_model=device_model,
                fault_description=fault_description,
                retrieved_context=context,
                references=references,
                answer=safe_answer,
                status="no_context",
            )
            return record, references

        user_prompt = QAService._build_user_prompt(
            device_name=device_name,
            device_model=device_model,
            fault_description=fault_description,
            context=context,
            has_context=True,
        )

        try:
            answer = LLMClient().chat(QAService.SYSTEM_PROMPT, user_prompt)
            record = QAService._save_record(
                db=db,
                user_id=user_id,
                device_name=device_name,
                device_model=device_model,
                fault_description=fault_description,
                retrieved_context=context,
                references=references,
                answer=answer,
                status="success",
            )
            return record, references
        except Exception as exc:
            db.rollback()
            error_message = str(exc)
            try:
                QAService._save_record(
                    db=db,
                    user_id=user_id,
                    device_name=device_name,
                    device_model=device_model,
                    fault_description=fault_description,
                    retrieved_context=context,
                    references=references,
                    answer=None,
                    status="failed",
                    error_message=error_message,
                )
            except SQLAlchemyError:
                db.rollback()
            raise RuntimeError(error_message) from exc

    # 多模态视觉分析提示词（与 search.py 中保持一致）
    MULTIMODAL_VISION_PROMPT = """请分析这张电梯/扶梯设备图片，重点识别：
1. 图片中可见的设备类型（电梯或扶梯）
2. 图片中可见的部件名称（如门系统、轿厢、梯级、扶手带、梳齿板、控制柜等）
3. 可见的故障现象或异常状态（如有）
4. 图片中出现的文字信息（如故障码、型号铭牌、标签等）
请用简洁的关键词和短句输出识别结果，便于后续知识库检索。"""

    @staticmethod
    def _build_multimodal_user_prompt(
        device_name: str | None,
        device_model: str | None,
        fault_description: str,
        vision_result: str | None,
        context: str,
        has_context: bool,
    ) -> str:
        """构造多模态场景下的用户提示词，将视觉识别结果融入。"""
        vision_section = (
            f'视觉模型识别结果：{vision_result}\n\n'
            if vision_result
            else ''
        )

        if not has_context:
            return (
                f'设备名称：{device_name or "未提供"}\n'
                f'设备型号：{device_model or "未提供"}\n'
                f'故障现象：{fault_description}\n'
                f'{vision_section}'
                '当前知识库未检索到与该故障直接相关的资料。'
                '请结合视觉识别结果和故障现象，用3-4句话简要说明该故障的常见可能原因，'
                '并强调「建议查阅设备厂家维修手册或联系技术支持」，不要编造具体检修步骤。'
            )

        return (
            f'设备名称：{device_name or "未提供"}\n'
            f'设备型号：{device_model or "未提供"}\n'
            f'故障现象：{fault_description}\n'
            f'{vision_section}'
            f'知识库检索结果（仅基于以下内容回答）：\n{context}\n'
            '\n'
            '请严格按以下结构输出（纯文本，不要用 markdown 符号如 #、**、- 等）：\n'
            '1. 故障概述（1-2句，结合视觉识别结果和故障现象）\n'
            '2. 可能原因（列出2-3条，每条一句话）\n'
            '3. 检修步骤（列出2-4步，每步一句话）\n'
            '4. 安全提示（1-2条关键提醒）\n'
            '5. 参考来源（注明来自知识库中哪个文件）\n'
            '\n'
            '要求：简洁扼要，总计不超过350字。如果某部分知识库中没有信息，写明「知识库未收录该部分内容」。'
        )

    @staticmethod
    def generate_repair_advice_multimodal(
        db: Session,
        user_id: int,
        fault_description: str,
        device_name: str | None = None,
        device_model: str | None = None,
        image_path: str | Path | None = None,
        vision_result_override: str | None = None,
        top_k: int = 5,
    ) -> tuple[QARecord, list[dict], str | None]:
        """多模态检修建议生成：图片 + 文本 + 设备型号 → 视觉分析 → 知识库检索 → LLM 生成建议。

        - 若 image_path 提供且视觉模型可用 → 自动分析图片得到 vision_result
        - 若 vision_result_override 提供则直接使用（避免重复调用视觉模型）
        - 若两者皆无 → 退化为纯文本检修建议生成

        返回 (QARecord, references, vision_result)
        """
        vision_result: str | None = None

        # 1. 视觉分析
        if vision_result_override:
            vision_result = vision_result_override
        elif image_path:
            try:
                vision_client = VisionClient()
                vision_result = vision_client.analyze_image(
                    image_path=image_path,
                    prompt=QAService.MULTIMODAL_VISION_PROMPT,
                )
            except RuntimeError:
                # 视觉模型不可用时降级：仅使用文本
                vision_result = None

        # 2. 组合增强查询
        query_parts: list[str] = []
        if vision_result:
            query_parts.append(vision_result)
        query_parts.append(fault_description)
        if device_model:
            query_parts.append(f"设备型号:{device_model}")
        combined_query = " ".join(query_parts)

        # 3. 知识库检索
        search_results = SearchService.search(db=db, query=combined_query, top_k=top_k)
        references = QAService._build_references(search_results)
        context = QAService._build_context(search_results)
        has_context = bool(search_results)

        # 4. 防幻觉：无知识库匹配时返回安全提示
        if not has_context:
            safe_answer = (
                "当前知识库未收录与该故障相关的资料，无法提供具体检修建议。\n"
                "建议：\n"
                "1. 查阅设备厂家提供的维修手册或技术图纸\n"
                "2. 联系设备厂家技术支持热线\n"
                "3. 参考同型号设备的历史维修记录\n"
                "4. 所有检修操作必须由持证维保人员执行"
            )
            # 多模态场景下，记录的故障描述同时包含视觉识别结果便于追溯
            record_fault_desc = fault_description
            if vision_result:
                record_fault_desc = f"{fault_description} [视觉识别: {vision_result[:200]}]"
            record = QAService._save_record(
                db=db,
                user_id=user_id,
                device_name=device_name,
                device_model=device_model,
                fault_description=record_fault_desc,
                retrieved_context=context,
                references=references,
                answer=safe_answer,
                status="no_context",
            )
            return record, references, vision_result

        # 5. 调用 LLM 生成建议
        user_prompt = QAService._build_multimodal_user_prompt(
            device_name=device_name,
            device_model=device_model,
            fault_description=fault_description,
            vision_result=vision_result,
            context=context,
            has_context=True,
        )

        try:
            answer = LLMClient().chat(QAService.SYSTEM_PROMPT, user_prompt)
            record_fault_desc = fault_description
            if vision_result:
                record_fault_desc = f"{fault_description} [视觉识别: {vision_result[:200]}]"
            record = QAService._save_record(
                db=db,
                user_id=user_id,
                device_name=device_name,
                device_model=device_model,
                fault_description=record_fault_desc,
                retrieved_context=context,
                references=references,
                answer=answer,
                status="success",
            )
            return record, references, vision_result
        except Exception as exc:
            db.rollback()
            error_message = str(exc)
            try:
                QAService._save_record(
                    db=db,
                    user_id=user_id,
                    device_name=device_name,
                    device_model=device_model,
                    fault_description=fault_description,
                    retrieved_context=context,
                    references=references,
                    answer=None,
                    status="failed",
                    error_message=error_message,
                )
            except SQLAlchemyError:
                db.rollback()
            raise RuntimeError(error_message) from exc

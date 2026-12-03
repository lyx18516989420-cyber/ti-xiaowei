from typing import Any
import re

import httpx

from app.core.config import settings


LLM_CONFIG_ERROR = "大模型API未配置，请检查LLM_API_KEY、LLM_BASE_URL、LLM_MODEL"


def strip_markdown_formatting(text: str) -> str:
    """去除 LLM 输出中的 markdown 格式符号，保留纯文本。"""
    # 去除代码块标记
    text = re.sub(r'```\w*\n?', '', text)
    text = re.sub(r'```', '', text)
    # 去除标题标记 # ## ### 等
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # 去除粗体 **text** 和斜体 *text*
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # 去除列表标记 - * +（行首）
    text = re.sub(r'^[\s]*[-*+]\s+', '', text, flags=re.MULTILINE)
    # 去除有序列表的数字标记 "1. " -> ""
    text = re.sub(r'^\d+\.\s+', '', text, flags=re.MULTILINE)
    # 去除反引号
    text = text.replace('`', '')
    # 清理多余空行（最多保留一个空行）
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


class LLMClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.llm_api_key
        self.base_url = base_url if base_url is not None else settings.llm_base_url
        self.model = model if model is not None else settings.llm_model
        self.timeout = timeout

    def _validate_config(self) -> None:
        if not self.api_key or not self.base_url or not self.model:
            raise RuntimeError(LLM_CONFIG_ERROR)

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        self._validate_config()
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:500] if exc.response is not None else str(exc)
            raise RuntimeError(f"大模型API请求失败：HTTP {exc.response.status_code}，{detail}") from exc
        except httpx.RequestError as exc:
            raise RuntimeError(f"大模型API请求异常：{exc}") from exc
        except ValueError as exc:
            raise RuntimeError("大模型API返回内容不是有效JSON") from exc

        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("大模型API返回格式不符合OpenAI兼容格式") from exc

        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("大模型API返回内容为空")
        return strip_markdown_formatting(content)

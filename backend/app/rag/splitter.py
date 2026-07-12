"""
文本分割器。

将长文本按语义边界切成小块，保留重叠以确保上下文连贯。
使用 tiktoken 精确计算 token 数。
"""
import tiktoken

# DashScope text-embedding-v3 内部使用类似 Qwen 的 tokenizer。
# tiktoken 没有 Qwen tokenizer，用 cl100k_base（GPT-4 同款）近似估算 token 数。
ENCODING = tiktoken.get_encoding("cl100k_base")


def split_text(
    text: str, chunk_size: int = 1000, chunk_overlap: int = 200
) -> list[str]:
    """
    递归分割文本：
    1. 先按段落（\n\n）分割
    2. 段落仍超长则按句子（。！？\n）分割
    3. 句子仍超长则按 chunk_size 强制切分
    返回带重叠的文本块列表。
    """
    if not text.strip():
        return []

    paragraphs = text.split("\n\n")
    return _split_paragraphs(paragraphs, chunk_size, chunk_overlap)


def _split_paragraphs(
    paragraphs: list[str], chunk_size: int, chunk_overlap: int
) -> list[str]:
    """将段落列表组装成不超过 chunk_size token 的块"""
    chunks: list[str] = []
    current_chunk: list[str] = []
    current_tokens = 0

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        para_tokens = len(ENCODING.encode(para))

        if para_tokens > chunk_size:
            # 单个段落超长，按句子再切一次
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
            sub_chunks = _split_by_sentences(para, chunk_size, chunk_overlap)
            chunks.extend(sub_chunks)
            current_chunk = []
            current_tokens = 0
            continue

        if current_tokens + para_tokens > chunk_size:
            chunks.append("\n\n".join(current_chunk))
            # 保留 overlap：取最后一段作为新块的开头
            overlap_text = _get_overlap(current_chunk, chunk_overlap)
            current_chunk = [overlap_text] if overlap_text else []
            current_tokens = len(ENCODING.encode(overlap_text)) if overlap_text else 0

        current_chunk.append(para)
        current_tokens += para_tokens

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks


def _split_by_sentences(
    text: str, chunk_size: int, chunk_overlap: int
) -> list[str]:
    """在句子边界切分超长段落"""
    import re

    sentences = re.split(r"(?<=[。！？])\s*", text)
    sentences = [s.strip() for s in sentences if s.strip()]
    if len(sentences) <= 1:
        # 没有句号等标点，只能强制按字符切
        return _force_split(text, chunk_size, chunk_overlap)
    return _split_paragraphs(sentences, chunk_size, chunk_overlap)


def _force_split(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """强制按 chunk_size 字符切分（最后手段）"""
    tokens = ENCODING.encode(text)
    chunks = []
    start = 0
    while start < len(tokens):
        end = start + chunk_size
        chunk_tokens = tokens[start:end]
        chunks.append(ENCODING.decode(chunk_tokens))
        start = end - chunk_overlap
    return chunks


def _get_overlap(chunks: list[str], overlap_tokens: int) -> str:
    """从已有块列表中取出 overlap 所需的最后一部分文本"""
    if not chunks or overlap_tokens <= 0:
        return ""
    result = ""
    for c in reversed(chunks):
        result = c + "\n\n" + result if result else c
        if len(ENCODING.encode(result)) >= overlap_tokens:
            break
    return result


def count_tokens(text: str) -> int:
    return len(ENCODING.encode(text))

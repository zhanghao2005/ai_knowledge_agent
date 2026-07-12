"""
文档加载器 — 支持 PDF、Word、PPT、TXT、Markdown。

每种文件类型提取纯文本内容。
"""
import io
from pathlib import Path

from PyPDF2 import PdfReader


def load_pdf(file_path: str) -> str:
    """从 PDF 提取文本"""
    reader = PdfReader(file_path)
    texts = []
    for page in reader.pages:
        t = page.extract_text()
        if t:
            texts.append(t)
    return "\n".join(texts)


def load_docx(file_path: str) -> str:
    """从 Word (.docx) 提取文本"""
    from docx import Document as DocxDocument

    doc = DocxDocument(file_path)
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def load_pptx(file_path: str) -> str:
    """从 PPT (.pptx) 提取文本"""
    from pptx import Presentation

    prs = Presentation(file_path)
    texts = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    if para.text.strip():
                        texts.append(para.text)
    return "\n".join(texts)


def load_text(file_path: str) -> str:
    """加载纯文本文件（TXT、Markdown）"""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


LOADERS = {
    ".pdf": load_pdf,
    ".docx": load_docx,
    ".doc": load_docx,
    ".pptx": load_pptx,
    ".txt": load_text,
    ".md": load_text,
    ".csv": load_text,
    ".html": load_text,
    ".htm": load_text,
}


def load_document(file_path: str, file_type: str) -> str:
    """根据文件类型选择加载器，返回纯文本"""
    ext = f".{file_type.lstrip('.')}"
    loader = LOADERS.get(ext)
    if loader is None:
        raise ValueError(f"不支持的文件类型: {ext}")
    return loader(file_path)

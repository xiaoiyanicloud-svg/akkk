"""只读 Word 正文的本地定位器。不执行域、不寻址附件、不声明 OCR 或原文件页码。"""
from __future__ import annotations

from io import BytesIO
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_XML = 6 * 1024 * 1024
MAX_NODES = 100_000
MAX_CHARS = 160_000
MAX_LINE = 1_800
MAX_LINES = 10_000


class DocumentIssue(ValueError):
    """待补件说明。不可将局部文本当成可采用依据。"""


def _word_tree(raw: bytes):
    with ZipFile(BytesIO(raw)) as archive:
        names = archive.namelist()
        if len(names) > 512 or len(names) != len(set(names)):
            raise DocumentIssue("文档结构过于复杂，请按章节另存为纯文本。")
        if any(name.lower().startswith((
            "word/media/", "word/embeddings/", "word/header", "word/footer", "word/comments",
            "word/footnotes", "word/endnotes", "word/vbaproject", "word/activex/",
        )) for name in names):
            raise DocumentIssue("文档包含图片、批注、页眉页脚或附件，请先核对并补交带完整说明的纯文本。")
        info = archive.getinfo("word/document.xml")
        if info.file_size > MAX_XML or info.flag_bits & 1:
            raise DocumentIssue("文档正文过大或已加密，请解密并按章节另存。")
        with archive.open(info) as entry:
            data = entry.read(MAX_XML + 1)
    if len(data) > MAX_XML or b"\x00" in data or b"<!" in data:
        raise DocumentIssue("无法定位此 Word 结构，请另存为 UTF-8 文本。")
    # 只接受 UTF-8 ，拒绝 DTD 与实体声明。限制节点和层数后再进入遍历。
    data.decode("utf-8-sig")
    parser = ET.iterparse(BytesIO(data), events=("start", "end"))
    depth = count = 0
    for event, node in parser:
        if event == "end":
            depth -= 1
            continue
        depth += 1
        count += 1
        if count > MAX_NODES or depth > 48:
            raise DocumentIssue("Word 嵌套或节点过多，请拆成小节。")
        if not node.tag.startswith(NS) or node.tag[len(NS):] in {
            "altChunk", "sdt", "ins", "del", "moveFrom", "moveTo", "drawing", "pict",
            "object", "hyperlink", "txbxContent", "fldSimple", "fldChar", "instrText",
            "vanish", "webHidden", "numPr", "vMerge", "gridSpan", "sym", "customXml",
        }:
            raise DocumentIssue("含修订、域、编号、图形或特殊排版，请核对后补交平铺的原文。")
    if parser.root.tag != NS + "document":
        raise DocumentIssue("Word 正文结构无法识别，请重新导出。")
    return parser.root.find(NS + "body")


def _paragraph(node) -> str:
    tokens = []
    for part in node.iter():
        if part.tag == NS + "t":
            tokens.append(part.text or "")
        elif part.tag in (NS + "br", NS + "cr"):
            tokens.append("\n")
        elif part.tag == NS + "tab":
            tokens.append("\t")
    return "".join(tokens)


def word_lines(raw: bytes) -> tuple[list[str], dict[int, str]]:
    """单独保留段内换行或简单表格行号，不把视觉分页臆造为 PDF 页码。"""
    try:
        body = _word_tree(raw)
    except (KeyError, BadZipFile, RuntimeError, NotImplementedError, ET.ParseError, UnicodeError,
            LookupError, OSError, ZlibError, OverflowError) as exc:
        raise DocumentIssue("无法完整读取 Word 正文，请重新导出或粘贴原文。") from exc
    if body is None:
        raise DocumentIssue("缺少 Word 正文，请另存为纯文本。")
    lines, positions = [], {}
    para = table = 0
    for block in body:
        if block.tag == NS + "sectPr":
            continue
        if block.tag == NS + "p":
            para += 1
            for line, text in enumerate(_paragraph(block).split("\n"), 1):
                lines.append(text)
                positions[len(lines)] = f"正文第 {para} 段 · 段内第 {line} 行"
        elif block.tag == NS + "tbl":
            table += 1
            for row_num, row in enumerate(block.findall(NS + "tr"), 1):
                fields = []
                for cell in row.findall(NS + "tc"):
                    paragraphs = cell.findall(NS + "p")
                    if len(paragraphs) != 1 or cell.find(NS + "tbl") is not None:
                        raise DocumentIssue("含多段或嵌套表格，请将表头和对应行一起粘贴。")
                    value = _paragraph(paragraphs[0])
                    if "\n" in value or "\t" in value:
                        raise DocumentIssue("含跨行表格，请确认表头与单元格后粘贴。")
                    fields.append(value)
                lines.append("\t".join(fields))
                positions[len(lines)] = f"正文第 {table} 表 · 表内第 {row_num} 行"
        else:
            raise DocumentIssue("存在未定位的 Word 内容，请核对后补交纯文本。")
    return lines, positions

"""同机型说明书中明确标注的中英德数值对照。译文只供核实，不能替代中文正文。"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
import re
import unicodedata

# 仅认完整标签，不将最大值、额定值、同单位的其他部件或用量并入。
_FIELDS = {
    "容量": ("capacity", "fassungsvermögen", "kapazität"),
    "净重": ("net weight", "nettogewicht"),
    "管长": ("tube length", "schlauchlänge"),
    "包装数量": ("pack quantity", "packungsmenge"),
}
_UNITS = {
    "容量": {"ml": "mL", "毫升": "mL", "l": "L", "升": "L"},
    "净重": {"g": "g", "克": "g", "kg": "kg", "千克": "kg"},
    "管长": {"mm": "mm", "毫米": "mm", "cm": "cm", "厘米": "cm", "in": "in", "inch": "in", "inches": "in", "英寸": "in", "zoll": "in"},
    "包装数量": {"件": "件", "pcs": "件", "pieces": "件", "stück": "件"},
}
_MANUAL = {"说明书", "产品说明书", "manual", "product manual", "handbuch", "bedienungsanleitung"}
_VALUE = re.compile(r"([0-9]{1,12}(?:\.[0-9]{1,6})?)\s*([a-z一-鿿ü]+)", re.I)


def observe(cells):
    if len(cells) != 3 or cells[0].lower() not in _MANUAL:
        return
    name = cells[1].lower()
    key = next((k for k, terms in _FIELDS.items() if name == k or name in terms), None)
    if not key:
        return
    match = _VALUE.fullmatch(unicodedata.normalize("NFKC", cells[2].strip()).lower())
    # 逗号是否表示小数、不同计量单位能否换算等不自行判断。
    unit = _UNITS[key].get(match[2]) if match else None
    equivalent = (Decimal(match[1]), unit) if unit and match else None
    return key, equivalent, cells[0] in {"说明书", "产品说明书"} and key == name


def compare(records, selected):
    groups = defaultdict(list)
    held = set()
    for model, origin, key, value, main in records:
        if model == selected:
            groups[key].append((origin, value, main))
    result = []
    for key, rows in groups.items():
        if not any(row[2] for row in rows) or not any(not row[2] for row in rows):
            continue
        by_value = {}
        for origin, value, _ in rows:
            by_value.setdefault(value, origin)
        conflict = None in by_value or len(by_value) != 1
        # 先列各组的一个出处，避免重复行把真正的差异挤出可见范围。
        evidence = list(by_value.values())[:8]
        for origin, _, _ in rows:
            if len(evidence) == 8:
                break
            if origin not in evidence:
                evidence.append(origin)
        result.append(dict(title=key, total=len(rows), conflict=conflict, origins=evidence))
        if conflict:
            held.add(key)
    return result, held

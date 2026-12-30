"""旧服务说明与纸贴共用承诺和站外信息检查。"""
from __future__ import annotations

import re
import unicodedata

_FREE = re.compile(r"免费|免邮|免付|免运费|零(?:元|费用)|无需付费|不收费|无偿|包邮|"
                   r"free(?:small|spare|part|replacement|shipping|dispatch|ofcharge|delivery|support|repair|$)|"
                   r"(?:replacement|dispatch|item|part)s?free|atnocost|kostenlos|gratis|kostenfrei", re.I)
_OUTSIDE = re.compile(r"https?://|www\.|[\w.+-]+@[\w.-]+\.\w+|[\w-]+\.(?:com|net|org|cn|de|io|shop|site|me|app)\b|"
                      r"微信|加微|公众号|二维码|加群|私信|whatsapp|wechat|(?:\d[- ]*){7,}", re.I)


def promises_free(text: str) -> bool:
    return bool(_FREE.search(re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text))))


def outside_contact(text: str) -> bool:
    value = unicodedata.normalize("NFKC", text)
    return bool(_OUTSIDE.search(value) or _OUTSIDE.search(re.sub(r"[\s\u200b-\u200d]+", "", value)))

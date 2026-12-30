"""为旧版授权测试提供最小、可核对的合成内容。空批次只能预留入口。"""


def save_sample_content(client, auth, product_id, guide_id):
    workspace = client.get("/api/v1/merchant/workspace", headers=auth).json()
    product = next(p for p in workspace["products"] if p["id"] == product_id)
    guide = next(g for g in product["guides"] if g["id"] == guide_id)
    body = dict(product_id=product_id, batch_code=guide["batch_code"], batch_label_i18n=guide["batch_label_i18n"],
                content=dict(supported_langs=["zh"], unboxing_items=[{
                    "id": "sample_card", "name": {"zh": "合成核对卡"}, "thumb_url": "",
                }]))
    result = client.put(f"/api/v1/merchant/guides/{guide_id}", headers=auth, json=body)
    assert result.status_code == 200, result.text


def authorization(client, auth, guide_id, name):
    """先读当前被核对的批次再明确同意。每个测试独立获取当前稿的摘要。"""
    workspace = client.get("/api/v1/merchant/workspace", headers=auth).json()
    product, guide = next((p, g) for p in workspace["products"] for g in p["guides"] if g["id"] == guide_id)
    return dict(product_id=product["id"], confirmed_by=name, agreed=True, expected_review=guide["review_digest"])

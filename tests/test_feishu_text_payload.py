from __future__ import annotations

import json
from unittest.mock import MagicMock

from professional_briefing.feishu_api import send_text_to_chat


def test_send_text_to_chat_serializes_content_as_json_string() -> None:
    """飞书 create message 要求 content 为 JSON 字符串，不能是嵌套对象。"""
    client = MagicMock()
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {"code": 0, "data": {"message_id": "m1"}}
    client.post.return_value = response

    send_text_to_chat(client, "tok", "oc_1", "hello\nworld")

    body = client.post.call_args.kwargs["json"]
    assert isinstance(body["content"], str)
    assert json.loads(body["content"]) == {"text": "hello\nworld"}

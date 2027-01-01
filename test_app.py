from unittest.mock import patch
from app import app, respond

update = {"update_id": 1, "message": {"message_id": 1, "chat": {"id": 555, "type": "private"}, "text": "وين طلبي 1002"}}
client = app.test_client()

with patch("requests.post") as mock_post:
    assert client.post("/webhook", json=update).get_json() == {"ok": True}
    payload = mock_post.call_args.kwargs["json"]
    assert payload["chat_id"] == 555 and "خرج للتوصيل" in payload["text"]

assert "9 AM" in respond("What are your hours?")
assert "رقم المتابعة" in respond("شكوى: الطلب وصل متأخر")
assert client.get("/").status_code == 200
assert client.get("/status").status_code == 200
print("All tests passed")

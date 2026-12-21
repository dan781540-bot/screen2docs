"""Minimal OpenAI-compatible mock server for smoke-testing screen2docs end-to-end."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


RESPONSE = {
    "title": "Настройка профиля в Fake App",
    "summary": "Пошаговая инструкция по обновлению профиля пользователя.",
    "steps": [
        {
            "frame_index": 0,
            "title": "Откройте дашборд",
            "instruction": "Запустите приложение и перейдите на **дашборд**.",
            "tip": "Убедитесь, что вы вошли в аккаунт.",
            "highlight_box": {"x1": 230, "y1": 270, "x2": 550, "y2": 445},
        },
        {
            "frame_index": 1,
            "title": "Перейдите в настройки",
            "instruction": "Нажмите зелёную кнопку **Save** в разделе настроек.",
            "tip": None,
            "highlight_box": {"x1": 230, "y1": 525, "x2": 440, "y2": 630},
        },
        {
            "frame_index": 2,
            "title": "Обновите профиль",
            "instruction": "Введите новый email в поле профиля.",
            "tip": "Формат: user@example.com",
            "highlight_box": None,
        },
        {
            "frame_index": 3,
            "title": "Готово",
            "instruction": "Проверьте сообщение **All changes saved**.",
            "tip": None,
            "highlight_box": None,
        },
        {
            "frame_index": 99,
            "title": "Bogus frame (should be filtered)",
            "instruction": "This step references an invalid frame index and must be dropped.",
            "tip": None,
            "highlight_box": None,
        },
    ],
}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)

        # Wrap the JSON in a markdown fence to exercise _extract_json
        content = "```json\n" + json.dumps(RESPONSE, ensure_ascii=False) + "\n```"
        body = json.dumps({
            "id": "mock-1",
            "object": "chat.completion",
            "model": "mock-model",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
        }).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # silence
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8971), Handler).serve_forever()

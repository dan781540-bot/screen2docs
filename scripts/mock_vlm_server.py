"""Minimal OpenAI-compatible mock server for smoke-testing screen2docs end-to-end."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


# Matches scripts/demo-app (recorded by scripts/record_demo.js):
#   frame 0 = dashboard, 1 = modal opened, 2 = name typed,
#   3 = focus-only change (redundant — dropped), 4 = success screen.
RESPONSE = {
    "title": "Creating a Project in Acme Cloud",
    "summary": "How to create a new project from the Projects dashboard and confirm its creation.",
    "steps": [
        {
            "frame_index": 0,
            "title": "Open the Projects dashboard",
            "instruction": "From the sidebar, stay on **Projects**, then click **+ New Project** in the top-right corner.",
            "tip": None,
            "highlight_box": {"x1": 855, "y1": 150, "x2": 973, "y2": 206},
        },
        {
            "frame_index": 1,
            "title": "Enter the project name",
            "instruction": "In the **Create new project** dialog, type a name into the **Project name** field, e.g. `Website Redesign`.",
            "tip": "The name appears later in the success message, so pick something recognizable.",
            "highlight_box": {"x1": 430, "y1": 431, "x2": 754, "y2": 479},
        },
        {
            "frame_index": 2,
            "title": "Review team and due date",
            "instruction": "Optionally pick a **Team** and set a **Due date** before creating the project.",
            "tip": None,
            "highlight_box": {"x1": 430, "y1": 524, "x2": 754, "y2": 573},
        },
        {
            "frame_index": 4,
            "title": "Create the project",
            "instruction": "Click **Create project**. You will see a **Project created successfully!** confirmation with the project name.",
            "tip": "Use **Invite team members** right away to start collaborating.",
            "highlight_box": {"x1": 588, "y1": 635, "x2": 746, "y2": 679},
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

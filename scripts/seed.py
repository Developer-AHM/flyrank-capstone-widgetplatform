import sys

from app.schemas import WidgetIn
from app.services import widgets

DEMO_OWNER = "00000000-0000-0000-0000-000000000001"


def main(owner_id):
    payload = WidgetIn(
        type="contact_form",
        title="Demo contact form",
        description="Created by the seed script",
        fields=[
            {"name": "email", "label": "Email", "type": "email", "required": True},
            {"name": "message", "label": "Message", "type": "textarea"},
        ],
    )
    widget = widgets.create_widget(owner_id, payload)
    print("seeded widget:", widget["id"])
    print('<script src="http://localhost:8000/widget.v2.js?id=%s"></script>' % widget["id"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DEMO_OWNER)
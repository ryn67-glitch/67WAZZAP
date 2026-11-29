
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / 'diagrams' / 'ER-diagram.svg'

ENTITIES = [
    ('fitbook_appuser', 'AppUser · пользователь', 40, 70, 270, 220, [
        'id · PK', 'email · UNIQUE · логин', 'full_name', 'phone',
        'password · Django hash', 'consent · consent_at', 'is_staff · is_active',
    ]),
    ('django_session', 'Session · сессия', 40, 350, 270, 130, [
        'session_key · PK', 'session_data', 'expire_date',
    ]),
    ('fitbook_auditlog', 'AuditLog · журнал', 40, 540, 270, 130, [
        'id · PK', 'user_id · FK → AppUser', 'action · detail', 'created_at',
    ]),
    ('fitbook_trainer', 'Trainer · тренер', 390, 70, 250, 150, [
        'id · PK', 'name', 'specialization', 'bio · avatar',
    ]),
    ('fitbook_training', 'Training · направление', 390, 280, 250, 190, [
        'id · PK', 'slug · UNIQUE', 'title · description', 'level · duration_min',
        'image · active', 'trainer_id · FK → Trainer',
    ]),
    ('fitbook_slot', 'Slot · слот расписания', 720, 280, 260, 190, [
        'id · PK', 'training_id · FK → Training', 'trainer_id · FK → Trainer',
        'starts_at', 'capacity · price', 'status · created_at',
    ]),
    ('fitbook_booking', 'Booking · запись', 720, 560, 260, 170, [
        'id · PK', 'user_id · FK → AppUser (NULL)', 'slot_id · FK → Slot',
        'status', 'created_at · cancelled_at',
    ]),
    ('fitbook_review', 'Review · отзыв', 1060, 560, 240, 170, [
        'id · PK', 'user_id · FK → AppUser', 'training_id · FK → Training',
        'rating · text', 'published · created_at',
    ]),
]


RELATIONS = [
    (175, 290, 175, 350, '1:M', 190, 325),
    (310, 175, 720, 620, '1:M', 500, 370),
    (310, 240, 310, 540, '1:M', 325, 390),
    (515, 220, 515, 280, '1:M', 530, 252),
    (640, 350, 720, 350, '1:M', 650, 340),
    (640, 400, 720, 400, '1:M', 650, 390),
    (850, 470, 850, 560, '1:M', 865, 520),
    (640, 430, 1060, 640, '1:M', 830, 520),
    (980, 620, 1060, 620, '1:M', 990, 610),
]


def render_entity(name, title, x, y, width, height, fields):
    lines = [
        f'<g id="{escape(name)}">',
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="14" '
        f'fill="#121821" stroke="#2A3543" stroke-width="1.5"/>',
        f'<rect x="{x}" y="{y}" width="{width}" height="38" rx="14" fill="#1B2430"/>',
        f'<text x="{x + 14}" y="{y + 25}" fill="#C8FF3D" font-size="14" font-weight="700">{escape(title)}</text>',
    ]
    for index, field in enumerate(fields):
        fy = y + 60 + index * 25
        lines.append(f'<text x="{x + 14}" y="{fy}" fill="#F2F5F7" font-family="monospace" font-size="12">{escape(field)}</text>')
    lines.append('</g>')
    return '\n'.join(lines)


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="780" viewBox="0 0 1320 780">',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#8FB82E"/></marker></defs>',
        '<rect width="1320" height="780" fill="#0B0F14"/>',
        '<text x="40" y="42" fill="#F2F5F7" font-size="26" font-weight="800">FitBook — ER-диаграмма (Django ORM / SQLite)</text>',
    ]
    for x1, y1, x2, y2, label, tx, ty in RELATIONS:
        parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#8FB82E" '
            f'stroke-width="2" marker-end="url(#arrow)" opacity=".85"/>'
        )
        parts.append(f'<text x="{tx}" y="{ty}" fill="#C8FF3D" font-size="11" font-weight="700">{label}</text>')
    for entity in ENTITIES:
        parts.append(render_entity(*entity))
    parts.append('<text x="40" y="755" fill="#9AA7B4" font-size="11">'
                 'Уникальный активный адрес: UNIQUE(user_id, slot_id) WHERE status = booked. '
                 'Пароли хранятся только как хэш Django.</text>')
    parts.append('</svg>')
    OUTPUT.write_text('\n'.join(parts), encoding='utf-8')
    print(f'Записано: {OUTPUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()

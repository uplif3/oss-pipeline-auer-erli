"""
Zero-Trust Pipeline Präsentation — saubere Version
python make_pptx.py
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

# ── Farben ────────────────────────────────────────────────────────────────────
BG      = RGBColor(0x0d, 0x11, 0x17)
SURF    = RGBColor(0x16, 0x1b, 0x22)
BORDER  = RGBColor(0x30, 0x36, 0x3d)
WHITE   = RGBColor(0xe6, 0xed, 0xf3)
MUTED   = RGBColor(0x8b, 0x94, 0x9e)
BLUE    = RGBColor(0x58, 0xa6, 0xff)
GREEN   = RGBColor(0x3f, 0xb9, 0x50)
PURPLE  = RGBColor(0xa3, 0x71, 0xf7)
RED     = RGBColor(0xda, 0x36, 0x33)
ORANGE  = RGBColor(0xd2, 0x99, 0x22)
DKGREEN = RGBColor(0x0f, 0x2a, 0x14)
DKBLUE  = RGBColor(0x0d, 0x1f, 0x38)
DKPURP  = RGBColor(0x1e, 0x12, 0x3a)
DKRED   = RGBColor(0x2a, 0x0e, 0x0e)
DKGREY  = RGBColor(0x21, 0x26, 0x2d)

# ── Slide-Setup ───────────────────────────────────────────────────────────────
# Slide: 13.33" × 7.5"   Footer-Linie: y=7.0   Inhalt: y=1.38..6.95
W, H = 13.33, 7.5
FOOTER_Y = 7.0
CONTENT_Y = 1.38
CONTENT_H = FOOTER_Y - CONTENT_Y  # 5.62"

prs = Presentation()
prs.slide_width  = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]

# ── Primitives ────────────────────────────────────────────────────────────────
def slide():
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    return s

def box(s, x, y, w, h, fill=SURF, border=None, bw=1):
    sh = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if border: sh.line.color.rgb = border; sh.line.width = Pt(bw)
    else:       sh.line.fill.background()
    return sh

def txt(s, text, x, y, w, h, size=14, bold=False, color=WHITE, align=PP_ALIGN.LEFT):
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf.word_wrap = True
    p = tf.text_frame.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color

def code(s, lines, x, y, w, h, size=11):
    box(s, x, y, w, h, fill=RGBColor(0x01,0x06,0x0e), border=BORDER)
    tf = s.shapes.add_textbox(Inches(x+0.18), Inches(y+0.12),
                               Inches(w-0.28), Inches(h-0.18))
    tf.word_wrap = False
    frame = tf.text_frame
    for i, line in enumerate(lines.strip().split('\n')):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        r = p.add_run(); r.text = line
        r.font.size = Pt(size); r.font.color.rgb = RGBColor(0xc9,0xd1,0xd9)
        try: r.font.name = 'Consolas'
        except: pass

def heading(s, title, sub=''):
    txt(s, title, 0.45, 0.2, 12.4, 0.75, size=30, bold=True)
    if sub:
        txt(s, sub, 0.45, 0.88, 12.4, 0.42, size=14, color=MUTED)

def footer(s, label='FH OOe  ·  CI/CD Demo  ·  Auer / Erli'):
    l = s.shapes.add_shape(1, Inches(0.3), Inches(7.0),
                            Inches(12.73), Inches(0.02))
    l.fill.solid(); l.fill.fore_color.rgb = BORDER; l.line.fill.background()
    txt(s, label, 0.3, 7.07, 12.73, 0.35, size=11, color=MUTED,
        align=PP_ALIGN.CENTER)

def hbar(s, color=BLUE):
    l = s.shapes.add_shape(1, Inches(0), Inches(0),
                            Inches(W), Inches(0.06))
    l.fill.solid(); l.fill.fore_color.rgb = color; l.line.fill.background()

def bullets(s, items, x, y, w, size=12, gap=0.38):
    """Items: list of (text, color) tuples."""
    for i, (t, c) in enumerate(items):
        txt(s, t, x, y + i*gap, w, gap+0.05, size=size, color=c)

def two_col_boxes(s, left_items, right_items, y, item_h=0.42, size=12):
    """Two columns of simple text items, auto-height."""
    for i, (t, c) in enumerate(left_items):
        txt(s, t, 0.6, y + i*item_h, 5.8, item_h, size=size, color=c)
    for i, (t, c) in enumerate(right_items):
        txt(s, t, 7.1, y + i*item_h, 5.8, item_h, size=size, color=c)


# ══════════════════════════════════════════════════════════════════════════════
# 01 — Titel
# ══════════════════════════════════════════════════════════════════════════════
s = slide(); hbar(s, BLUE)
txt(s, 'Vom geleakten Secret',    1.2, 1.4, 11, 1.0, size=46, bold=True)
txt(s, 'zur Zero-Trust Pipeline', 1.2, 2.45, 11, 1.0, size=46, bold=True, color=BLUE)
txt(s, 'CI/CD Demo  ·  FH OOe  ·  Jessica Erli & Richard Auer',
    1.2, 3.65, 11, 0.45, size=16, color=MUTED)
txt(s, 'Gitea  ·  Woodpecker CI  ·  HashiCorp Vault  ·  gitleaks  ·  Gemini AI',
    1.2, 4.15, 11, 0.45, size=14, color=MUTED)

badges = [
    ('🔐 Zero Trust',    RGBColor(0x1f,0x3d,0x22), GREEN),
    ('🤖 AI Review',     DKPURP,                   PURPLE),
    ('⚡ Dynamic Creds', RGBColor(0x3d,0x2c,0x0a), ORANGE),
    ('🔍 Secret Scan',   DKBLUE,                   BLUE),
    ('🏠 Self-Hosted',   DKRED,                    RED),
]
bx = 1.2
for label, bg_c, fg_c in badges:
    w = len(label)*0.098 + 0.3
    box(s, bx, 4.9, w, 0.38, fill=bg_c)
    txt(s, label, bx+0.1, 4.93, w-0.15, 0.32, size=13, bold=True,
        color=fg_c, align=PP_ALIGN.CENTER)
    bx += w + 0.2
footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 02 — Warum Self-Hosted?
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Warum Self-Hosted?',
        'Vollständig Open Source — kein Vendor Lock-in, keine Cloud-Abhängigkeit.')

# Zwei Karten nebeneinander  y=1.38, h=4.8 → endet bei 6.18 ✓
box(s, 0.45, 1.38, 5.9, 4.85, fill=SURF, border=RED)
txt(s, '☁️  Cloud CI/CD', 0.65, 1.48, 5.5, 0.42, size=15, bold=True, color=MUTED)
txt(s, 'GitHub Actions · GitLab SaaS', 0.65, 1.92, 5.5, 0.35, size=12, color=MUTED)
cloud_items = [
    ('✗  Vendor Lock-in',                    RED),
    ('✗  Code verlässt das Netzwerk',         RED),
    ('✗  Preismodell kann sich ändern',       RED),
    ('✗  Eingeschränkte Runner-Kontrolle',    RED),
    ('✗  Secrets beim Anbieter gespeichert',  RED),
    ('',                                      MUTED),
    ('→  Für viele Teams ok — aber…',         MUTED),
]
for i, (t, c) in enumerate(cloud_items):
    txt(s, t, 0.65, 2.35+i*0.42, 5.5, 0.4, size=12, color=c)

box(s, 6.98, 1.38, 5.9, 4.85, fill=SURF, border=GREEN)
txt(s, '🏠  Self-Hosted Stack', 7.18, 1.48, 5.5, 0.42, size=15, bold=True, color=GREEN)
txt(s, 'Gitea + Woodpecker CI + HashiCorp Vault', 7.18, 1.92, 5.5, 0.35, size=12, color=GREEN)
self_items = [
    ('✓  Vollständige Datenkontrolle',         GREEN),
    ('✓  Code bleibt im eigenen Netzwerk',     GREEN),
    ('✓  100 % Open Source, kein Abo',         GREEN),
    ('✓  Runner auf eigener Hardware',         GREEN),
    ('✓  Secrets nie bei Drittanbietern',      GREEN),
    ('',                                       WHITE),
    ('→  Mehr Ops-Aufwand (ehrlich!)',          ORANGE),
]
for i, (t, c) in enumerate(self_items):
    txt(s, t, 7.18, 2.35+i*0.42, 5.5, 0.4, size=12, color=c)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 03 — Secret Sprawl
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Secret Sprawl — Das eigentliche Problem',
        'Secrets laufen aus — und landen überall. Oft unbemerkt.')

# Code links  y=1.38, h=2.35 → endet 3.73
code(s, """\
# pipeline-naive.yml — wie es in der Praxis aussieht

steps:
  - name: deploy
    environment:
      DB_PASSWORD: supersecret123   # ← im Repo-File
      API_KEY:     sk-prod-abc123   # ← in der Git-History (für immer!)
    commands:
      - echo "Connecting: $DB_PASSWORD"  # ← in den CI-Logs""",
    0.45, 1.38, 7.3, 2.35, size=12)

# Vier Leak-Vektoren rechts  y=1.38, 2×h=1.12 → endet 3.62
leaks = [
    ('📜 Git-History',   'Secret bleibt ewig im Commit-Log — auch nach Löschen.', RED),
    ('📋 CI/CD Logs',    'echo $PASSWORD → Klartext für jeden mit Log-Zugriff.',   RED),
    ('💾 Docker Images', 'ENV-Layer ist auslesbar via docker inspect.',             ORANGE),
    ('🌍 Env Variables', 'Sichtbar in Shell-History, Process-Lists, Crashdumps.',  ORANGE),
]
for i, (title, desc, col) in enumerate(leaks):
    row, ci = divmod(i, 2)
    x = 7.95 + ci*2.6
    y = 1.38 + row*1.2
    box(s, x, y, 2.45, 1.1, fill=SURF, border=col)
    txt(s, title, x+0.15, y+0.08, 2.15, 0.35, size=12, bold=True, color=col)
    txt(s, desc,  x+0.15, y+0.45, 2.15, 0.6,  size=10, color=MUTED)

# Kernproblem  y=3.85, h=0.95 → endet 4.8
box(s, 0.45, 3.85, 12.43, 0.95, fill=DKRED, border=RED)
txt(s, '🔥  Das Kernproblem', 0.65, 3.93, 12.0, 0.35, size=13, bold=True, color=RED)
txt(s, 'Ein kompromittiertes Secret ist statisch — es funktioniert bis jemand es manuell rotiert. In der Praxis: nie.',
    0.65, 4.3,  12.0, 0.42, size=12, color=WHITE)

# Lösung  y=4.92, h=0.55 → endet 5.47
box(s, 0.45, 4.92, 12.43, 0.55, fill=DKGREEN, border=GREEN)
txt(s, '✓  Lösung:  Secrets nie einchecken  ·  gitleaks als Gate  ·  Vault Dynamic Credentials',
    0.65, 5.05, 12.0, 0.35, size=13, color=GREEN, align=PP_ALIGN.CENTER)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 04 — Stack-Übersicht
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Der Stack', 'Alle Komponenten laufen lokal via Docker Compose — kein Cloud-Zugriff.')

# Service-Flow  y=1.38, h=1.55 → endet 2.93
services = [
    ('👨‍💻', 'Developer',     'git push',   MUTED),
    ('🐙', 'Gitea',         ':3000',      RGBColor(0x27,0x8a,0x37)),
    ('🔧', 'Woodpecker CI', ':8000',      ORANGE),
    ('🔐', 'Vault',         ':8200',      PURPLE),
    ('🐘', 'PostgreSQL',    ':5432',      BLUE),
]
for i, (icon, name, port, col) in enumerate(services):
    x = 0.45 + i*2.55
    box(s, x, 1.38, 2.28, 1.55, fill=SURF, border=col)
    txt(s, icon,  x+0.1, 1.46, 2.08, 0.48, size=24, align=PP_ALIGN.CENTER)
    txt(s, name,  x+0.1, 1.95, 2.08, 0.38, size=13, bold=True, color=col,  align=PP_ALIGN.CENTER)
    txt(s, port,  x+0.1, 2.33, 2.08, 0.32, size=11, color=MUTED, align=PP_ALIGN.CENTER)
    if i < 4:
        txt(s, '→', x+2.28, 1.9, 0.27, 0.4, size=18, color=MUTED, align=PP_ALIGN.CENTER)

# Demo-App Box  y=3.05, h=1.05
box(s, 4.35, 3.08, 2.6, 1.05, fill=SURF, border=GREEN)
txt(s, '🖥️  Demo App', 4.55, 3.17, 2.2, 0.38, size=13, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
txt(s, ':5000  ·  Vault Creds', 4.55, 3.55, 2.2, 0.32, size=11, color=MUTED, align=PP_ALIGN.CENTER)

# Komponenten-Tabelle  y=4.28, endet ~6.84
rows = [
    ('Gitea',           'Self-hosted Git + OAuth-Provider für Woodpecker CI',       RGBColor(0x27,0x8a,0x37)),
    ('Woodpecker CI',   'Lightweight Pipeline Runner, native Gitea-Integration',    ORANGE),
    ('HashiCorp Vault', 'Dynamic Secrets, AppRole Auth, Audit Logging',             PURPLE),
    ('gitleaks',        'Pattern-basiertes Secret Scanning — Hard Gate in CI',      BLUE),
    ('Gemini AI',       'LLM-basiertes Code Review als Pipeline-Step',              PURPLE),
    ('Demo App (Go)',   'Läuft selbst auf Vault Dynamic Credentials (TTL 60s)',     GREEN),
]
box(s, 0.45, 4.28, 12.43, 0.38, fill=DKGREY)
txt(s, 'Komponente', 0.65, 4.34, 3.2, 0.28, size=11, bold=True, color=MUTED)
txt(s, 'Aufgabe',    3.9,  4.34, 8.8, 0.28, size=11, bold=True, color=MUTED)
for i, (comp, role, col) in enumerate(rows):
    y = 4.68 + i*0.37
    box(s, 0.45, y, 12.43, 0.36,
        fill=SURF if i%2==0 else RGBColor(0x13,0x19,0x20))
    txt(s, comp, 0.65, y+0.05, 3.0, 0.28, size=11, bold=True, color=col)
    txt(s, role, 3.9,  y+0.05, 8.8, 0.28, size=11, color=WHITE)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 05 — Pipeline as Code
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Pipeline as Code — .woodpecker.yml',
        'Deklarativ, versioniert, reproduzierbar. Alles im Repo — kein geheimes Wissen.')

# 3 Steps  y=1.38, je h=1.72, gap=0.07 → endet: 1.38 + 3*1.72 + 2*0.07 = 6.7 ✓
steps = [
    ('01', 'secret-scan',  BLUE,
     'gitleaks detect — Hard Gate, Pipeline bricht bei Fund ab',
     ['zricethezav/gitleaks:latest', 'Scannt alle Files auf bekannte Patterns'],
     'gitleaks detect --source . --no-git --verbose'),
    ('02', 'ai-review',    PURPLE,
     'Gemini AI reviewt den Code-Diff — findet SQL Injection, Plaintext-Passwörter',
     ['hashicorp/vault:1.15  +  Gemini API', 'Zero Trust: Vault-Login direkt im Step'],
     'export VAULT_TOKEN=$(vault write -field=token \\\n'
     '  auth/approle/login role_id=$VAULT_ROLE_ID ...)\n'
     'export GEMINI_API_KEY=$(vault kv get \\\n'
     '  -field=api_key secret/ci/gemini)\n'
     'python3 review.py'),
    ('03', 'build',        GREEN,
     'Go-Binary kompilieren — schlägt fehl wenn der Code nicht baut',
     ['golang:1.22-alpine', 'CGO_ENABLED=0, multi-stage Dockerfile'],
     'go build -o demo-app .'),
]
for i, (num, name, col, desc, details, snippet) in enumerate(steps):
    y = 1.38 + i*1.77
    box(s, 0.45, y, 12.43, 1.7, fill=SURF, border=col)
    box(s, 0.45, y, 0.68,  1.7, fill=col)
    txt(s, num, 0.45, y+0.55, 0.68, 0.5, size=16, bold=True, color=BG,
        align=PP_ALIGN.CENTER)
    txt(s, name,       1.25, y+0.06, 4.0, 0.38, size=14, bold=True, color=col)
    txt(s, desc,       1.25, y+0.46, 5.5, 0.32, size=11, color=WHITE)
    for j, d in enumerate(details):
        txt(s, '· '+d, 1.25, y+0.82+j*0.28, 5.5, 0.27, size=10, color=MUTED)
    code(s, snippet,   7.0, y+0.08, 5.75, 1.55, size=10)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 06 — gitleaks: Stärken & Schwächen
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'gitleaks — Stärken & Schwächen',
        'Pattern-basiert: schnell und deterministisch — aber blind für unbekannte Secrets.')

# Zwei Code-Blöcke  y=1.38, h=2.1 → endet 3.48
code(s, """\
# ✅ Wird erkannt (bekannte Patterns):
DB_PASSWORD: supersecret123
access_key_id: AKIAIOSFODNN7EXAMPLE
secret_access_key: wJalrXUtnFEMI/K7MDENG/...
github_token: ghp_R2D2C3P0BB8T800IA5K2...""",
    0.45, 1.38, 6.15, 2.1, size=12)

code(s, """\
# ❌ Wird NICHT erkannt (kein Pattern):
password    = "summer2025!"
db_pass     = "CompanyName2024"
secret      = "prod-server-pw"
intern_key  = "v2-internal-api\"""",
    6.72, 1.38, 6.15, 2.1, size=12)

# Erklärung  y=3.58, h=0.88 → endet 4.46
box(s, 0.45, 3.58, 12.43, 0.88, fill=SURF, border=ORANGE)
txt(s, '⚠️  Das Grundproblem',
    0.65, 3.65, 12.0, 0.35, size=13, bold=True, color=ORANGE)
txt(s, 'gitleaks erkennt bekannte Muster (AWS, JWT, GitHub-Tokens …). Ein Passwort wie "summer2025!" '
    'hat kein erkennbares Muster → wird ignoriert. Genau deshalb brauchen wir zusätzlich AI Review.',
    0.65, 4.02, 12.0, 0.38, size=12, color=WHITE)

# Drei Ansätze  y=4.58, h=1.85 → endet 6.43 ✓
approaches = [
    ('🔍  gitleaks',   BLUE,   ['Bekannte Patterns, API Keys', 'Schnell & deterministisch', 'Kein False-Positive-Risiko']),
    ('🤖  AI Review',  PURPLE, ['Kontext-bewusst', 'Findet unbekannte Secrets', 'Gibt Erklärungen & Fixes']),
    ('⚡  Vault',       GREEN,  ['Secrets gar nicht einchecken', 'Dynamisch on demand', 'Beste Lösung']),
]
for i, (title, col, points) in enumerate(approaches):
    x = 0.45 + i*4.18
    box(s, x, 4.58, 3.95, 1.85, fill=SURF, border=col)
    txt(s, title, x+0.2, 4.66, 3.55, 0.4, size=14, bold=True, color=col)
    for j, p in enumerate(points):
        txt(s, '· '+p, x+0.2, 5.1+j*0.38, 3.55, 0.36, size=12, color=WHITE)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 07 — Pre-Commit Hook
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Pre-Commit Hook — Defense in Depth',
        'gitleaks lokal vor dem Commit + in der Pipeline = zwei unabhängige Schutzschichten.')

# Zwei Code-Blöcke  y=1.38, h=1.9 → endet 3.28
code(s, """\
# Installation (einmalig)
pip install pre-commit
pre-commit install

# Oder manuell:
sh install-hooks.sh""",
    0.45, 1.38, 6.15, 1.9, size=12)

code(s, """\
$ git add config.leaky.yml
$ git commit -m "add config"

Finding:  ghp_R2D2C3P0BB8T800IA5...
RuleID:   github-pat
File:     config.leaky.yml
❌ Commit abgebrochen.""",
    6.72, 1.38, 6.15, 1.9, size=12)

txt(s, 'Installation', 0.45, 1.28, 4.0, 0.3, size=12, bold=True, color=GREEN)
txt(s, 'Was passiert beim git commit', 6.72, 1.28, 6.0, 0.3, size=12, bold=True, color=BLUE)

# Defense in Depth  y=3.38, 3 × 0.7 = 2.1 → endet 5.48 ✓
stufen = [
    ('🖥️  Stufe 1 — Pre-Commit Hook',   'gitleaks protect --staged — stoppt vor git commit auf dem Developer-PC', GREEN,  DKGREEN),
    ('🔧  Stufe 2 — CI/CD Pipeline',    'gitleaks in Woodpecker — Pipeline schlägt fehl, kein Merge möglich',      BLUE,   DKBLUE),
    ('🔐  Stufe 3 — Vault',             'Kein langlebiges Secret im Repo oder in der Pipeline',                    PURPLE, DKPURP),
]
txt(s, 'Defense in Depth', 0.45, 3.32, 5.0, 0.32, size=12, bold=True, color=WHITE)
for i, (title, desc, col, bgc) in enumerate(stufen):
    y = 3.6 + i*0.68
    box(s, 0.45, y, 12.43, 0.62, fill=bgc, border=col)
    txt(s, title, 0.65, y+0.06, 5.5,  0.28, size=12, bold=True, color=col)
    txt(s, desc,  0.65, y+0.34, 11.8, 0.24, size=11, color=WHITE)

# Secret trotzdem eingecheckt?  y=5.65, h=0.92 → endet 6.57 ✓
box(s, 0.45, 5.65, 12.43, 0.92, fill=SURF, border=ORANGE)
txt(s, '⚠️  Secret trotzdem eingecheckt?',
    0.65, 5.72, 5.0, 0.32, size=12, bold=True, color=ORANGE)
crisis = [
    ('① Secret sofort rotieren', RED),
    ('② git rm + push',          ORANGE),
    ('③ git filter-repo',        ORANGE),
    ('④ Assume Breach',          RED),
]
for i, (t, c) in enumerate(crisis):
    txt(s, t, 0.65 + i*2.95, 6.08, 2.8, 0.4, size=11, color=c)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 08 — AI Code Review
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'AI Code Review — Gemini in der Pipeline',
        'LLM-basiertes Review als Pipeline-Step: findet was Regex nicht findet.')

# Code links  y=1.38, h=2.55 → endet 3.93
code(s, """\
// main.go — /search (intentional vuln)

func handleSearch(w http.ResponseWriter,
                  r *http.Request) {
    name := r.URL.Query().Get("name")

    // BAD: SQL Injection!
    query := "SELECT * FROM users " +
             "WHERE name = '" + name + "'"
    // ?name=' OR '1'='1  → gibt ALLE User
    rows, _ := db.Query(query)
}""",
    0.45, 1.38, 6.15, 2.75, size=11)

# Gemini Output rechts  y=1.38, h=2.55 → endet 3.93
box(s, 6.72, 1.38, 6.15, 2.75, fill=DKPURP, border=PURPLE)
txt(s, '🤖  Gemini AI Review Output', 6.92, 1.48, 5.75, 0.38, size=13, bold=True, color=PURPLE)
gemini = [
    ('⚠️  SQL Injection — /search',              RED),
    ('    Severity: HIGH',                        RED),
    ('    Fix: parameterized query ($1)',          MUTED),
    ('',                                          WHITE),
    ('⚠️  Plaintext passwords in init.sql',       ORANGE),
    ('    Fix: bcrypt / argon2',                  MUTED),
    ('',                                          WHITE),
    ('✅  Vault AppRole: no secrets on disk',     GREEN),
    ('✅  Zero Trust: per-step auth',             GREEN),
    ('✅  Multi-stage Docker build',              GREEN),
]
for i, (t, c) in enumerate(gemini):
    txt(s, t, 6.92, 1.92+i*0.25, 5.75, 0.26, size=11, color=c)

# Trade-offs  y=4.22, h=1.4 → endet 5.62 ✓
txt(s, 'Trade-offs', 0.45, 4.22, 4.0, 0.35, size=13, bold=True, color=WHITE)
tradeoffs = [
    ('⏱️ Latenz',       '5–15s pro Run',                       ORANGE),
    ('💰 Kosten',       'Token-basiert, skaliert mit Commits', ORANGE),
    ('🎯 Präzision',    'Falsch-Positive möglich',             ORANGE),
    ('🔒 Datenschutz',  'Code-Diff verlässt das Netzwerk',     RED),
    ('🧠 Kontext',      'Versteht Architektur & Business-Logic',GREEN),
    ('📖 Erklärungen',  'Gibt Fixes und Begründungen zurück',  GREEN),
]
for i, (label, val, col) in enumerate(tradeoffs):
    col_idx = i % 3
    row_idx = i // 3
    x = 0.45 + col_idx*4.18
    y = 4.62 + row_idx*0.52
    box(s, x, y, 4.05, 0.48, fill=SURF, border=col)
    txt(s, label+':  '+val, x+0.15, y+0.1, 3.8, 0.32, size=11, color=col)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 09 — Vault Dynamic Credentials
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'HashiCorp Vault — Dynamic Credentials',
        'Kein statisches Passwort. Vault erstellt DB-User on demand — und revoked ihn automatisch.')

# Flow  y=1.38, h=0.95 → endet 2.33
flow = [
    ('Pipeline\nstart',      BLUE),
    ('AppRole\nLogin',       PURPLE),
    ('Vault gibt\nDB-Creds', GREEN),
    ('DB-Query\nausführen',  ORANGE),
    ('TTL ab\n💀 revoked',   RED),
]
for i, (label, col) in enumerate(flow):
    x = 0.45 + i*2.55
    box(s, x, 1.38, 2.28, 0.95, fill=SURF, border=col)
    txt(s, label, x+0.1, 1.43, 2.08, 0.85, size=12, bold=True, color=col,
        align=PP_ALIGN.CENTER)
    if i < 4:
        txt(s, '→', x+2.28, 1.65, 0.27, 0.4, size=16, color=MUTED,
            align=PP_ALIGN.CENTER)

# Zwei Code-Blöcke  y=2.45, h=2.6 → endet 5.05
txt(s, 'AppRole — Zero Trust Auth', 0.45, 2.38, 6.0, 0.32, size=12, bold=True, color=PURPLE)
code(s, """\
# Jeder Step authentifiziert sich SELBST:
export VAULT_TOKEN=$(vault write \\
  -field=token auth/approle/login \\
  role_id=$VAULT_ROLE_ID \\
  secret_id=$VAULT_SECRET_ID)

# Kein geteilter Token, kein File auf Disk
# Token lebt nur in-memory für diesen Step""",
    0.45, 2.72, 6.15, 2.3, size=11)

txt(s, 'Dynamic DB Role (vault/setup.sh)', 6.72, 2.38, 6.0, 0.32, size=12, bold=True, color=GREEN)
code(s, """\
vault write database/roles/ci-role \\
  db_name=demo-db \\
  creation_statements="
    CREATE ROLE \\"{{name}}\\" WITH LOGIN
    PASSWORD '{{password}}'
    VALID UNTIL '{{expiration}}';
    GRANT SELECT ON ALL TABLES
    TO \\"{{name}}\\";" \\
  default_ttl=60s   max_ttl=120s""",
    6.72, 2.72, 6.15, 2.3, size=11)

# Vault-UI Hinweis  y=5.15, h=0.5 → endet 5.65 ✓
box(s, 0.45, 5.15, 12.43, 0.52, fill=DKPURP, border=PURPLE)
txt(s, '🖥️  Vault UI: http://localhost:8200  →  Secrets  →  database  →  leases  →  Aktive Lease mit TTL sichtbar',
    0.65, 5.27, 12.0, 0.32, size=12, color=PURPLE, align=PP_ALIGN.CENTER)

# Vorteile  y=5.75, h=1.0 → endet 6.75 ✓
vorteile = [
    ('✓  Kein statisches DB-Passwort',         GREEN),
    ('✓  Jeder Run = andere Credentials',      GREEN),
    ('✓  Automatisch revoked nach TTL',        GREEN),
    ('✓  Gestohlene Creds: nach 60s wertlos',  GREEN),
    ('✓  Vault Audit Log: wer, wann, was',     GREEN),
    ('✓  Least Privilege per Pipeline-Step',   GREEN),
]
for i, (t, c) in enumerate(vorteile):
    txt(s, t, 0.65 + (i%3)*4.18, 5.78 + (i//3)*0.38, 4.0, 0.36, size=12, color=c)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 10 — Zero Trust in der App
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Zero Trust in der App',
        'Die App selbst läuft auf dynamischen Vault-Credentials — nicht auf statischem postgres/postgres.')

# Zwei Vergleichskarten  y=1.38, h=3.55 → endet 4.93
box(s, 0.45, 1.38, 5.9, 3.55, fill=SURF, border=RED)
txt(s, '❌  Vorher — Static Credentials', 0.65, 1.48, 5.5, 0.4, size=14, bold=True, color=RED)
code(s, """\
# docker-compose.yml
environment:
  DB_USER:     postgres
  DB_PASSWORD: postgres
  # → Nie ablaufend
  # → Kann nicht revoked werden""",
    0.55, 1.93, 5.7, 1.85, size=11)
for i, (t, c) in enumerate([
    ('✗  Credentials leben ewig',              RED),
    ('✗  Einmal gestohlen = dauerhafter Zugriff', RED),
    ('✗  Kein Audit-Trail',                    RED),
]):
    txt(s, t, 0.65, 3.83+i*0.32, 5.5, 0.3, size=11, color=c)

box(s, 6.98, 1.38, 5.9, 3.55, fill=SURF, border=GREEN)
txt(s, '✅  Nachher — Vault Dynamic Creds', 7.18, 1.48, 5.5, 0.4, size=14, bold=True, color=GREEN)
code(s, """\
// main.go — beim App-Start
func initAppCreds() {
  creds, _ := vaultDynamicCreds()
  // User: v-root-ci-role-xxx
  // TTL:  60s (Vault revoked auto)
}""",
    7.08, 1.93, 5.7, 1.85, size=11)
for i, (t, c) in enumerate([
    ('✓  TTL 60s → Login-Fehler (503)',        GREEN),
    ('✓  /refresh → neue Creds in Sekunden',   GREEN),
    ('✓  Vault Audit Log — lückenlos',         GREEN),
]):
    txt(s, t, 7.18, 3.83+i*0.32, 5.5, 0.3, size=11, color=c)

# Demo-Flow  y=5.05, h=0.55 → endet 5.6
box(s, 0.45, 5.05, 12.43, 0.55, fill=DKGREY, border=BORDER)
flow_steps = [
    ('① App startet → Vault-Badge ✓',  GREEN),
    ('② Login funktioniert',            GREEN),
    ('③ 60s → 💀 Expired',              RED),
    ('④ Login → 503 Fehler',            RED),
    ('⑤ Refresh → neuer TTL',           GREEN),
]
txt(s, 'Demo:', 0.65, 5.17, 1.0, 0.28, size=11, bold=True, color=MUTED)
for i, (t, c) in enumerate(flow_steps):
    txt(s, t, 1.7 + i*2.18, 5.17, 2.12, 0.28, size=11, color=c)

# Live-Hinweis  y=5.72, h=0.48 → endet 6.2 ✓
box(s, 0.45, 5.72, 12.43, 0.48, fill=DKGREEN, border=GREEN)
txt(s, '🖥️  Live: http://localhost:5000  →  Vault-Badge + TTL-Countdown + Refresh-Button',
    0.65, 5.83, 12.0, 0.3, size=12, color=GREEN, align=PP_ALIGN.CENTER)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 11 — Audit Logging & Least Privilege
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Audit Logging & Least Privilege',
        'Zero Trust: jeder Zugriff wird protokolliert. Jeder Step bekommt nur was er braucht.')

# Vault Policy Code links  y=1.38, h=2.5 → endet 3.88
txt(s, 'Vault Policy — Least Privilege', 0.45, 1.33, 6.0, 0.32, size=12, bold=True, color=PURPLE)
code(s, """\
# ci-policy: NUR was die Pipeline braucht
path "database/creds/ci-role" {
  capabilities = ["read"]
}
path "sys/leases/renew" {
  capabilities = ["update"]
}
path "secret/data/ci/gemini" {
  capabilities = ["read"]
}
# Kein Zugriff auf andere Secrets""",
    0.45, 1.68, 6.15, 2.5, size=11)

# Audit Log rechts  y=1.38, h=2.5 → endet 3.88
txt(s, 'Vault Audit Log — jeder Zugriff', 6.72, 1.33, 6.0, 0.32, size=12, bold=True, color=ORANGE)
code(s, """\
{"type":"request",
 "auth":{"accessor":"approle"},
 "request":{
   "operation":"read",
   "path":"database/creds/ci-role",
   "remote_address":"172.18.0.5"
 }
}
→ Wer, wann, Pfad, IP — alles geloggt""",
    6.72, 1.68, 6.15, 2.5, size=11)

# Zero Trust Prinzipien  y=4.05, 4 items × 0.6 = 2.4 → endet 6.45 ✓
txt(s, 'Zero-Trust Prinzipien — umgesetzt', 0.45, 4.0, 8.0, 0.35, size=13, bold=True, color=WHITE)
zt = [
    ('🔑 Least Privilege',         'Vault Policy: jeder Step bekommt nur seinen Pfad',      BLUE),
    ('⏰ Short-lived Credentials',  'TTL 60s — kein Secret lebt ewig',                       GREEN),
    ('📋 Audit Everything',         'Vault Audit Log: wer, wann, was, von wo',               ORANGE),
    ('🔄 Assume Breach',            'Gestohlene Creds → wertlos nach 60s (je nach Szenario)',PURPLE),
]
for i, (label, desc, col) in enumerate(zt):
    y = 4.42 + i*0.52
    box(s, 0.45, y, 12.43, 0.48, fill=SURF, border=col)
    txt(s, label, 0.65, y+0.09, 3.5, 0.3, size=12, bold=True, color=col)
    txt(s, desc,  4.2,  y+0.09, 8.5, 0.3, size=12, color=WHITE)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 12 — Live Demo Ablauf
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Live Demo — Ablauf', 'Was zu zeigen ist, Schritt für Schritt.')

demo = [
    (BLUE,   '① Naive Pipeline',
     'demo-app/pipeline-naive.yml öffnen\n→ DB_PASSWORD: supersecret123 direkt im File\n→ "Dieses Secret ist in der Git-History, in den Logs — für immer"'),
    (ORANGE, '② gitleaks Demo',
     'config.leaky.yml einchecken → Pipeline pushen\n→ secret-scan schlägt fehl (Exit Code 1)\n→ Zeigen: password = "summer2025!" wird NICHT erkannt'),
    (PURPLE, '③ Gemini AI Review',
     'Logs vom ai-review Step zeigen\n→ SQL Injection in /search gefunden\n→ Plaintext-Passwörter in init.sql gefunden'),
    (GREEN,  '④ Vault UI',
     'http://localhost:8200 → Secrets → database → leases\n→ Aktive Lease mit TTL sichtbar\n→ Nach 60s automatisch weg'),
    (GREEN,  '⑤ Demo App — Zero Trust',
     'http://localhost:5000\n→ Vault-Badge zeigt DB-User + TTL-Countdown\n→ Login funktioniert → 60s warten → 503 Fehler → Refresh'),
]
for i, (col, title, desc) in enumerate(demo):
    y = 1.38 + i*1.1
    box(s, 0.45, y, 12.43, 1.05, fill=SURF, border=col)
    box(s, 0.45, y, 0.55, 1.05, fill=col)
    txt(s, str(i+1), 0.45, y+0.28, 0.55, 0.45, size=16, bold=True, color=BG,
        align=PP_ALIGN.CENTER)
    txt(s, title, 1.1,  y+0.08, 3.2, 0.38, size=13, bold=True, color=col)
    txt(s, desc,  1.1,  y+0.5,  11.5, 0.5,  size=11, color=WHITE)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 13 — Kritische Betrachtung
# ══════════════════════════════════════════════════════════════════════════════
s = slide()
heading(s, 'Kritische Betrachtung',
        'Kein Ansatz ist ein Allheilmittel — ehrliche Einschätzung der Grenzen.')

# Blast Radius  y=1.38, h=1.62 → endet 3.0
box(s, 0.45, 1.38, 12.43, 1.62, fill=SURF, border=ORANGE)
txt(s, '⚠️  Das Blast-Radius-Argument — wann es gilt, wann nicht',
    0.65, 1.46, 12.0, 0.38, size=14, bold=True, color=ORANGE)

box(s, 0.55, 1.88, 5.85, 1.0, fill=DKGREEN, border=GREEN)
txt(s, '✓  Kurze TTLs helfen bei:', 0.75, 1.96, 5.5, 0.3, size=12, bold=True, color=GREEN)
for i, p in enumerate(['Versehentlich ins Git-Repo commitete Creds',
                        'Logs die an Dritte weitergeleitet werden',
                        'Insider Threats / Supply-Chain-Angriffe']):
    txt(s, '· '+p, 0.75, 2.3+i*0.24, 5.5, 0.24, size=10, color=WHITE)

box(s, 6.65, 1.88, 6.1, 1.0, fill=DKRED, border=RED)
txt(s, '✗  Kurze TTLs helfen NICHT bei:', 6.85, 1.96, 5.7, 0.3, size=12, bold=True, color=RED)
for i, p in enumerate(['Shell-Zugriff auf den CI-Runner selbst',
                        'Vollständiger System-Kompromittierung',
                        'Kompromittiertem Vault selbst']):
    txt(s, '· '+p, 6.85, 2.3+i*0.24, 5.7, 0.24, size=10, color=WHITE)

# Drei Limitierungs-Karten  y=3.1, h=2.85 → endet 5.95 ✓
lims = [
    ('🤖  AI Review', RED, [
        ('Falsch-Positive möglich',    'KI kann sich irren'),
        ('Code verlässt das Netzwerk', 'Datenschutz-Problem'),
        ('Kosten pro Commit',          'Token-basierte API'),
        ('Latenz 5–15s',              'Pipeline wird langsamer'),
    ]),
    ('🏠  Self-Hosted', ORANGE, [
        ('Höherer Ops-Aufwand',        'Updates, Backups selbst'),
        ('Kein SLA-Support',           'Community only'),
        ('Vault-Komplexität',          'Setup nicht trivial'),
        ('Single Point of Failure',    'Vault down → alles down'),
    ]),
    ('🔐  Vault', BLUE, [
        ('Runner-Kompromiss',          'Root-Zugriff gewinnt immer'),
        ('AppRole Secret verteilen',   'secret_id muss irgendwo hin'),
        ('Root Token = God Mode',      'Vault selbst absichern'),
        ('App braucht /refresh',       'Renewal-Logik nötig'),
    ]),
]
for i, (title, col, points) in enumerate(lims):
    x = 0.45 + i*4.18
    box(s, x, 3.1, 3.97, 2.85, fill=SURF, border=col)
    txt(s, title, x+0.2, 3.18, 3.6, 0.4, size=13, bold=True, color=col)
    for j, (label, detail) in enumerate(points):
        txt(s, '· '+label, x+0.2, 3.65+j*0.55, 3.6, 0.27, size=11, bold=True, color=WHITE)
        txt(s, '  '+detail,x+0.2, 3.92+j*0.55, 3.6, 0.25, size=10, color=MUTED)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# 14 — Fazit
# ══════════════════════════════════════════════════════════════════════════════
s = slide(); hbar(s, GREEN)
heading(s, 'Fazit — Vom Secret zum Zero Trust', '')

rows = [
    ('Secret Management', 'Hardcoded im Repo',       'Vault — niemals auf Disk',              RED, GREEN),
    ('DB-Zugriff',        'Statisch, permanent',      'Dynamic Creds, TTL 60s',               RED, GREEN),
    ('Secret Scanning',   'Manuell / nie',            'gitleaks + Pre-Commit Hook',           RED, GREEN),
    ('Code-Qualität',     'Kein automatisches Review','Gemini AI Review in der Pipeline',     RED, GREEN),
    ('Vendor Lock-in',    'GitHub Actions / SaaS',    '100 % Self-Hosted, Open Source',       ORANGE, GREEN),
    ('Blast Radius',      'Einmal gestohlen = ewig',  'Begrenzt auf TTL (szenarioabhängig)', RED, ORANGE),
    ('Audit',             'Keine Spur',               'Vault Audit Log — lückenlos',          RED, GREEN),
]
box(s, 0.45, 1.05, 12.43, 0.38, fill=DKGREY)
txt(s, 'Thema',            0.65, 1.11, 3.8, 0.28, size=11, bold=True, color=MUTED)
txt(s, 'Naive Pipeline ❌', 4.7,  1.11, 3.8, 0.28, size=11, bold=True, color=RED)
txt(s, 'Zero-Trust ✅',    8.85, 1.11, 4.0, 0.28, size=11, bold=True, color=GREEN)

for i, (label, bad, good, bc, gc) in enumerate(rows):
    y = 1.46 + i*0.52
    box(s, 0.45, y, 12.43, 0.5,
        fill=SURF if i%2==0 else RGBColor(0x13,0x19,0x20))
    txt(s, label, 0.65, y+0.1, 3.8, 0.32, size=12, bold=True, color=WHITE)
    txt(s, bad,   4.7,  y+0.1, 3.8, 0.32, size=12, color=bc)
    txt(s, good,  8.85, y+0.1, 4.0, 0.32, size=12, color=gc)

# Abschluss-Quote  y=5.18, h=0.65
box(s, 0.45, 5.18, 12.43, 0.65, fill=DKGREEN, border=GREEN)
txt(s, '"Kein System ist unknackbar — aber Zero Trust macht jeden Angriff teurer, langsamer und sichtbarer."',
    0.65, 5.3, 12.0, 0.45, size=14, color=GREEN, align=PP_ALIGN.CENTER)

txt(s, 'github.com/uplif3/oss-pipeline-auer-erli',
    0.45, 5.98, 12.43, 0.35, size=13, color=BLUE, align=PP_ALIGN.CENTER)

footer(s)


# ══════════════════════════════════════════════════════════════════════════════
# Speichern
# ══════════════════════════════════════════════════════════════════════════════
out = (r'C:\Users\Richi\OneDrive - FH OOe\Dokumente\Studium'
       r'\02_CICD\project\Zero-Trust-Pipeline.pptx')
prs.save(out)
print(f'Gespeichert: {out}')
print(f'Folien: {len(prs.slides)}')
for i, sl in enumerate(prs.slides, 1):
    first = next((sh.text_frame.text[:55]
                  for sh in sl.shapes if sh.has_text_frame
                  and sh.text_frame.text.strip()), '—')
    print(f'  {i:02d}. {first}')

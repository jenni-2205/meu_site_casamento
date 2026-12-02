import json
import os
import sqlite3
import time
from datetime import date
from werkzeug.utils import secure_filename

from flask import Flask, abort, g, redirect, render_template, request, url_for, session
from markupsafe import Markup

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024
app.secret_key = os.environ.get("SECRET_KEY", "casamento-flask-secret-020324")
BUDGET_PASSWORD = os.environ.get("BUDGET_PASSWORD", "020324")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE_DIR, "casamento.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
DIAS = "segunda-feira terça-feira quarta-feira quinta-feira sexta-feira sábado domingo".split()

SVG_ICONS = {
    "home": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1V9.5z"/></svg>',
    "tasks": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M8 12l2.5 2.5L16 9"/></svg>',
    "gifts": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13"/><path d="M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7"/><path d="M7.5 8a2.5 2.5 0 0 1 0-5C9 3 12 8 12 8s3-5 4.5-5a2.5 2.5 0 0 1 0 5"/></svg>',
    "budget": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="3"/><circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01M18 12h.01"/></svg>',
    "guests": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    "notes": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg>',
    "link": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>',
    "rings": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="14" r="5"/><circle cx="15" cy="14" r="5"/><path d="M15 9l-1.5-2.5L15 4l1.5 2.5L15 9z"/></svg>',
    "edit": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
    "eye": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>',
    "eye_off": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"/><path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.526 13.526 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61"/><line x1="2" y1="2" x2="22" y2="22"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
}

TYPES = {
    "tasks": {"label": "Checklist de tarefas", "fields": [
        ["t", "Tarefa", "text"], ["cat", "Categoria", "text"],
        ["date", "Prazo", "date"], ["note", "Observações", "area"]]},
    "gifts": {"label": "Lista de presentes", "fields": [
        ["name", "Presente", "text"], ["qty", "Quantidade", "number"],
        ["price", "Preço aproximado (R$)", "number"], ["link", "Loja ou link", "text"],
        ["status", "Situação", "sel", ["Quero", "Reservado", "Ganhei"]], ["who", "Quem deu", "text"]]},
    "budget": {"label": "Orçamento", "fields": [
        ["name", "Item", "text"], ["planned", "Previsto (R$)", "number"],
        ["paid", "Pago (R$)", "number"], ["note", "Observações", "text"]]},
    "guests": {"label": "Convidados", "fields": [
        ["name", "Nome do convidado", "text"], ["group", "Grupo (família, amigos…)", "text"],
        ["status", "Situação", "sel", ["Pendente", "Confirmado", "Não vem"]],
        ["companions", "Acompanhantes", "text"]]},
    "notes": {"label": "Anotações livres", "fields": []},
}

TASKS = """Essencial|Definir o orçamento total e quem vai ajudar|2026-12-06
Essencial|Definir o número aproximado de convidados|2026-12-10
Essencial|Escolher e reservar o local da cerimônia|2026-12-12
Essencial|Escolher e reservar o local da festa / buffet|2026-12-15
Essencial|Decidir sobre cerimonialista ou assessoria|2026-12-20
Convidados|Escolher padrinhos e madrinhas|2026-12-15
Convidados|Enviar o save the date|2027-01-05
Convidados|Montar a lista final de convidados|2027-01-15
Convidados|Encomendar os convites|2027-01-20
Convidados|Enviar os convites|2027-02-05
Convidados|Confirmar presenças (RSVP)|2027-03-05
Convidados|Montar o mapa de mesas|2027-03-15
Papelada|Separar documentos para a habilitação no cartório|2026-12-20
Papelada|Pedir certidões atualizadas|2027-01-05
Papelada|Escolher o regime de bens (pacto antenupcial, se precisar)|2027-01-15
Papelada|Dar entrada na habilitação de casamento (tem prazo de validade)|2027-01-25
Papelada|Curso de noivos (se a cerimônia for religiosa)|2027-02-15
Fornecedores|Contratar fotógrafo e filmagem|2026-12-28
Fornecedores|Contratar DJ / banda / música da cerimônia|2027-01-10
Fornecedores|Definir decoração e flores|2027-01-10
Fornecedores|Provar e fechar cardápio, bolo e doces|2027-01-15
Fornecedores|Contratar cabelo e maquiagem|2027-01-31
Visual|Escolher o vestido e agendar as provas|2026-12-20
Visual|Traje do noivo|2027-01-15
Visual|Escolher as alianças|2027-01-31
Visual|Sapatos e acessórios|2027-02-20
Visual|Teste de cabelo e maquiagem|2027-03-06
Visual|Prova final das roupas|2027-03-13
Presentes|Definir a data do chá de panela|2026-12-10
Presentes|Montar a lista do chá de panela e convidar|2027-01-10
Presentes|Criar a lista de presentes do casamento|2027-01-10
Presentes|Chá de panela|2027-02-20
Lua de mel|Escolher destino e orçamento|2027-01-31
Lua de mel|Reservar passagens e hospedagem|2027-02-15
Lua de mel|Conferir passaporte e documentos de viagem|2027-02-15
Reta final|Despedida de solteiros|2027-03-13
Reta final|Confirmar todos os fornecedores|2027-03-20
Reta final|Fazer o cronograma do dia e a playlist|2027-03-22
Reta final|Preparar a mala da lua de mel e o kit de emergência do dia|2027-03-25
Reta final|O grande dia|2027-03-27
Depois|Agradecer aos convidados|2027-04-10
Depois|Atualizar documentos (se for o caso)|2027-04-15"""

CHA = "Jogo de panelas|1;Frigideiras antiaderentes|2;Jogo de facas|1;Tábuas de corte|2;Jogo de talheres|1;Jogo de pratos|1;Jogo de copos|1;Taças|1;Potes herméticos|1;Escorredor de louças|1;Liquidificador|1;Batedeira|1;Air fryer|1;Sanduicheira|1;Panela de pressão|1;Assadeiras|2;Peneiras|2;Utensílios de silicone|1;Jarra de suco|1;Panos de prato|6;Cesto de roupas|1;Lixeira de cozinha|1"
CAS = "Jogo de cama casal|2;Toalhas de banho|4;Edredom|1;Travesseiros|2;Aspirador de pó|1;Ferro de passar|1;Cafeteira|1;Micro-ondas|1;Jogo de jantar|1;Máquina de lavar|1;Cota da lua de mel|1"
BUD = "Local da cerimônia;Buffet e festa;Decoração e flores;Fotografia e vídeo;Vestido e acessórios;Traje do noivo;Alianças;Convites e papelaria;Música / DJ;Bolo e doces;Cabelo e maquiagem;Cerimonialista;Lua de mel;Cartório e documentos;Imprevistos"


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def init_db():
    c = sqlite3.connect(DB)
    c.executescript("""
        CREATE TABLE IF NOT EXISTS screens(
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            icon TEXT,
            type TEXT NOT NULL,
            text TEXT DEFAULT '',
            public INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, screen_id INTEGER NOT NULL, data TEXT NOT NULL, done INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
        CREATE TABLE IF NOT EXISTS guest_blocks(
            id INTEGER PRIMARY KEY,
            kind TEXT NOT NULL,
            title TEXT DEFAULT '',
            content TEXT DEFAULT '',
            media_url TEXT DEFAULT '',
            required INTEGER DEFAULT 0,
            pos INTEGER DEFAULT 0
        );
    """)
    cols = [r[1] for r in c.execute("PRAGMA table_info(screens)").fetchall()]
    if "public" not in cols:
        c.execute("ALTER TABLE screens ADD COLUMN public INTEGER DEFAULT 0")

    defaults = [
        ("a", "Jennifer"), ("b", ""), ("date", "2027-03-27"), ("place", ""),
        ("note", "Um passo de cada vez. Vai dar tudo certo!"), ("bg_photo", ""),
        ("hero_mode", "palette"), ("hero_collage", "[]"),
        ("guest_eyebrow", "Save the Date · Celebração"),
        ("guest_rsvp_title", "Confirmação de Presença"),
        ("guest_rsvp_desc", "Preencha seus dados abaixo para confirmar sua ida ao evento."),
        ("guest_gift_title", "Lista de Presentes"),
        ("guest_gift_desc", "Escolha um item da lista ou adicione um presente especial de sua preferência."),
    ]
    for k, v in defaults:
        c.execute("INSERT OR IGNORE INTO settings VALUES (?,?)", (k, v))

    if not c.execute("SELECT 1 FROM screens").fetchone():
        def add(name, typ, rows, pub=0):
            sid = c.execute("INSERT INTO screens(name,icon,type,public) VALUES (?,?,?,?)", (name, typ, typ, pub)).lastrowid
            c.executemany("INSERT INTO items(screen_id,data) VALUES (?,?)",
                          [(sid, json.dumps(r, ensure_ascii=False)) for r in rows])

        gifts = lambda s: [{"name": n, "qty": int(q), "price": 0, "link": "", "status": "Quero", "who": ""}
                           for n, q in (x.split("|") for x in s.split(";"))]
        add("Checklist", "tasks", [dict(zip(("cat", "t", "date"), l.split("|")), note="") for l in TASKS.splitlines()])
        add("Chá de panela", "gifts", gifts(CHA), pub=1)
        add("Presentes do casamento", "gifts", gifts(CAS), pub=0)
        add("Orçamento", "budget", [{"name": n, "planned": 0, "paid": 0, "note": ""} for n in BUD.split(";")])
        add("Convidados", "guests", [])
    c.commit()
    c.close()


def get_cfg():
    data = {r["k"]: r["v"] for r in db().execute("SELECT * FROM settings")}

    raw_collage = data.get("hero_collage", "[]")
    if isinstance(raw_collage, str):
        try:
            data["hero_collage"] = json.loads(raw_collage) if raw_collage.strip() else []
        except Exception:
            data["hero_collage"] = []
    elif not isinstance(raw_collage, list):
        data["hero_collage"] = []

    return data


def get_guest_blocks():
    return db().execute("SELECT * FROM guest_blocks ORDER BY pos, id").fetchall()


def all_screens():
    return db().execute("SELECT * FROM screens ORDER BY id").fetchall()


def get_screen(sid):
    return db().execute("SELECT * FROM screens WHERE id=?", (sid,)).fetchone() or abort(404)


def items_of(sid):
    out = []
    for r in db().execute("SELECT * FROM items WHERE screen_id=? ORDER BY id", (sid,)):
        d = json.loads(r["data"])
        d["id"], d["done"] = r["id"], r["done"]
        out.append(d)
    return out


def item_row(iid):
    return db().execute("SELECT i.*, s.type FROM items i JOIN screens s ON s.id=i.screen_id WHERE i.id=?",
                        (iid,)).fetchone() or abort(404)


def save_uploaded_file(file_storage, prefix="img"):
    if not file_storage or not file_storage.filename:
        return ""
    ext = os.path.splitext(secure_filename(file_storage.filename))[1].lower() or ".jpg"
    fname = f"{prefix}_{int(time.time() * 1000)}{ext}"
    file_storage.save(os.path.join(UPLOAD_DIR, fname))
    return url_for("static", filename=f"uploads/{fname}")


def parse(typ):
    out = {}
    for f in TYPES[typ]["fields"]:
        key = f[0]
        if typ == "guests" and key == "companions":
            comp_list = [c.strip() for c in request.form.getlist("companions[]") if c.strip()]
            out["companions"] = ", ".join(comp_list) if comp_list else request.form.get("companions", "").strip()
            continue
        v = request.form.get(key, "").strip()
        if f[2] == "number":
            try:
                n = float(v.replace(",", "."))
                v = int(n) if n == int(n) else n
            except ValueError:
                v = 0
        out[key] = v
    return out


def back():
    return redirect(request.referrer or url_for("home"))


def count_companions(i):
    comp = i.get("companions", "")
    if isinstance(comp, list):
        return len([x for x in comp if str(x).strip()])
    if isinstance(comp, str) and comp.strip():
        return len([x for x in comp.split(",") if x.strip()])
    return int(i.get("plus") or 0)


def normalize_name(txt):
    return " ".join((txt or "").strip().lower().split())


def get_authorized_people(guests):
    """Retorna lista ordenada de todos os nomes autorizados (titulares + acompanhantes) e set normalizado."""
    authorized_display = []
    seen = set()

    for g in guests:
        main_name = (g.get("name") or "").strip()
        if main_name:
            norm = normalize_name(main_name)
            if norm not in seen:
                seen.add(norm)
                authorized_display.append(main_name)

        comp_raw = g.get("companions") or ""
        comp_list = comp_raw if isinstance(comp_raw, list) else [c.strip() for c in str(comp_raw).split(",") if c.strip()]
        for c in comp_list:
            norm_c = normalize_name(c)
            if norm_c and norm_c not in seen:
                seen.add(norm_c)
                authorized_display.append(c)

    authorized_display.sort(key=lambda s: s.lower())
    return authorized_display, seen


def summary(s):
    its, t = items_of(s["id"]), s["type"]
    if t == "tasks":
        return f"{sum(i['done'] for i in its)} de {len(its)} concluídas"
    if t == "gifts":
        return f"{sum(i['status'] == 'Ganhei' for i in its)} de {len(its)} ganhos"
    if t == "budget":
        return f"{brl(sum(i['paid'] for i in its))} pagos de {brl(sum(i['planned'] for i in its))}"
    if t == "guests":
        return f"{sum(i['status'] == 'Confirmado' for i in its)} confirmados de {len(its)}"
    return (s["text"] or "Vazio por enquanto")[:50]


@app.template_filter("dm")
def dm(iso):
    try:
        d = date.fromisoformat(iso)
        return f"{d.day:02d} {MESES[d.month - 1][:3]}"
    except (ValueError, TypeError):
        return ""


@app.template_filter("brl")
def brl(v):
    return "R$ " + f"{float(v or 0):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@app.template_filter("icon_svg")
def icon_svg(key):
    svg = SVG_ICONS.get(key) or SVG_ICONS["tasks"]
    return Markup(svg)


@app.context_processor
def inject():
    return {
        "screens": all_screens(),
        "types": TYPES,
        "cur": None,
        "SVG": {k: Markup(v) for k, v in SVG_ICONS.items()},
    }


# ---------- páginas internas ----------
@app.route("/")
def home():
    cfg = get_cfg()
    try:
        d = date.fromisoformat(cfg["date"])
        days, longdate = (d - date.today()).days, f"{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}"
    except (ValueError, KeyError):
        days, longdate = 0, ""
    tasks = []
    for s in all_screens():
        if s["type"] == "tasks":
            for i in items_of(s["id"]):
                i["screen"] = s["name"]
                tasks.append(i)
    done = sum(i["done"] for i in tasks)
    pct = round(done / len(tasks) * 100) if tasks else 0
    nxt = sorted((i for i in tasks if not i["done"]), key=lambda i: i.get("date") or "9")[:6]
    today = date.today().isoformat()
    for i in nxt:
        i["late"] = bool(i.get("date")) and i["date"] < today
    return render_template("home.html", cfg=cfg, days=days, longdate=longdate, pct=pct, nxt=nxt,
                           summaries={s["id"]: summary(s) for s in all_screens()})


@app.route("/tela/<int:sid>", methods=["GET", "POST"])
def tela(sid):
    s = get_screen(sid)
    t = s["type"]
    its, ctx, today = items_of(sid), {}, date.today().isoformat()

    if t == "tasks":
        hide = request.args.get("ocultar") == "1"
        for i in its:
            i["late"] = not i["done"] and bool(i.get("date")) and i["date"] < today
        lst = sorted((i for i in its if not (hide and i["done"])), key=lambda i: i.get("date") or "9")
        groups = {}
        for i in lst:
            groups.setdefault(i.get("cat") or "Outras", []).append(i)
        ctx = {
            "hide": hide,
            "groups": groups.items(),
            "summary": summary(s),
            "pct": round(sum(i["done"] for i in its) / len(its) * 100) if its else 0,
        }
    elif t == "gifts":
        for i in its:
            i["st"] = ["Quero", "Reservado", "Ganhei"].index(i["status"])
        ctx = {
            "stats": [
                (len(its), "itens"),
                (sum(i["st"] == 2 for i in its), "ganhos"),
                (sum(i["st"] == 1 for i in its), "reservados"),
            ]
        }
    elif t == "budget":
        if request.args.get("bloquear") == "1":
            session.pop("budget_unlocked", None)
            return redirect(url_for("tela", sid=sid))

        budget_error = False
        if request.method == "POST":
            if (request.form.get("budget_password") or "").strip() == BUDGET_PASSWORD:
                session["budget_unlocked"] = True
                return redirect(url_for("tela", sid=sid))
            budget_error = True

        if not session.get("budget_unlocked"):
            return render_template(
                "screen.html",
                s=s,
                items=[],
                cur=sid,
                budget_locked=True,
                budget_error=budget_error,
                stats=[],
            )

        p, q = sum(i["planned"] for i in its), sum(i["paid"] for i in its)
        for i in its:
            i["pct"] = min(100, i["paid"] / i["planned"] * 100) if i["planned"] else 0
        ctx = {
            "stats": [
                (brl(p), "previsto"),
                (brl(q), "pago"),
                (brl(max(p - q, 0)), "falta pagar"),
            ],
            "budget_locked": False,
            "budget_error": False,
        }
    elif t == "guests":
        for i in its:
            i["st"] = {"Pendente": 0, "Não vem": 1, "Confirmado": 2}[i["status"]]
            i["comp_count"] = count_companions(i)
            if isinstance(i.get("companions"), list):
                i["companions"] = ", ".join(i["companions"])
        ctx = {
            "stats": [
                (sum(1 + i["comp_count"] for i in its), "pessoas no total"),
                (sum(1 + i["comp_count"] for i in its if i["st"] == 2), "confirmadas"),
                (sum(i["st"] == 0 for i in its), "sem resposta"),
            ]
        }

    ctx.setdefault("budget_locked", False)
    ctx.setdefault("budget_error", False)
    return render_template("screen.html", s=s, items=its, cur=sid, **ctx)

@app.post("/casal")
def casal():
    for k in ("a", "b", "date", "place", "note"):
        db().execute("INSERT INTO settings VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
                     (k, request.form.get(k, "").strip()))

    bg_url = request.form.get("bg_photo", "").strip()
    if request.form.get("remove_photo") == "1":
        bg_url = ""
    uploaded = save_uploaded_file(request.files.get("bg_file"), "hero")
    if uploaded:
        bg_url = uploaded

    db().execute("INSERT INTO settings VALUES ('bg_photo',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (bg_url,))
    db().commit()
    return redirect(url_for("home"))


# ---------- Editor dedicado da Tela dos Convidados ----------
@app.route("/convidados/personalizar")
def portal_editor():
    guest_screen = db().execute("SELECT id FROM screens WHERE type='guests' ORDER BY id LIMIT 1").fetchone()
    return render_template(
        "guest_editor.html",
        cfg=get_cfg(),
        blocks=get_guest_blocks(),
        guest_sid=guest_screen["id"] if guest_screen else None,
        ok=request.args.get("ok"),
    )


@app.post("/portal/config")
def portal_config():
    conn = db()
    cfg = get_cfg()

    cfg["guest_eyebrow"] = request.form.get("guest_eyebrow", "").strip()
    cfg["guest_rsvp_title"] = request.form.get("guest_rsvp_title", "").strip()
    cfg["guest_rsvp_desc"] = request.form.get("guest_rsvp_desc", "").strip()
    cfg["guest_gift_title"] = request.form.get("guest_gift_title", "").strip()
    cfg["guest_gift_desc"] = request.form.get("guest_gift_desc", "").strip()

    hero_mode = request.form.get("hero_mode", "palette").strip()
    if hero_mode not in ("palette", "single", "collage"):
        hero_mode = "palette"
    cfg["hero_mode"] = hero_mode

    if hero_mode == "palette" or request.form.get("remove_photo") == "1":
        cfg["bg_photo"] = ""
    else:
        uploaded = save_uploaded_file(request.files.get("bg_file"), prefix="hero")
        if uploaded:
            cfg["bg_photo"] = uploaded
        elif "bg_photo" in request.form:
            cfg["bg_photo"] = request.form.get("bg_photo", "").strip()

    collage_list = list(cfg.get("hero_collage") or [])

    if request.form.get("clear_collage") == "1":
        collage_list = []

    for f in request.files.getlist("collage_files"):
        url = save_uploaded_file(f, prefix="collage")
        if url:
            collage_list.append(url)

    extra_urls = request.form.get("collage_urls", "").strip()
    if extra_urls:
        for line in extra_urls.splitlines():
            u = line.strip()
            if u:
                collage_list.append(u)

    cfg["hero_collage"] = json.dumps(collage_list[:8], ensure_ascii=False)

    for k, v in cfg.items():
        conn.execute(
            "INSERT INTO settings (k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v",
            (k, "" if v is None else str(v)),
        )
    conn.commit()

    return redirect(url_for("portal_editor", ok="saved"))


@app.post("/convidados/bloco/novo")
def portal_bloco_novo():
    kind = request.form.get("kind", "text")
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    required = 1 if request.form.get("required") == "1" else 0
    media_url = request.form.get("media_url", "").strip()

    uploaded = save_uploaded_file(request.files.get("media_file"), "block")
    if uploaded:
        media_url = uploaded

    if kind == "photo" and not media_url:
        return redirect(url_for("portal_editor"))
    if kind in ("text", "field") and not title and not content:
        return redirect(url_for("portal_editor"))

    db().execute(
        "INSERT INTO guest_blocks(kind, title, content, media_url, required) VALUES (?,?,?,?,?)",
        (kind, title, content, media_url, required),
    )
    db().commit()
    return redirect(url_for("portal_editor", ok="added"))


@app.post("/convidados/bloco/<int:bid>/excluir")
def portal_bloco_excluir(bid):
    db().execute("DELETE FROM guest_blocks WHERE id=?", (bid,))
    db().commit()
    return redirect(url_for("portal_editor", ok="deleted"))


@app.post("/tela/<int:sid>/editar")
def tela_editar(sid):
    s = get_screen(sid)
    db().execute("UPDATE screens SET name=? WHERE id=?",
                 (request.form.get("name", "").strip() or s["name"], sid))
    db().commit()
    return back()


@app.post("/tela/<int:sid>/publicar")
def tela_publicar(sid):
    get_screen(sid)
    db().execute("UPDATE screens SET public = 1 - COALESCE(public, 0) WHERE id=?", (sid,))
    db().commit()
    return back()


@app.post("/tela/<int:sid>/notas")
def tela_notas(sid):
    get_screen(sid)
    db().execute("UPDATE screens SET text=? WHERE id=?", (request.form.get("text", ""), sid))
    db().commit()
    return back()


@app.post("/tela/<int:sid>/item")
def item_novo(sid):
    if get_screen(sid)["type"] == "budget" and not session.get("budget_unlocked"):
        return redirect(url_for("tela", sid=sid))
    data = parse(get_screen(sid)["type"])
    if any(data.values()):
        db().execute("INSERT INTO items(screen_id,data) VALUES (?,?)", (sid, json.dumps(data, ensure_ascii=False)))
        db().commit()
    return back()


@app.post("/item/<int:iid>/editar")
def item_editar(iid):
    r = item_row(iid)
    if get_screen(r["screen_id"])["type"] == "budget" and not session.get("budget_unlocked"):
        return redirect(url_for("tela", sid=r["screen_id"]))
    old_data = json.loads(r["data"])
    new_data = parse(r["type"])
    if "extra_answers" in old_data:
        new_data["extra_answers"] = old_data["extra_answers"]
    db().execute("UPDATE items SET data=? WHERE id=?", (json.dumps(new_data, ensure_ascii=False), iid))
    db().commit()
    return back()


@app.post("/item/<int:iid>/excluir")
def item_excluir(iid):
    r = item_row(iid)
    if get_screen(r["screen_id"])["type"] == "budget" and not session.get("budget_unlocked"):
        return redirect(url_for("tela", sid=r["screen_id"]))
    db().execute("DELETE FROM items WHERE id=?", (iid,))
    db().commit()
    return back()


@app.post("/item/<int:iid>/toggle")
def item_toggle(iid):
    item_row(iid)
    db().execute("UPDATE items SET done = 1 - done WHERE id=?", (iid,))
    db().commit()
    return back()


@app.post("/item/<int:iid>/ciclar")
def item_ciclar(iid):
    r = item_row(iid)
    d = json.loads(r["data"])
    op = next(f[3] for f in TYPES[r["type"]]["fields"] if f[0] == "status")
    d["status"] = op[(op.index(d["status"]) + 1) % len(op)] if d.get("status") in op else op[0]
    db().execute("UPDATE items SET data=? WHERE id=?", (json.dumps(d, ensure_ascii=False), iid))
    db().commit()
    return back()


# ---------- portal público dos convidados ----------
@app.route("/convidados")
def portal_convidados():
    cfg = get_cfg()
    try:
        d = date.fromisoformat(cfg["date"])
        days = (d - date.today()).days
        longdate = f"{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}"
    except (ValueError, KeyError):
        days, longdate = 0, ""

    gift_screens = []
    for s in db().execute("SELECT * FROM screens WHERE type='gifts' AND public=1 ORDER BY id"):
        its = [i for i in items_of(s["id"]) if i.get("status") != "Ganhei"]
        gift_screens.append({"id": s["id"], "name": s["name"], "items": its})

    guest_screen = db().execute("SELECT id FROM screens WHERE type='guests' ORDER BY id LIMIT 1").fetchone()
    guests = items_of(guest_screen["id"]) if guest_screen else []
    authorized_names, _ = get_authorized_people(guests)

    # Mapa: nome normalizado -> lista de acompanhantes vinculados ao convite
    guest_companions_map = {}
    for g_item in guests:
        main_n = (g_item.get("name") or "").strip()
        comp_raw = g_item.get("companions") or ""
        comp_list = comp_raw if isinstance(comp_raw, list) else [c.strip() for c in str(comp_raw).split(",") if c.strip()]
        if main_n:
            guest_companions_map[normalize_name(main_n)] = comp_list
        for c in comp_list:
            others = ([main_n] if main_n else []) + [x for x in comp_list if normalize_name(x) != normalize_name(c)]
            guest_companions_map.setdefault(normalize_name(c), others)

    blocks = get_guest_blocks()
    content_blocks = [b for b in blocks if b["kind"] in ("text", "photo")]
    field_blocks = [b for b in blocks if b["kind"] == "field"]

    return render_template(
        "guest_portal.html",
        cfg=cfg,
        days=days,
        longdate=longdate,
        gift_screens=gift_screens,
        guests=guests,
        authorized_names=authorized_names,
        guest_companions_map=guest_companions_map,
        content_blocks=content_blocks,
        field_blocks=field_blocks,
        ok=request.args.get("ok"),
        err=request.args.get("err"),
    )


@app.post("/convidados/rsvp")
def portal_rsvp():
    raw_name = request.form.get("name", "").strip()
    status = request.form.get("status", "Confirmado")
    kept_companions = [c.strip() for c in request.form.getlist("companions[]") if c.strip()]
    has_comp_sync = request.form.get("companions_synced") == "1"

    if not raw_name:
        return redirect(url_for("portal_convidados"))

    guest_screen = db().execute("SELECT id FROM screens WHERE type='guests' ORDER BY id LIMIT 1").fetchone()
    if not guest_screen:
        return redirect(url_for("portal_convidados", err="not_listed") + "#rsvp")

    sid = guest_screen["id"]
    all_guests = items_of(sid)
    authorized_names, authorized_set = get_authorized_people(all_guests)
    official_map = {normalize_name(n): n for n in authorized_names}

    norm_main = normalize_name(raw_name)
    if norm_main not in authorized_set:
        return redirect(url_for("portal_convidados", err="not_listed") + "#rsvp")

    valid_companions = []
    for c in kept_companions:
        norm_c = normalize_name(c)
        if norm_c not in authorized_set:
            return redirect(url_for("portal_convidados", err="comp_not_listed") + "#rsvp")
        if norm_c != norm_main and official_map[norm_c] not in valid_companions:
            valid_companions.append(official_map[norm_c])

    extra_answers = {}
    for b in get_guest_blocks():
        if b["kind"] == "field":
            val = request.form.get(f"extra_field_{b['id']}", "").strip()
            if val:
                extra_answers[b["title"] or f"Campo {b['id']}"] = val

    target_item = None
    for it in all_guests:
        if normalize_name(it.get("name")) == norm_main:
            target_item = it
            break

    if not target_item:
        for it in all_guests:
            comp_raw = it.get("companions") or ""
            comp_list = [normalize_name(x) for x in str(comp_raw).split(",") if x.strip()]
            if norm_main in comp_list:
                target_item = it
                break

    if target_item:
        target_item["status"] = status
        if has_comp_sync:
            main_norm = normalize_name(target_item.get("name"))
            final_comps = [c for c in valid_companions if normalize_name(c) != main_norm]
            target_item["companions"] = ", ".join(final_comps)

        if extra_answers:
            prev_ans = target_item.get("extra_answers") or {}
            prev_ans.update(extra_answers)
            target_item["extra_answers"] = prev_ans

        iid = target_item.pop("id")
        target_item.pop("done", None)
        db().execute("UPDATE items SET data=? WHERE id=?", (json.dumps(target_item, ensure_ascii=False), iid))
        db().commit()

    return redirect(url_for("portal_convidados", ok="rsvp"))


@app.post("/convidados/presente/<int:iid>")
def portal_reservar_presente(iid):
    r = item_row(iid)
    who = request.form.get("who", "").strip()
    d = json.loads(r["data"])
    if d.get("status") == "Quero" and who:
        d["status"] = "Reservado"
        d["who"] = who
        db().execute("UPDATE items SET data=? WHERE id=?", (json.dumps(d, ensure_ascii=False), iid))
        db().commit()
    return redirect(url_for("portal_convidados", ok="gift"))


@app.post("/convidados/presente/extra")
def portal_presente_extra():
    who = request.form.get("who", "").strip()
    item_name = request.form.get("name", "").strip()
    note = request.form.get("note", "").strip()
    sid = request.form.get("screen_id", type=int)

    if not who or not item_name:
        return redirect(url_for("portal_convidados"))

    target = None
    if sid:
        target = db().execute("SELECT id FROM screens WHERE id=? AND type='gifts'", (sid,)).fetchone()
    if not target:
        target = db().execute("SELECT id FROM screens WHERE type='gifts' AND public=1 ORDER BY id LIMIT 1").fetchone()
    if not target:
        target = db().execute("SELECT id FROM screens WHERE type='gifts' ORDER BY id LIMIT 1").fetchone()

    if target:
        data = {
            "name": item_name,
            "qty": 1,
            "price": 0,
            "link": note or "Presente extra escolhido pelo convidado",
            "status": "Reservado",
            "who": who,
        }
        db().execute("INSERT INTO items(screen_id,data) VALUES (?,?)", (target["id"], json.dumps(data, ensure_ascii=False)))
        db().commit()

    return redirect(url_for("portal_convidados", ok="gift"))


@app.template_filter("is_url")
def is_url(val):
    s = (val or "").strip().lower()
    return s.startswith(("http://", "https://", "www.")) or (
        "." in s and " " not in s and any(s.endswith(ext) or f"{ext}/" in s for ext in (".com", ".br", ".net", ".org", ".io", ".shop", ".store"))
    )


@app.template_filter("fix_url")
def fix_url(val):
    s = (val or "").strip()
    if not s:
        return ""
    if not s.lower().startswith(("http://", "https://")):
        return "https://" + s
    return s


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5004, debug=True, use_reloader=False)
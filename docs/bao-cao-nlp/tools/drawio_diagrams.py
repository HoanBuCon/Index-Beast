"""Sinh các sơ đồ draw.io (mxGraph XML) của báo cáo vào figures/drawio/*.drawio.

Mỗi tệp mở và chỉnh sửa được bằng draw.io / app.diagrams.net. Xuất PNG bằng draw.io desktop:
    draw.io.exe -x -f png -s 2 -b 12 -o figures/<tên>.png figures/drawio/<tên>.drawio

Quy ước bố cục: các khối nối với nhau được đặt thẳng hàng để mũi tên là đoạn thẳng hoặc chữ L,
nhãn của mũi tên đặt ở đoạn không có đường hay khối khác đi qua.
"""

from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "figures" / "drawio"
FONT = "fontFamily=Times New Roman;fontSize=14;"
S = {
    "box": "rounded=1;whiteSpace=wrap;html=1;fillColor=#DEEAF6;strokeColor=#1F4E79;" + FONT,
    "key": "rounded=1;whiteSpace=wrap;html=1;fillColor=#9DC3E6;strokeColor=#1F4E79;fontStyle=1;" + FONT,
    "ext": "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFF2CC;strokeColor=#BF9000;" + FONT,
    "ok": "rounded=1;whiteSpace=wrap;html=1;fillColor=#E2F0D9;strokeColor=#548235;" + FONT,
    "warn": "rounded=1;whiteSpace=wrap;html=1;fillColor=#FBE5D6;strokeColor=#C55A11;" + FONT,
    "db": "shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;size=10;fillColor=#EDEDED;strokeColor=#595959;" + FONT,
    "dec": "rhombus;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#1F4E79;" + FONT,
    "term": "ellipse;whiteSpace=wrap;html=1;fillColor=#1F4E79;fontColor=#FFFFFF;strokeColor=#1F4E79;" + FONT,
    "actor": "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;" + FONT,
    "uc": "ellipse;whiteSpace=wrap;html=1;fillColor=#DEEAF6;strokeColor=#1F4E79;" + FONT,
    "group": "rounded=1;arcSize=6;whiteSpace=wrap;html=1;dashed=1;fillColor=none;strokeColor=#7F7F7F;verticalAlign=top;align=left;spacingLeft=10;spacingTop=2;fontStyle=2;" + FONT,
    "groupb": "rounded=1;arcSize=4;whiteSpace=wrap;html=1;dashed=1;fillColor=none;strokeColor=#7F7F7F;verticalAlign=bottom;align=left;spacingLeft=10;spacingBottom=4;fontStyle=2;" + FONT,
    "lane": "swimlane;horizontal=0;whiteSpace=wrap;html=1;startSize=34;fillColor=#F2F2F2;strokeColor=#7F7F7F;fontStyle=1;" + FONT,
    "table": "rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=6;fillColor=#FFFFFF;strokeColor=#1F4E79;" + FONT.replace("14", "13"),
    "note": "shape=note;whiteSpace=wrap;html=1;size=12;fillColor=#FFFFFF;strokeColor=#7F7F7F;" + FONT.replace("14", "13"),
    "life": "shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;size=40;fillColor=#DEEAF6;strokeColor=#1F4E79;fontStyle=1;" + FONT,
}
E = "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeColor=#262626;" + FONT.replace("14", "12") + "labelBackgroundColor=#FFFFFF;"
ES = "html=1;endArrow=block;endFill=1;strokeColor=#262626;" + FONT.replace("14", "12") + "labelBackgroundColor=#FFFFFF;"
BOTH = "startArrow=block;startFill=1;"


def at(ex=None, ey=None, nx=None, ny=None):
    """Điểm ra/vào cố định trên cạnh khối (tọa độ tương đối 0..1)."""
    s = ""
    if ex is not None:
        s += f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;"
    if nx is not None:
        s += f"entryX={nx};entryY={ny};entryDx=0;entryDy=0;"
    return s


class D:
    def __init__(self, name):
        self.name, self.cells, self.n = name, [], 0

    def v(self, key, label, x, y, w=160, h=56, style="box", extra=""):
        self.cells.append(
            f'<mxCell id="{key}" value="{escape(label, {chr(34): "&quot;"})}" style="{S.get(style, style)}{extra}" '
            f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return key

    def e(self, a, b, label="", style=None, extra="", pts=(), lx=None, ly=None):
        """Mũi tên giữa hai khối. lx: vị trí nhãn dọc theo đường (-1 = đầu, 0 = giữa, 1 = cuối); ly: lệch ngang."""
        self.n += 1
        attrs = ' relative="1"'
        if lx is not None:
            attrs += f' x="{lx}"'
        if ly is not None:
            attrs += f' y="{ly}"'
        geo = f'<mxGeometry{attrs} as="geometry">'
        if ly is not None:
            geo += '<mxPoint as="offset"/>'
        if pts:
            geo += "<Array as=\"points\">" + "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts) + "</Array>"
        geo += "</mxGeometry>"
        self.cells.append(
            f'<mxCell id="e{self.n}" value="{escape(label)}" style="{style or E}{extra}" edge="1" parent="1" '
            f'source="{a}" target="{b}">{geo}</mxCell>')

    def line(self, x1, y1, x2, y2, label="", extra=""):
        """Mũi tên tự do (cho sơ đồ tuần tự)."""
        self.n += 1
        self.cells.append(
            f'<mxCell id="l{self.n}" value="{escape(label)}" style="{ES}{extra}" edge="1" parent="1">'
            f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/>'
            f'<mxPoint x="{x2}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')

    def save(self):
        OUT.mkdir(parents=True, exist_ok=True)
        xml = ('<mxfile host="drawio"><diagram name="' + self.name + '"><mxGraphModel grid="1" gridSize="10" '
               'page="0" background="#FFFFFF"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
               + "".join(self.cells) + "</root></mxGraphModel></diagram></mxfile>")
        (OUT / f"{self.name}.drawio").write_text(xml, encoding="utf-8")


def rag_pipeline():
    d = D("rag_pipeline")
    W, G = 200, 30          # độ rộng khối, khoảng cách
    col = [20 + i * (W + G) for i in range(6)]
    d.v("g1", "Giai đoạn ngoại tuyến (lập chỉ mục)", 0, 0, col[3] + W + 20, 120, "group")
    d.v("g2", "Giai đoạn trực tuyến (hỏi đáp)", col[2] - 20, 190, col[5] + W + 20 - (col[2] - 20), 120, "group")
    for i, (k, t, st) in enumerate([("a", "Tài liệu nguồn", "box"), ("b", "Làm sạch và chia đoạn", "box"),
                                    ("c", "Mã hóa (embedding)", "box"), ("idx", "Chỉ mục vector", "db")]):
        d.v(k, t, col[i], 40, W, 64, st)
    for i, (k, t) in enumerate([("q", "Câu hỏi"), ("r", "Truy xuất top-k"), ("p", "Ghép đoạn vào prompt"), ("l", "LLM sinh câu trả lời")]):
        d.v(k, t, col[i + 2], 230, W, 64, "key" if k == "l" else "box")
    for a, b in [("a", "b"), ("b", "c"), ("c", "idx"), ("q", "r"), ("r", "p"), ("p", "l")]:
        d.e(a, b)
    d.e("idx", "r", "tìm đoạn gần nhất", extra=at(0.5, 1, 0.5, 0))
    d.save()


def react_loop():
    d = D("react_loop")
    d.v("q", "Câu hỏi", 0, 60, 150, 56, "term")
    d.v("t", "Suy nghĩ (Thought)", 220, 60, 180, 56, "key")
    d.v("a", "Hành động (Action):<br>gọi công cụ", 480, 60, 200, 56)
    d.v("o", "Quan sát (Observation):<br>kết quả công cụ", 480, 220, 200, 56, "ext")
    d.v("f", "Câu trả lời cuối", 0, 220, 150, 56, "ok")
    d.e("q", "t"); d.e("t", "a")
    d.e("a", "o", "công cụ chạy")
    d.e("o", "t", "chưa đủ: lặp lại", extra=at(0, 0.5, 0.67, 1), pts=[(340, 248)])
    d.e("t", "f", "đủ thông tin", extra=at(0.17, 1, 1, 0.5), pts=[(250, 248)], lx=0.3)
    d.save()


def workflow_online():
    """Quy trình nghiệp vụ dạng làn bơi. Mỗi mũi tên là đoạn thẳng hoặc chữ L, không đi qua khối khác."""
    d = D("workflow_online")
    W = 1340
    lanes = [("Người chơi", 130), ("Web / Discord + API", 140), ("Agent (LangGraph)", 250), ("Ngữ cảnh, sinh và kiểm tra", 230)]
    y = 0
    for i, (name, h) in enumerate(lanes):
        d.v(f"L{i}", name, 0, y, W, h, "lane")
        y += h
    d.v("reply2", "Trả lời câu hỏi lại<br>(lượt mới)", 60, 38, 170, 54, "warn")
    d.v("start", "Đặt câu hỏi", 315, 40, 130, 50, "term")
    d.v("out", "Nhận câu trả lời<br>kèm nguồn, ảnh", 790, 36, 220, 58, "ok")
    d.v("api", "Xác thực, giới hạn tần suất,<br>hạn mức ngày", 280, 172, 200, 58)
    d.v("mem", "Nạp memory và<br>các lượt gần đây", 540, 172, 200, 58)
    d.v("tools", "Thực thi công cụ: tìm kho, kiểm tên,<br>mở bằng chứng, tìm web,<br>ghi điều kiện, chạy Python", 170, 296, 270, 74, "ext")
    d.v("ag", "Agent phân tích ý định,<br>chọn công cụ", 540, 296, 200, 74, "key")
    d.v("ask", "Câu hỏi lại", 60, 419, 170, 52, "warn")
    d.v("dec", "Kết thúc<br>bằng?", 560, 400, 160, 90, "dec")
    d.v("rep", "Trả lời ngắn<br>(chào hỏi, từ chối)", 800, 419, 200, 52)
    d.v("ctx", "Dựng ngữ cảnh:<br>≤ 5 bằng chứng Agent chọn", 530, 570, 220, 62)
    d.v("gen", "Sinh JSON có trích dẫn", 800, 574, 200, 54)
    d.v("chk", "Kiểm trích dẫn nguyên văn,<br>sinh lại ≤ 1, Answer Guard", 1060, 566, 240, 70)
    d.v("img", "Chọn ảnh<br>(song song)", 845, 670, 110, 50, "note")
    d.e("start", "api", extra=at(0.5, 1, 0.5, 0))
    d.e("api", "mem")
    d.e("mem", "ag", extra=at(0.5, 1, 0.5, 0))
    d.e("ag", "tools", "gọi", extra=at(0, 0.3, 1, 0.3))
    d.e("tools", "ag", "kết quả", extra=at(1, 0.7, 0, 0.7))
    d.e("ag", "dec", extra=at(0.5, 1, 0.5, 0))
    d.e("dec", "ask", "hỏi lại", extra=at(0, 0.5, 1, 0.5))
    d.e("dec", "rep", "trả lời ngắn", extra=at(1, 0.5, 0, 0.5))
    d.e("dec", "ctx", "kết thúc", extra=at(0.5, 1, 0.5, 0))
    d.e("ctx", "gen"); d.e("gen", "chk")
    d.e("gen", "img", extra="dashed=1;" + at(0.5, 1, 0.5, 0))
    d.e("chk", "out", "hợp lệ", extra=at(0.5, 0, 1, 0.5), pts=[(1180, 65)], lx=0.2)
    d.e("rep", "out", extra=at(0.5, 0, 0.5, 1))
    d.e("ask", "reply2", "gửi thẳng cho người chơi", extra=at(0.5, 0, 0.5, 1), lx=0.35)
    d.e("reply2", "api", extra="dashed=1;" + at(0.85, 1, 0.1, 0), pts=[(204.5, 150), (300, 150)])
    d.save()


def clarify_sequence():
    d = D("clarify_sequence")
    cols = {"p": ("Người chơi", 80), "s": ("Máy chủ", 420), "a": ("Agent", 760)}
    for k, (t, x) in cols.items():
        d.v(k, t, x - 70, 0, 140, 640, "life")
    msgs = [
        ("p", "s", "“Build cho nhân vật của tôi”"),
        ("s", "a", "câu hỏi + memory + lượt gần đây"),
        ("a", "s", "hỏi lại: level, lớp nhân vật"),
        (None, "s", "Lưu yêu cầu chờ, hạn 30 phút"),
        ("s", "p", "câu hỏi lại"),
        ("p", "s", "“level 80, Samurai” + mã yêu cầu"),
        ("s", "a", "câu gốc + câu hỏi lại + câu trả lời"),
        (None, "a", "Ghi điều kiện → tìm kiếm →<br>chạy Python → kết thúc"),
        ("a", "s", "bằng chứng + kết quả tính"),
        ("s", "p", "câu trả lời có trích dẫn"),
    ]
    y = 84
    for a, b, t in msgs:
        if a is None:
            x = cols[b][1]
            w = 240 if b == "a" else 230
            d.v(f"n{y}", t, x - w / 2, y - 22, w, 44, "note")
        else:
            d.line(cols[a][1], y, cols[b][1], y, t, extra="verticalAlign=bottom;" + ("dashed=1;" if a != "p" and b == "p" else ""))
        y += 56
    d.save()


def offline_pipeline():
    d = D("offline_pipeline")
    steps = [("c", "1. Thu thập"), ("f", "2. Lọc"), ("t", "3. Biến đổi"),
             ("k", "4. Chia đoạn<br>(≤ 450 token)"), ("i", "5. Lập chỉ mục")]
    for n, (k, t) in enumerate(steps):
        d.v(k, t, 40 + n * 210, 120, 160, 60, "key" if k == "i" else "box")
    for a, b in zip("cftk", "ftki"):
        d.e(a, b)
    d.v("src", "eldenring.wiki.gg<br>MediaWiki API", -210, 122, 180, 56, "ext")
    d.v("raw", "Bản thô theo revision<br>+ ảnh, mã băm", 20, 250, 200, 70, "db")
    d.v("dec", "Nhật ký quyết định<br>(giữ/bỏ + lý do)", 240, 255, 180, 56, "note")
    d.v("qd", "Qdrant: dense vector E5<br>+ sparse vector BM25", 810, 250, 220, 74, "db")
    d.v("pg", "PostgreSQL:<br>tài liệu, đoạn, công việc", 1080, 113, 210, 74, "db")
    d.v("upd", "Cập nhật tăng dần: chỉ dựng lại các trang có revision mới", 240, 10, 560, 46, "warn")
    d.e("src", "c")
    d.e("c", "raw", extra=at(0.5, 1, 0.5, 0))
    d.e("f", "dec", extra=at(0.5, 1, 0.5, 0))
    d.e("i", "qd", extra=at(0.5, 1, 0.5, 0))
    d.e("i", "pg", extra=at(1, 0.5, 0, 0.5))
    d.e("upd", "c", extra="dashed=1;" + at(0, 0.5, 0.5, 0), pts=[(120, 33)])
    d.save()


def usecase():
    d = D("usecase")
    ucs = ["Xem đoạn nguồn trích dẫn", "Chọn chế độ tìm web", "Chia sẻ câu trả lời", "Xem trace và thống kê",
           "Đăng nhập, xem và xóa lịch sử", "Đặt câu hỏi, trả lời câu hỏi lại", "/ask, nhắc tên bot",
           "/clear user (xóa memory)", "/setup, /clear all (quản trị server)"]
    step, y0 = 62, 50
    d.v("sys", "Hệ thống Index Beast", 240, 0, 360, y0 + len(ucs) * step + 10, "group")
    for i, t in enumerate(ucs):
        d.v(f"u{i}", t, 270, y0 + i * step, 300, 46, "uc")
    cy = lambda i: y0 + i * step + 23
    d.v("web", "Người chơi web", 20, cy(2.5) - 35, 40, 70, "actor")
    d.v("dc", "Người chơi Discord", 20, cy(6.5) - 35, 40, 70, "actor")
    d.v("adm", "Quản trị viên", 760, cy(3.5) - 35, 40, 70, "actor")
    st = "endArrow=none;html=1;strokeColor=#595959;"
    for i in (0, 1, 2, 4, 5):
        d.e("web", f"u{i}", style=st)
    for i in (5, 6, 7, 8):
        d.e("dc", f"u{i}", style=st)
    for i in (3, 4):
        d.e("adm", f"u{i}", style=st)
    d.save()


def architecture():
    d = D("architecture")
    # Giao diện
    d.v("gC", "Giao diện", 380, 0, 400, 100, "group")
    d.v("web", "Web React + Vite<br>(SSE)", 400, 30, 170, 56)
    d.v("bot", "Discord bot<br>(discord.js)", 590, 30, 170, 56)
    # Backend: các khối thẳng hàng theo hàng
    d.v("gB", "Backend", 260, 130, 640, 490, "group")
    d.v("caddy", "Caddy: HTTPS, web tĩnh, chuyển tiếp API", 290, 160, 580, 44)
    d.v("api", "FastAPI: xác thực, giới hạn tần suất, hạn mức", 290, 225, 580, 44)
    d.v("svc", "Dịch vụ hỏi đáp: hội thoại, khóa, thời hạn, trace", 290, 290, 580, 44)
    d.v("graph", "Đồ thị LangGraph<br>scope → memory → <b>agent</b> → context → prompt", 290, 355, 580, 62, "key")
    d.v("gen", "Generator JSON, kiểm trích dẫn,<br>Answer Guard, chọn ảnh", 290, 445, 200, 62)
    d.v("tools", "9 công cụ<br>của Agent", 530, 445, 160, 62, "ext")
    d.v("rr", "Truy xuất hybrid,<br>reranker (CPU)", 730, 445, 140, 62, "ext")
    d.v("py", "Sandbox Python<br>(tiến trình con)", 730, 545, 140, 56, "note")
    # Lưu trữ
    d.v("gD", "Lưu trữ", 930, 180, 220, 350, "group")
    d.v("rd", "Redis<br>giới hạn, hạn mức", 960, 217, 160, 60, "db")
    d.v("pg", "PostgreSQL<br>hội thoại, trace", 960, 282, 160, 60, "db")
    d.v("qd", "Qdrant<br>corpus + memory", 960, 446, 160, 60, "db")
    # Dịch vụ ngoài
    d.v("gE", "Dịch vụ ngoài", 0, 330, 220, 290, "group")
    d.v("ds", "DeepSeek API<br>(DeepSeek Flash)", 30, 362, 160, 140, "warn")
    d.v("tv", "Tavily<br>Search + Extract", 30, 545, 160, 56, "warn")
    d.e("web", "caddy", extra=at(0.5, 1, None, None)); d.e("bot", "caddy", extra=at(0.5, 1, None, None))
    for a, b in [("caddy", "api"), ("api", "svc"), ("svc", "graph")]:
        d.e(a, b, extra=at(0.5, 1, 0.5, 0))
    d.e("graph", "gen", extra=at(0.172, 1, 0.5, 0))
    d.e("graph", "tools", extra=at(0.552, 1, 0.5, 0))
    d.e("tools", "rr", extra=at(1, 0.5, 0, 0.5))
    d.e("rr", "qd", extra=at(1, 0.5, 0, 0.5))
    d.e("tools", "py", extra=at(0.8, 1, 0, 0.5), pts=[(658, 573)])
    d.e("tools", "tv", extra=at(0.2, 1, 1, 0.5), pts=[(562, 573)])
    d.e("api", "rd", extra=BOTH + at(1, 0.5, 0, 0.5))
    d.e("svc", "pg", extra=BOTH + at(1, 0.5, 0, 0.5))
    d.e("graph", "ds", extra=BOTH + at(0, 0.5, 1, 0.17))
    d.e("gen", "ds", extra=BOTH + at(0, 0.5, 1, 0.814))
    d.save()


def deployment():
    d = D("deployment")
    d.v("net", "Internet<br>(trình duyệt, Discord)", 530, 0, 220, 56, "ext")
    d.v("vps", "VPS 4 vCPU / 8 GB · Ubuntu 24.04 · Docker Compose (mạng nội bộ)", 40, 110, 960, 430, "groupb")
    d.v("caddy", "caddy<br>cổng 80, 443 (256 MB)", 550, 150, 180, 56)
    d.v("api", "api: FastAPI + Agent<br>E5, MiniLM ONNX (3 GB)", 520, 260, 240, 66, "key")
    d.v("bot", "bot: discord.js<br>(192 MB)", 120, 266, 180, 56)
    d.v("pg", "postgres (1 GB)", 290, 390, 160, 70, "db")
    d.v("qd", "qdrant (1 GB)", 560, 390, 160, 70, "db")
    d.v("rd", "redis (192 MB)", 830, 390, 160, 70, "db")
    d.v("ext", "DeepSeek, Tavily", 1100, 265, 170, 56, "warn")
    d.e("net", "caddy", "HTTPS", extra=at(0.5, 1, 0.5, 0), lx=-0.45)
    d.e("caddy", "api", "/api/*", extra=at(0.5, 1, 0.5, 0))
    d.e("bot", "api", "token dịch vụ", extra=at(1, 0.5, 0, 0.5))
    d.e("api", "pg", extra=at(0.25, 1, 0.5, 0))
    d.e("api", "qd", extra=at(0.5, 1, 0.5, 0))
    d.e("api", "rd", extra=at(0.75, 1, 0.5, 0))
    d.e("api", "ext", "HTTPS", extra=at(1, 0.5, 0, 0.5), lx=0.55)
    d.e("bot", "net", "Gateway Discord", extra="dashed=1;" + at(0.5, 0, 0, 0.5), pts=[(210, 28)], lx=-0.35)
    d.save()


def erd():
    d = D("erd")
    W, H = 250, 104
    T = [
        ("documents", "id · source · title · url<br>revision_id · game_scope", 0, 0),
        ("users", "id · provider<br>provider_user_hash", 300, 0),
        ("auth_sessions", "id · user_id<br>token_hash · expires_at", 600, 0),
        ("ingestion_jobs · eval_runs<br>discord_guild_channels", "(bảng phụ trợ)", 900, 0),
        ("chunks", "id · document_id<br>section · text · lang", 0, 170),
        ("conversations", "id · channel · external_ref<br>client_user_ref · user_id", 300, 170),
        ("messages", "id · conversation_id · role<br>content · sources · grounded<br>rag_trace · latency_ms · tokens", 600, 170),
        ("feedback", "id · message_id<br>rating · reason", 900, 170),
        ("conversation_runtime", "conversation_id<br>state · revision", 280, 350),
        ("conversation_memories", "id · conversation_id · kind<br>key · content · revision", 600, 350),
    ]
    for name, cols, x, y in T:
        w = 220 if name == "conversation_runtime" else W
        d.v(name.split("<")[0].split(" ")[0], f"<b>{name}</b><hr>{cols}", x, y, w, H, "table")
    rel = "edgeStyle=orthogonalEdgeStyle;html=1;endArrow=ERmandOne;startArrow=ERmany;strokeColor=#262626;" + FONT.replace("14", "12")
    d.e("chunks", "documents", style=rel, extra=at(0.5, 0, 0.5, 1))
    d.e("auth_sessions", "users", style=rel, extra=at(0, 0.5, 1, 0.5))
    d.e("conversations", "users", style=rel, extra=at(0.5, 0, 0.5, 1))
    d.e("messages", "conversations", style=rel, extra=at(0, 0.5, 1, 0.5))
    d.e("feedback", "messages", style=rel, extra=at(0, 0.5, 1, 0.5))
    d.e("conversation_memories", "conversations", style=rel, extra=at(0, 0.5, 0.88, 1), pts=[(520, 402)])
    d.e("conversation_runtime", "conversations", style=rel.replace("ERmany", "ERmandOne"), extra=at(0.5, 0, 0.36, 1))
    d.save()


def langgraph():
    d = D("langgraph")
    d.v("s", "START", 0, 140, 100, 46, "term")
    d.v("scope", "scope", 160, 135, 140, 56)
    d.v("memory", "memory", 350, 135, 140, 56)
    d.v("agent", "agent", 540, 135, 140, 56, "key")
    d.v("loop", "Vòng lặp gọi công cụ (ngân sách 6/12 lượt,<br>lượt cuối chỉ được kết thúc)", 450, 0, 320, 62, "ext")
    d.v("pr", "prompt", 540, 300, 140, 56)
    d.v("ctx", "context", 780, 300, 140, 56)
    d.v("e", "END", 380, 305, 100, 46, "term")
    d.e("s", "scope"); d.e("scope", "memory"); d.e("memory", "agent")
    d.e("agent", "loop", extra=BOTH + "dashed=1;" + at(0.5, 0, 0.5, 1))
    d.e("agent", "ctx", "kết thúc", extra=at(1, 0.5, 0.5, 0), pts=[(850, 163)], lx=-0.3)
    d.e("agent", "pr", "hỏi lại / trả lời ngắn", extra=at(0.5, 1, 0.5, 0))
    d.e("ctx", "pr", extra=at(0, 0.5, 1, 0.5))
    d.e("pr", "e", extra=at(0, 0.5, 1, 0.5))
    d.save()


def turn_sequence():
    d = D("turn_sequence")
    cols = {"api": ("API", 70), "ag": ("Agent", 310), "tl": ("Công cụ", 560), "gn": ("Generator", 800), "ck": ("Bộ kiểm tra", 1020)}
    for k, (t, x) in cols.items():
        d.v(k, t, x - 65, 0, 130, 650, "life")
    msgs = [("api", "ag", "câu hỏi + ngữ cảnh"), ("ag", "tl", "kiểm tên + tìm kho (song song)"),
            ("tl", "ag", "bản xem trước"), ("ag", "tl", "mở bằng chứng"), ("tl", "ag", "toàn văn + mã đoạn trích"),
            ("ag", "tl", "chạy Python (khi cần tính)"), ("tl", "ag", "kết quả in ra"),
            ("ag", "gn", "kết thúc: bằng chứng, ý định, kết quả tính"), ("gn", "ck", "JSON có trích dẫn"),
            ("ck", "gn", "sai định dạng: sinh lại tối đa 1 lần"), ("ck", "api", "câu trả lời đã kiểm, nguồn, ảnh")]
    y = 84
    for a, b, t in msgs:
        back = cols[a][1] > cols[b][1]
        d.line(cols[a][1], y, cols[b][1], y, t, extra="verticalAlign=bottom;" + ("dashed=1;" if back else ""))
        y += 50
    d.save()


ALL = [rag_pipeline, react_loop, workflow_online, clarify_sequence, offline_pipeline, usecase, architecture,
       deployment, erd, langgraph, turn_sequence]

if __name__ == "__main__":
    for f in ALL:
        f()
        print("wrote", f.__name__)

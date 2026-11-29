# Kiến trúc và quy trình xử lý của IndexBeast

IndexBeast là hệ thống hỏi đáp song ngữ Việt–Anh do nhóm 4 Hollows phát triển trong học phần Xử lý ngôn ngữ tự nhiên. Hệ thống hỗ trợ tra cứu cốt truyện, nhiệm vụ, tuyến đường, cơ chế trò chơi và cách xây dựng nhân vật trong Elden Ring (bản gốc và Shadow of the Erdtree). Phương pháp sử dụng là sinh câu trả lời tăng cường bằng truy xuất (RAG). Một tác tử AI (Agent) tự chọn công cụ, tự đánh giá bằng chứng và quyết định khi nào dừng tìm.

> Cập nhật 26/11/2026 theo mã nguồn nhánh `develop` và bản đã triển khai lên máy chủ. Luồng hiện tại được quyết định ở [ADR 006](adr/006-true-agent.md) (vòng lặp Agent, 22/11/2026).

## A. Quy trình hỏi đáp

### A1. Một lượt hỏi đáp

```mermaid
graph TD
    A["Tiếp nhận câu hỏi từ web hoặc Discord"] --> B["Nạp ngữ cảnh: các lượt gần nhất và ký ức liên quan"]
    B --> C["Agent đọc câu hỏi và chọn công cụ"]
    C -->|"Chào hỏi, ngoài phạm vi, hỏi về hội thoại"| X["Trả lời ngắn, không truy xuất"]
    C -->|"Thiếu thông tin chỉ người chơi biết"| D["Hỏi lại người chơi"]
    D -->|"Người chơi trả lời"| B
    C -->|"Cần dữ kiện"| E["Tìm trong kho nội bộ và, khi chế độ cho phép, trên web"]
    E --> F{"Agent tự đánh giá: đã đủ bằng chứng?"}
    F -->|"Còn thiếu và còn ngân sách"| E
    F -->|"Đủ, hoặc hết ngân sách"| G["Agent kết thúc và chọn tối đa 5 đoạn làm bằng chứng"]
    G --> H["Sinh câu trả lời kèm trích dẫn"]
    H --> I["Kiểm cấu trúc, trích dẫn nguyên văn và câu chữ"]
    I --> J["Trả câu trả lời, nguồn đã trích và ảnh nếu có"]
```

1. **Tiếp nhận và nạp ngữ cảnh.** Hệ thống xác định ngôn ngữ, chế độ tìm web và nạp các lượt hội thoại gần nhất cùng ký ức liên quan của cuộc hội thoại.
2. **Agent tự quyết định.** Không có bước lập kế hoạch hay bước đánh giá riêng. Agent đọc kết quả của từng công cụ rồi quyết định tìm thêm, hỏi lại người chơi hay kết thúc. Server chạy công cụ, kiểm các lời gọi bằng quy tắc cố định (chính sách kho, nguồn gốc điều kiện của người chơi, chính sách tìm web) và giữ giới hạn số lần gọi mô hình cùng thời gian xử lý. Khi server từ chối một lời gọi, lý do được trả lại để Agent tự sửa.
3. **Sinh và kiểm.** DeepSeek viết câu trả lời chỉ từ các đoạn Agent đã chọn. Backend kiểm từng trích dẫn trước khi gửi kết quả về giao diện.

### A2. Ví dụ minh họa

**Câu hỏi** “Green Turtle Talisman lấy ở đâu và cần vật phẩm gì để mở đường vào?”

| Bước | Agent làm gì |
| --- | --- |
| Tìm | Tìm trong kho nội bộ bằng một truy vấn tiếng Anh, giữ nguyên tên vật phẩm. |
| Đọc | Mở toàn văn các đoạn có vẻ liên quan để kiểm cả vị trí lẫn điều kiện mở đường. |
| Bổ sung | Nếu kho nội bộ chỉ có vị trí, ở chế độ **Auto** Agent tự tìm web cho riêng điều kiện mở đường. |
| Dừng | Một đoạn đáng tin cậy nêu rõ cả hai ý là đủ. Nếu chỉ xác minh được vị trí, câu trả lời nêu phần đó và nói rõ điều kiện mở đường chưa xác nhận được. |

Mỗi ý trong câu trả lời gắn số trích dẫn. Người dùng bấm vào số để xem đoạn nguồn tương ứng.

## B. Kiến trúc

### B1. Kiến trúc toàn hệ thống

```mermaid
graph TD
    subgraph CLIENT["Giao diện"]
        WEB["Web React · chat, đăng nhập, trang quản trị"]
        BOT["Discord bot · /ask, nhắc tên, hỏi tiếp trong thread"]
    end
    subgraph BACKEND["Backend FastAPI"]
        API["API · đăng nhập, giới hạn tần suất, hạn mức ngày"]
        CHAT["Dịch vụ hỏi đáp · hội thoại và thời hạn xử lý"]
        AG["LangGraph · vòng lặp Agent và công cụ"]
        GEN["Sinh, kiểm câu trả lời và chọn ảnh"]
    end
    subgraph DATA["Lưu trữ"]
        VEC[("Qdrant · kho tri thức và ký ức hội thoại")]
        DB[("PostgreSQL · tài liệu, người dùng, hội thoại, trace")]
        CACHE[("Redis · bộ đếm giới hạn, hạn mức, phiên OAuth, link chia sẻ")]
    end
    WEB <-->|"HTTPS, SSE qua Caddy"| API
    BOT <-->|"HTTP nội bộ, mã dịch vụ"| API
    API --> CHAT --> AG --> GEN --> API
    API <--> CACHE
    CHAT <--> DB
    AG <-->|"Truy xuất và ký ức"| VEC
    AG <--> TAVILY["Tavily · tìm và trích trang web"]
    AG <--> DS["DeepSeek · Agent và sinh câu trả lời"]
    GEN <--> DS
```

- **Chế độ chạy.** Máy chủ chạy chế độ `rag`; chế độ `mock` chỉ để giả lập khi phát triển. Trên production, hội thoại luôn được lưu trong PostgreSQL. Lưu hội thoại trong RAM chỉ dùng khi phát triển trên máy.
- **Đăng nhập.** Người dùng đăng nhập bằng Discord hoặc Google. Phiên đăng nhập lưu trong PostgreSQL bằng cookie. Khách không đăng nhập vẫn hỏi được, với hạn mức thấp hơn ([ADR 005](adr/005-dang-nhap.md)).
- **Giới hạn sử dụng.** Redis đếm số yêu cầu mỗi phút theo IP (web), theo hội thoại Discord và theo server Discord. Redis cũng giữ hạn mức ngày: số câu hỏi và số token cho khách (theo IP) và cho tài khoản đăng nhập, cộng một trần token chung cho toàn hệ thống. Bot chỉ bị tính vào trần chung này. Nếu Redis lỗi, API từ chối phục vụ thay vì bỏ qua giới hạn.
- **Cách trả kết quả.** Web nhận sự kiện qua SSE: trạng thái xử lý, câu trả lời, nguồn và ảnh. Câu trả lời được giữ lại cho tới khi kiểm xong rồi mới gửi đi một lần, nên người dùng không thấy câu sai rồi bị sửa. Bot Discord gọi API dạng JSON qua mạng nội bộ và dùng chế độ tìm web Auto.
- **Quản trị.** Trang quản trị trên web xem được trace của từng câu trả lời, phản hồi "chưa hữu ích", tình trạng nạp dữ liệu và kết quả đánh giá.

### B2. Agent và công cụ

```mermaid
graph TD
    IN["Câu hỏi, các lượt gần nhất, ký ức, điều kiện đã biết"] --> AG["Agent DeepSeek chọn một công cụ"]
    AG --> SC["search_corpus · tìm kho nội bộ"]
    AG -->|"Khi chế độ web cho phép"| SW["search_web · Tavily"]
    AG --> CN["check_name · tra tên riêng"]
    AG --> OE["open_evidence · mở toàn văn đoạn đã thấy"]
    AG --> SET["set_conditions · ghi điều kiện của người chơi"]
    AG --> PY["run_python · tính toán có kiểm tra"]
    SC --> RET["E5 và BM25, hợp nhất RRF, xếp hạng lại MiniLM"]
    SC & SW & CN & OE & SET & PY & RET -->|"Kết quả trả về Agent"| AG
    AG -->|"finish"| FIN["Yêu cầu chuẩn hóa, ý định, tối đa 5 bằng chứng, kết quả tính"]
    AG -->|"ask_user"| ASK["Câu hỏi lại người chơi"]
    AG -->|"reply"| REP["Trả lời ngắn không cần nguồn"]
    FIN --> WR["Sang bước sinh câu trả lời"]
```

| Công cụ | Vai trò |
| --- | --- |
| `search_corpus` | Tìm trong kho wiki nội bộ. Agent tự viết truy vấn bằng tiếng Anh để khớp kho tiếng Anh, giữ nguyên tên riêng. |
| `search_web` | Tìm và trích nội dung trang web qua Tavily, ưu tiên wiki.gg, Fextralife và trang chính thức nhưng không loại trừ trang khác. |
| `check_name` | Tìm trong kho nội bộ bằng đúng cách người chơi gõ tên (có thể sai chính tả), rồi trả các tiêu đề trang tìm được theo thứ tự truy xuất. Server không chấm chính tả: Agent tự quyết định tên nào đúng, hoặc hỏi lại khi có nhiều tên phù hợp. |
| `open_evidence` | Mở toàn văn và các câu có thể trích của những đoạn đã thấy trong kết quả tìm. |
| `set_conditions` | Ghi điều kiện của người chơi như cấp độ, lớp nhân vật, vũ khí. Giá trị phải có nguyên văn trong lời người chơi (tin nhắn hiện tại, yêu cầu gốc hoặc ký ức hội thoại), hoặc được đánh dấu là giả định. Giả định chỉ dùng trong lượt này. |
| `run_python` | Chạy đoạn mã Python ngắn trong môi trường cô lập (không import, giới hạn 3 giây) để tính phân bổ chỉ số kèm các phép kiểm của chính Agent. |
| `finish` / `ask_user` / `reply` | Ba cách kết thúc: chuyển sang bước viết với bằng chứng đã chọn, hỏi lại người chơi (tối đa 3 vòng), hoặc trả lời ngắn cho chào hỏi, câu ngoài phạm vi và câu hỏi về chính cuộc hội thoại. |

- **Chế độ tìm web.**

  | Chế độ | Hành vi |
  | --- | --- |
  | **Off** | Agent không có công cụ `search_web`. |
  | **Auto** (mặc định, cả Discord) | Agent tự quyết định có tìm web không, thường khi kho nội bộ thiếu hoặc cần thông tin mới. |
  | **Always** | Agent phải tìm web ít nhất một lần trước khi kết thúc; vẫn dùng được kho nội bộ. |

- **Ngân sách.** Mỗi lượt Agent được gọi mô hình tối đa 12 lần khi bật tìm web Auto, 6 lần trong các trường hợp khác. Mỗi lần gọi có thời hạn riêng, và toàn bộ bước chuẩn bị có thời hạn khoảng 25 giây. Khi gần hết ngân sách, server buộc Agent gọi `finish` với bằng chứng đã có.
- **Câu hỏi xây dựng nhân vật.** Agent tìm trang lớp nhân vật và trang vũ khí, rồi tính phân bổ 8 chỉ số bằng `run_python`: tổng bằng cấp độ + 79, mỗi chỉ số không thấp hơn giá trị khởi đầu, không vượt 99, đáp ứng yêu cầu vũ khí. Nếu người chơi không nêu cấp độ hay lớp nhân vật, Agent tự đặt giả định, nêu rõ trong câu trả lời và mời người chơi cho số thật. Agent chỉ hỏi lại khi người chơi muốn bảng chính xác cho nhân vật của mình.
- **Bộ nhớ hội thoại.** Agent nhận tối đa 8 tin nhắn gần nhất của cả người chơi lẫn hệ thống, để hiểu các câu như "phép đó" hay "câu hỏi trước của tôi". Những tin nhắn này không được dùng làm bằng chứng về trò chơi. Ký ức chủ đề và dữ kiện của mỗi cuộc hội thoại được lưu ở một collection Qdrant riêng (`conversation_memories`) và truy hồi theo ngữ nghĩa.

### B3. Sinh và kiểm câu trả lời

```mermaid
graph TD
    EV["Tối đa 5 đoạn Agent đã chọn"] --> W["DeepSeek viết câu trả lời dạng JSON kèm trích dẫn"]
    W --> V{"Cấu trúc và trích dẫn hợp lệ?"}
    V -->|"Lỗi định dạng sửa được"| R["Viết lại một lần"]
    R --> V
    V -->|"Trích không đúng nguyên văn hoặc vẫn lỗi"| ERR["Báo lỗi, không trả câu sai"]
    V -->|"Đạt"| G{"Còn lộ tên trường nội bộ?"}
    G -->|"Có"| AGD["Answer Guard viết lại đúng các câu đó và kiểm lại"]
    G -->|"Không"| OUT["Gửi câu trả lời và các nguồn đã trích"]
    AGD --> OUT
    EV --> IMG["Chọn ảnh song song, chỉ giữ ảnh của nguồn được trích"]
    IMG --> OUT
```

- **Chỉ dùng bằng chứng đã chọn.** Bước viết chỉ thấy các đoạn Agent chọn (tối đa 5 đoạn, khoảng 12.000 ký tự) và kết quả tính của `run_python`. Nếu không có bằng chứng phù hợp, câu trả lời nói rõ là chưa xác nhận được.
- **Trích dẫn.** Mỗi số trích dẫn phải trỏ tới một đoạn có thật, và câu trích phải có nguyên văn trong đoạn đó. Mô hình không được tự viết URL. Lời khuyên lối chơi không cần nguồn chỉ được phép khi Agent đánh dấu câu hỏi là tư vấn.
- **Viết lại khi lỗi.** Lỗi định dạng sửa được thì viết lại tối đa một lần. Trích dẫn không đúng nguyên văn thì không viết lại: hệ thống báo lỗi thay vì trả câu chưa kiểm chứng.
- **Answer Guard.** Nếu câu trả lời lộ tên trường nội bộ (ví dụ `player_profile`), một lượt gọi mô hình viết lại riêng các câu đó, rồi kết quả được kiểm lại. Tên nào vẫn còn sót thì được thay bằng chữ thường.
- **Suy luận có chọn lọc.** Bước viết chỉ bật chế độ suy luận (thinking) khi cấu hình cho phép và Agent báo câu hỏi cần suy luận nhiều bước. Agent mặc định không dùng thinking (cờ thử nghiệm `CHAT_AGENT_THINKING` đang tắt).
- **Ảnh.** Một lượt gọi mô hình ngắn chọn tối đa 3 ảnh, chạy song song với bước viết. Chỉ giữ ảnh thuộc các nguồn được trích. Trên production, ảnh minh họa đang tắt vì kho ảnh lớn (khoảng 7,5 GB) chưa được chép lên máy chủ.

### B4. Truy xuất và chuẩn bị dữ liệu

```mermaid
graph TD
    RAW["Bản lưu trang wiki và ảnh"] --> CLEAN["Làm sạch, phân loại và ghi nhận mục cần rà soát"]
    CLEAN --> CHUNK["Chia đoạn, lưu URL, phiên bản trang và phạm vi nội dung"]
    CHUNK --> FILE[("Dữ liệu JSONL · tài liệu và đoạn trích")]
    FILE --> SQL["Xác thực và nạp PostgreSQL"]
    FILE --> IDX["Chọn đoạn tiếng Anh theo chính sách kho"]
    IDX --> EMB["FastEmbed ONNX · multilingual-e5-small và BM25"]
    EMB --> QD[("Qdrant · vector 384 chiều cosine và BM25 IDF")]
    QD --> SERVE["Tìm lai: E5 và BM25, hợp nhất RRF, xếp hạng lại MiniLM-L12"]
```

- **Tìm lai.** Mỗi truy vấn lấy 30 ứng viên từ tìm vector (E5) và tìm từ khóa (BM25), hợp nhất bằng Reciprocal Rank Fusion. Sau đó một mô hình xếp hạng lại chạy ngay trên máy chủ (MiniLM-L12 dạng ONNX) sắp lại các ứng viên đầu. Nếu quá thời hạn hoặc lỗi, hệ thống giữ thứ tự RRF. Trên golden set 183 câu có nguồn, bước xếp hạng lại nâng Recall@5 từ 83,1% lên 86,6% và MRR@5 từ 0,701 lên 0,738 ([handover reranker](handover/2026-11-24_s5-tv3_reranker-cuc-bo.md)).
- **Dữ liệu.** PostgreSQL và Qdrant được nạp từ cùng bộ JSONL theo hai luồng riêng. Mỗi điểm Qdrant có mã định danh ổn định để nạp lại không bị trùng. Bản `s4-wiki-release` có **4.164 tài liệu và 39.574 đoạn**, trong đó 34.070 đoạn tiếng Anh được lập chỉ mục. Sau khi bổ sung 11 trang lớp nhân vật và chỉ số, collection đang phục vụ có **34.138 điểm** ([handover bổ sung trang class](handover/2026-11-20_s5-tv2_bo-sung-trang-class.md)). Trường phạm vi phiên bản giữ giá trị `unknown` khi chưa đủ căn cứ để phân loại.

## C. Triển khai

```mermaid
graph TD
    subgraph VPS["Một VPS Ubuntu · Docker Compose"]
        CAD["Caddy · TLS Let's Encrypt, header bảo mật, giới hạn kích thước request"]
        BOT["bot · Discord"]
        CAD -->|"Trang web tĩnh"| SPA["Bản build React"]
        CAD -->|"/api"| API["api · FastAPI"]
        BOT -->|"mạng nội bộ"| API
        API --> PG[("postgres")]
        API --> QD[("qdrant")]
        API --> RD[("redis")]
    end
    U["Người dùng"] -->|"HTTPS 443"| FW["Tường lửa máy chủ · giới hạn tốc độ kết nối mỗi IP"]
    FW --> CAD
    DC["Discord"] <--> BOT
    API -->|"Gọi ra ngoài"| EXT["DeepSeek, Tavily"]
```

- **Máy chủ.** Toàn bộ hệ thống chạy trên một VPS Ubuntu 24.04 (4 vCPU, 8 GB RAM), bằng Docker Compose với sáu dịch vụ: `api`, `bot`, `caddy`, `postgres`, `qdrant`, `redis`. Mỗi dịch vụ có giới hạn RAM và CPU riêng. Chỉ Caddy mở cổng 80 và 443 ra ngoài; cơ sở dữ liệu không mở cổng nào. Bot gọi API qua mạng nội bộ của Docker.
- **Caddy.** Caddy tự cấp và gia hạn chứng chỉ HTTPS, phục vụ bản build của web và chuyển tiếp `/api` tới backend mà không đệm SSE. Caddy cũng thêm các header bảo mật, ẩn trang tài liệu API, giới hạn kích thước request và không ghi log truy cập, nên không lưu IP người dùng.
- **Chống quá tải.** Tường lửa của máy chủ giới hạn tốc độ mở kết nối mới của mỗi IP (khoảng 20 kết nối mỗi giây) và chặn IP trong danh sách đen. Trong ứng dụng có thêm giới hạn tần suất và hạn mức ngày (mục B1). Hệ thống chưa có CDN hay lớp chống DDoS bên ngoài.
- **Triển khai và quay lại.** `scripts/deploy.sh` kiểm tra file cấu hình, kéo mã mới, sao lưu PostgreSQL, build lại container, chờ API khỏe, rồi gọi thử `/api/v1/health` qua tên miền. Muốn quay về phiên bản cũ thì chạy lại script với tên phiên bản đó. Migration cơ sở dữ liệu tự chạy khi API khởi động và không tự đảo ngược.
- **Sao lưu.** `scripts/backup.sh` dump PostgreSQL hằng ngày (giữ 7 bản) và chụp snapshot Qdrant hằng tuần (giữ 4 bản). `scripts/restore.sh pg` nạp bản dump vào một cơ sở dữ liệu tạm, kiểm tra rồi mới đổi tên để thay cơ sở dữ liệu đang chạy; bản cũ được giữ lại để quay về. `restore.sh qdrant` khôi phục snapshot của collection. Theo [Production](production.md), lịch sao lưu tự động và việc khôi phục chưa chạy thử trên VPS thật.
- **Mã nguồn và kiểm tra.** Từ 23/11/2026, kho mã tạm chuyển từ GitHub sang GitLab. Vì không dùng CI trên GitLab, mỗi thành viên chạy `scripts/check-all.sh` trước khi tạo merge request. Với backend, script chạy ruff (lint và định dạng), kiểm hợp đồng OpenAPI và unit test kèm coverage. Với web và bot, script kiểm kiểu, chạy test và Prettier; riêng web được build thêm. Integration test chạy riêng. Hook `.githooks/pre-push` (tùy chọn) tự chạy phần kiểm tra liên quan mỗi lần push.

Chi tiết vận hành: [Production](production.md) · [Staging](staging.md) · [Handover triển khai](handover/2026-11-22_s5-tv1_deploy-production.md).

## D. Phương pháp đánh giá

Nhóm xây dựng golden set 200 câu hỏi, mỗi câu có đáp án tham chiếu. 183 câu có nguồn kỳ vọng; 17 câu còn lại dùng để kiểm khả năng từ chối khi thiếu bằng chứng hoặc câu hỏi nằm ngoài phạm vi. Bộ câu hỏi gồm cả câu gõ sai chính tả, không dấu hoặc viết tắt. Cả 200 câu đã được duyệt bằng AI theo ủy quyền của trưởng nhóm; đây chưa phải lượt kiểm trực tiếp của con người. Kết quả ghi theo bộ câu hỏi và phiên bản dữ liệu của từng lần chạy.

| Thành phần | Tiêu chí đánh giá |
| --- | --- |
| Truy xuất | Nguồn kỳ vọng có nằm trong 5 kết quả đầu không (Recall@5), và ở vị trí nào (MRR). |
| Sinh câu trả lời | Độ đúng so với đáp án tham chiếu, và mức độ dữ kiện trong câu trả lời được đoạn trích hỗ trợ (faithfulness). |
| Thời gian phản hồi | Độ trễ đo được trong điều kiện thử nghiệm đã ghi lại. |

## Mã nguồn và tài liệu đối chiếu

- [Chuẩn bị request bằng LangGraph](../backend/app/rag/pipeline.py) · [Vòng lặp Agent](../backend/app/rag/true_agent.py) · [Prompt của Agent](../backend/app/rag/prompts/true_agent.md) · [Sandbox Python](../backend/app/rag/python_sandbox.py) · [ADR 006](adr/006-true-agent.md).
- [Generator và kiểm trích dẫn](../backend/app/rag/generator.py) · [Tavily](../backend/app/adapters/tavily.py) · [Truy xuất Qdrant](../backend/core/vector/store.py) · [Chat service](../backend/app/services/chat.py) · [Hạn mức](../backend/app/services/quota.py) · [Cấu hình và giới hạn RAG](../backend/app/rag/README.md).
- [Golden set](../backend/eval/golden_set.jsonl) · [Handover dữ liệu S4](handover/2026-11-12_s4-tv2_wiki-quality.md) · [Handover vòng lặp Agent](handover/2026-11-22_s5-tv3_true-agent-gd2.md).

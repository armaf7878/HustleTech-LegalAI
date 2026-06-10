# Bối cảnh bài toán
Doanh nghiệp SME tại Việt Nam thường gặp khó khăn trong việc tra cứu và áp dụng các quy định pháp lý liên quan đến Luật Doanh nghiệp, thuế, lao động, hợp đồng... Trợ lý pháp lý AI cho doanh nghiệp được xây dựng nhằm hỗ trợ chủ doanh nghiệp, kế toán, nhân sự tra cứu nhanh các điều luật, hỏi đáp tình huống pháp lý cụ thể và nhận tư vấn sơ bộ dựa trên hệ thống văn bản pháp luật chính thống.

Trong bối cảnh trí tuệ nhân tạo phát triển mạnh mẽ, đặc biệt với sự xuất hiện của các mô hình ngôn ngữ lớn như ChatGPT, DeepSeek và Qwen, nhu cầu xây dựng các hệ thống AI hỗ trợ xử lý văn bản pháp luật ngày càng trở nên quan trọng. Tuy nhiên, so với các ngôn ngữ như tiếng Anh, tiếng Nhật hay tiếng Trung, nguồn tài nguyên và các nghiên cứu về Vietnamese Legal NLP vẫn còn hạn chế.

Nhằm thúc đẩy nghiên cứu và phát triển trong lĩnh vực này, chúng tôi tổ chức cuộc thi về Truy hồi và Hỏi đáp Văn bản Pháp luật Tiếng Việt (Vietnamese Legal Information Retrieval & Question Answering). Cuộc thi hướng tới việc xây dựng các hệ thống AI có khả năng tìm kiếm điều luật liên quan và tự động trả lời các câu hỏi pháp lý dựa trên căn cứ pháp luật.

# Truy hồi thông tin (Information Retrieval - IR)
Truy hồi thông tin (Information Retrieval - IR) là một nhiệm vụ cốt lõi trong NLP, liên quan đến việc xác định thông tin nào phù hợp nhất với một truy vấn cho trước. Trong lĩnh vực pháp luật, nhiệm vụ Truy hồi Văn bản Pháp luật tập trung vào việc xác định điều luật nào có liên quan đến một câu hỏi pháp lý cụ thể. Nhiệm vụ có thể được hình thức hóa như sau: Cho một tập câu hỏi Q = {q1, q2, ..., qn} và một kho điều luật A = {a1, a2, ..., an}, nhiệm vụ yêu cầu xác định một tập con A′ ⊂ A trong đó mỗi điều luật ai ∈ A′ được coi là "liên quan" đến câu hỏi tương ứng q. Chúng tôi gọi một điều luật là "Liên quan" đến một truy vấn nếu câu truy vấn có thể được trả lời Có/Không, được suy ra từ ý nghĩa của điều luật đó.

# Hỏi đáp pháp luật (Legal Question Answering - QA)
Dựa trên các điều luật đã được truy hồi, hệ thống cần sinh ra câu trả lời cho câu hỏi pháp lý tương ứng. Mục tiêu của nhiệm vụ là xây dựng các hệ thống AI có khả năng không chỉ tìm đúng căn cứ pháp luật mà còn hiểu và suy luận nội dung pháp lý để hỗ trợ trả lời tự động cho người dùng.

# Mục tiêu cuộc thi
    Các đội thi cần xây dựng hệ thống AI có khả năng:

## 1. Tra cứu pháp lý chính xác
    Tra cứu điều khoản trong Luật Doanh nghiệp và các văn bản liên quan đến SME.
    Tìm kiếm và truy xuất thông tin pháp luật chính xác từ kho dữ liệu được cung cấp.
    Ưu tiên khả năng retrieval và grounding chính xác.
## 2. Hỏi đáp pháp lý bằng tiếng Việt
    Hiểu ngôn ngữ tự nhiên tiếng Việt.
    Hỏi đáp các tình huống pháp lý thường gặp.
## 3. Dẫn nguồn điều luật
    Trích dẫn điều/khoản/văn bản liên quan.
    Hiển thị rõ nguồn tham chiếu để đảm bảo khả năng kiểm chứng thông tin.
    Hạn chế việc trả lời không có căn cứ pháp lý.
## 4. Tư vấn sơ bộ & cảnh báo giới hạn
    Đưa ra hướng dẫn pháp lý sơ bộ cho người dùng.
    Nhắc nhở các rủi ro tuân thủ trong các tình huống phổ biến.
    Hiển thị cảnh báo giới hạn AI.
## 5. Kiểm soát nội dung sai lệch
    Hạn chế việc AI sinh ra thông tin sai lệch.
    Tránh bịa điều luật hoặc nguồn tham chiếu không tồn tại.
    Tăng độ tin cậy của câu trả lời dựa trên dữ liệu được cung cấp.
## Quy định về dữ liệu bên ngoài và mô hình ngôn ngữ huấn luyện trước (PLMs)
    Bạn thể sử dụng các mô hình ngôn ngữ huấn luyện trước và các LLM có dữ liệu huấn luyện và/hoặc mô hình được công khai có kích trước dưới 14B (ví dụ: Huggingface hoặc các trang tương tự), nhưng bạn không được sử dụng các LLM có mô hình đóng (ví dụ: GPT-4o, Gemini, ...). Ngoài ra, bạn chỉ được sử dụng các mô hình được phát hành trước ngày 1 tháng 3 năm 2026 (giờ Việt Nam).
    Vì mục đích tái lập kết quả, vui lòng đưa thông tin về cách thức lấy mô hình vào bài báo
    Các đội thi phải tuân thủ các ràng buộc sau đối với mô hình ngôn ngữ được sử dụng:
        1. Kích thước: mô hình có số tham số dưới 14B.
        2. Thời điểm ra mắt: mô hình phải được công bố chính thức trước ngày 01/03/2026.
        3. Giấy phép: mô hình phải là mã nguồn mở (open-source), trọng số được phép tải xuống và sử dụng tự do cho mục đích nghiên cứu.
        4. Ban Tổ chức có quyền yêu cầu các đội cung cấp thông tin xác nhận mô hình sử dụng. Bài nộp không đáp ứng các ràng buộc trên sẽ bị loại khỏi bảng xếp hạng.



# Phương pháp đánh giá
    Hiệu năng của hệ thống được đánh giá bằng các chỉ số tự động và thủ công. Chúng tôi sử dụng trung bình macro (chỉ số đánh giá được tính cho từng truy vấn rồi lấy trung bình) để tính điểm đánh giá cuối cùng.

## 3.1 Truy hồi thông tin
    Hiệu suất hệ thống trên nhiệm vụ truy hồi được đánh giá bằng các chỉ số Độ chính xác (Precision), Độ bao phủ (Recall) và điểm F2 macro. Chúng tôi sử dụng macro-average (tính chỉ số đánh giá cho từng truy vấn rồi lấy trung bình) để tính điểm đánh giá cuối cùng.

    Cách trích xuất điều luật từ câu trả lời:
    Hệ thống chấm điểm tự động tìm các pattern "Điều X" trong trường answer của bài nộp, sau đó so sánh với các điều luật trong đáp án (định danh đầy đủ dạng law_id|tên văn bản|Điều X được chuẩn hóa về Điều X).

    Precision (Độ chính xác):
    Precision = trung bình của (số điều luật truy hồi đúng cho mỗi truy vấn) / (số điều luật đã truy hồi cho mỗi truy vấn)

    Recall (Độ bao phủ):
    Recall = trung bình của (số điều luật truy hồi đúng cho mỗi truy vấn) / (số điều luật liên quan của mỗi truy vấn)

    Chỉ số F2:
    F2 = (5 × Precision × Recall) / (4 × Precision + Recall)

## 3.2 Hỏi đáp pháp luật
    Bộ tiêu chí đánh giá bao gồm 5 nhóm:
    Căn cứ chính xác pháp luật: Tỷ lệ câu hỏi có ít nhất một điều luật được trích xuất đúng từ câu trả lời. Đánh giá tự động.
    Tính chính xác nội dung: Đánh giá mức độ chính xác của nội dung câu trả lời so với quy định pháp luật.
    Tính đầy đủ & toàn diện: Đánh giá câu trả lời có bao quát đầy đủ các khía cạnh liên quan của câu hỏi không.
    Tính thực tiễn – khả năng áp dụng: Đánh giá câu trả lời có thể áp dụng thực tế trong bối cảnh pháp lý không.
    Tính rõ ràng – dễ hiểu: Đánh giá câu trả lời có diễn đạt rõ ràng, dễ hiểu cho người đọc không chuyên không.
### 3.2.1 Đánh giá tự động
    Chúng tôi sử dụng các mô hình ngôn ngữ lớn (LLMs) đóng vai trò là giám khảo tự động (LLM-as-a-Judge) để chấm điểm câu trả lời của hệ thống theo bộ tiêu chí 5 nhóm nêu trên. Với mỗi câu trả lời, LLM được cung cấp câu hỏi, câu trả lời tham chiếu, các điều luật căn cứ và câu trả lời của hệ thống cần đánh giá. LLM sẽ chấm điểm từng nhóm tiêu chí kèm theo lý do giải thích cụ thể.
### 3.2.2 Con người đánh giá
    Song song với đánh giá tự động, một tập con các câu trả lời sẽ được đánh giá độc lập bởi các chuyên gia pháp luật theo cùng bộ tiêu chí 5 nhóm. Mỗi chuyên gia chấm điểm từng nhóm tiêu chí theo thang điểm quy định, kèm theo nhận xét về ưu điểm và hạn chế của câu trả lời. Điểm Human Evaluation cuối cùng là trung bình cộng của các chuyên gia tham gia đánh giá.

    Lưu ý: 4 chỉ số đánh giá thủ công (Tính chính xác nội dung, Tính đầy đủ & toàn diện, Tính thực tiễn, Tính rõ ràng) hiện được đặt giá trị 0.0 và sẽ được cập nhật điểm số sau khi ban giám khảo hoàn thành đánh giá.
# Dashboard kết quả
    Các đội thi nộp kết quả dự đoán trực tiếp trên hệ thống Dashboard chính thức của cuộc thi. Mỗi lần nộp bài cần đảm bảo các yêu cầu sau:
        1. Định dạng file: kết quả được nộp dưới dạng file chuẩn theo mẫu do Ban Tổ chức quy định, với cấu trúc trường dữ liệu tuân thủ đúng đặc tả.
        2. Nội dung file: bao gồm kết quả dự đoán cho toàn bộ câu hỏi trong bộ dữ liệu kiểm thử. Các câu hỏi bị thiếu hoặc sai định dạng sẽ bị tính là dự đoán không hợp lệ.
        3. Số lần nộp: mỗi đội được giới hạn số lần nộp bài mỗi ngày (chi tiết sẽ được công bố trên Dashboard) nhằm đảm bảo tính công bằng và tránh hiện tượng dò đáp án.

# Định dạng nộp bài
    Bạn phải nộp một file dự đoán duy nhất tên là results.json, sau đó nén thành file .zip phẳng (không chứa thư mục con). File JSON phải tuân theo cấu trúc sau:
        [
        {
            "id": ,
            "question": "",
            "answer": "",
            "relevant_docs": ["mã văn bản |tên văn bản>"],
            "relevant_articles": ["mã văn bản>|tên văn bản|điều"]
        },
        ...
        ]
    Giải thích:
        1. id: Định danh của câu hỏi (khớp với id trong tập dữ liệu kiểm thử).
        2. question: Nội dung câu hỏi pháp lý.
        3. answer: Câu trả lời văn bản của bạn. Hệ thống chấm điểm sẽ tự động trích xuất các điều luật được đề cập trong câu trả lời để đánh giá.
        4. relevant_docs: Danh sách văn bản pháp luật liên quan. Mỗi phần tử có định dạng: <mã văn bản>|<tên văn bản>. Trường <tên văn bản> phải được viết theo công thức: Loại văn bản + Mã văn bản + Trích yếu.
        5. relevant_articles: Danh sách điều luật liên quan. Mỗi phần tử có định dạng: <mã văn bản>|<tên văn bản>|<điều>. Trường <tên văn bản> phải được viết theo công thức: Loại văn bản + Mã văn bản + Trích yếu.
    Ví dụ bài nộp:
        [
            {
                "id": 1,
                "question": "Doanh nghiệp nhỏ và vừa phải đáp ứng điều kiện nào để được hỗ trợ theo Luật Hỗ trợ doanh nghiệp nhỏ và vừa?",
                "answer": "Doanh nghiệp được hỗ trợ khi được thành lập, tổ chức và hoạt động theo pháp luật về doanh nghiệp; đáp ứng tiêu chí doanh nghiệp nhỏ và vừa, gồm số lao động tham gia bảo hiểm xã hội bình quân năm không quá 200 người và đáp ứng một trong hai tiêu chí: tổng nguồn vốn không quá 100 tỷ đồng hoặc tổng doanh thu của năm trước liền kề không quá 300 tỷ đồng. Ngoài ra, doanh nghiệp phải đáp ứng điều kiện cụ thể của từng nội dung hỗ trợ và thực hiện đầy đủ nghĩa vụ, trách nhiệm theo Luật Hỗ trợ doanh nghiệp nhỏ và vừa và pháp luật có liên quan.",
                "relevant_docs": [
                "04/2017/QH14|Luật Hỗ trợ doanh nghiệp nhỏ và vừa",
                "80/2021/NĐ-CP|Nghị định Quy định chi tiết và hướng dẫn thi hành một số điều của Luật Hỗ trợ doanh nghiệp nhỏ và vừa"
                ],
                "relevant_articles": [
                "04/2017/QH14|Luật Hỗ trợ doanh nghiệp nhỏ và vừa|Điều 4",
                "04/2017/QH14|Luật Hỗ trợ doanh nghiệp nhỏ và vừa|Điều 5",
                "80/2021/NĐ-CP|Nghị định Quy định chi tiết và hướng dẫn thi hành một số điều của Luật Hỗ trợ doanh nghiệp nhỏ và vừa|Điều 5"
                ]
            }
        ]

# Cách tạo file nộp bài
    Đặt tên file là results.json, sau đó nén trực tiếp file đó vào zip (không bọc thêm thư mục):
    Cấu trúc zip hợp lệ: results.json phải nằm ngay ở gốc, không nằm trong thư mục con. 
    submission.zip
    └── results.json



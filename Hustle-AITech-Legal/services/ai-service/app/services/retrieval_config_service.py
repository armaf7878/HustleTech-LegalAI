from typing import Dict, Any, List


class RetrievalConfigService:
    """
    Chọn retrieval config động theo từng loại câu hỏi.

    Mục tiêu:
    - Giữ baseline tốt nhất: top_k=50, threshold=0.95.
    - Câu SME/hỗ trợ/hồ sơ/thủ tục/câu dài nhiều ý: lấy rộng hơn để tăng recall.
    - Câu hỏi số liệu/thời hạn/mức phạt: lấy hẹp hơn để tăng precision.
    """

    def choose_config(
        self,
        question: str,
        top_k: int = 50,
        min_final_k: int = 1,
        max_final_k: int = 5,
        relative_threshold: float = 0.95,
        absolute_min_score: float = 0.45,
        use_dynamic_rule: bool = True,
    ) -> Dict[str, Any]:
        if not use_dynamic_rule:
            return {
                "top_k": top_k,
                "min_final_k": min_final_k,
                "max_final_k": max_final_k,
                "relative_threshold": relative_threshold,
                "absolute_min_score": absolute_min_score,
                "profile": "manual_config",
            }

        q = question.lower().strip()
        q_len = len(q)

        sme_markers = [
            "doanh nghiệp nhỏ và vừa",
            "dnnvv",
            "doanh nghiệp siêu nhỏ",
            "hộ kinh doanh",
            "khởi nghiệp sáng tạo",
            "chuỗi giá trị",
            "cụm liên kết",
            "quỹ phát triển doanh nghiệp nhỏ và vừa",
            "quỹ phát triển dnnvv",
            "quỹ bảo lãnh tín dụng",
            "bảo lãnh tín dụng",
            "hỗ trợ doanh nghiệp",
            "hỗ trợ chi phí",
            "hỗ trợ tư vấn",
            "mạng lưới tư vấn viên",
            "cơ sở ươm tạo",
            "khu làm việc chung",
            "cơ sở kỹ thuật",
            "chuyển đổi số",
        ]

        procedure_markers = [
            "hồ sơ",
            "giấy tờ",
            "thủ tục",
            "quy trình",
            "các bước",
            "nộp hồ sơ",
            "đăng ký",
            "đề nghị",
            "chuẩn bị",
            "thông báo",
            "gửi hồ sơ",
            "cấp giấy",
            "cấp lại",
            "gia hạn",
            "khôi phục",
            "chấm dứt",
            "giải thể",
            "thay đổi",
            "công bố",
            "phát hành",
        ]

        broad_markers = [
            "những gì",
            "bao gồm",
            "các trường hợp",
            "trường hợp nào",
            "điều kiện",
            "tiêu chí",
            "thành phần",
            "nội dung",
            "trách nhiệm",
            "nghĩa vụ",
            "quyền gì",
            "quyền nào",
            "hình thức nào",
            "nguồn nào",
            "căn cứ nào",
            "chi phí nào",
            "mức hỗ trợ",
            "được hỗ trợ",
            "được hưởng",
            "ưu đãi",
        ]

        exact_markers = [
            "bao nhiêu",
            "bao lâu",
            "thời hạn",
            "chậm nhất",
            "tối đa",
            "tối thiểu",
            "mấy ngày",
            "mấy giờ",
            "phần trăm",
            "%",
            "tỷ lệ",
            "mức phí",
            "lãi suất",
            "số tiền",
            "ngày nào",
            "thời điểm nào",
            "khi nào",
        ]

        penalty_markers = [
            "bị phạt",
            "xử phạt",
            "mức phạt",
            "phạt tiền",
            "bị xử lý",
            "khắc phục hậu quả",
            "biện pháp khắc phục",
            "vi phạm hành chính",
            "buộc",
        ]

        multi_issue_markers = [
            "đồng thời",
            "vừa",
            "cùng",
            "khác gì",
            "khác nhau",
            "so với",
            "và nếu",
            "và phải",
            "và được",
            "và có",
            "như thế nào và",
            "gồm những gì và",
            "cần đáp ứng",
            "cần thực hiện",
        ]

        legal_domain_markers = [
            "thuế",
            "hóa đơn",
            "bảo hiểm xã hội",
            "bảo hiểm thất nghiệp",
            "lao động",
            "hợp đồng lao động",
            "sở hữu trí tuệ",
            "nhãn hiệu",
            "sáng chế",
            "kiểu dáng",
            "trọng tài",
            "thương mại",
            "đấu thầu",
            "kế toán",
            "đăng ký doanh nghiệp",
            "hộ kinh doanh",
        ]

        is_sme = self._contains_any(q, sme_markers)
        is_procedure = self._contains_any(q, procedure_markers)
        is_broad = self._contains_any(q, broad_markers)
        is_exact = self._contains_any(q, exact_markers)
        is_penalty = self._contains_any(q, penalty_markers)
        is_multi = self._contains_any(q, multi_issue_markers)

        is_long = q_len >= 230
        is_very_long = q_len >= 330

        domain_count = self._count_any(q, legal_domain_markers)

        # Baseline tốt nhất hiện tại của bạn.
        config = {
            "top_k": 50,
            "min_final_k": 1,
            "max_final_k": 5,
            "relative_threshold": 0.95,
            "absolute_min_score": 0.45,
            "profile": "baseline_095",
        }

        # 1. Câu dài/nhiều ý: cần giữ recall.
        if is_very_long or (is_long and is_multi) or (is_multi and domain_count >= 2):
            config.update({
                "max_final_k": 5,
                "relative_threshold": 0.92,
                "absolute_min_score": 0.42,
                "profile": "complex_multi_wide_092",
            })
            return config

        # 2. Câu SME/hỗ trợ/chính sách: thường cần nhiều điều luật.
        if is_sme and (is_broad or is_procedure or is_multi):
            config.update({
                "max_final_k": 5,
                "relative_threshold": 0.93,
                "absolute_min_score": 0.43,
                "profile": "sme_support_wide_093",
            })
            return config

        # 3. Câu hồ sơ/thủ tục: lấy vừa phải.
        if is_procedure and (is_broad or is_multi):
            config.update({
                "max_final_k": 4,
                "relative_threshold": 0.94,
                "absolute_min_score": 0.44,
                "profile": "procedure_medium_094",
            })
            return config

        # 4. Câu rộng nhưng không quá phức tạp.
        if is_broad and not is_exact:
            config.update({
                "max_final_k": 4,
                "relative_threshold": 0.95,
                "absolute_min_score": 0.45,
                "profile": "broad_balanced_095_k4",
            })
            return config

        # 5. Câu xử phạt/mức phạt: ưu tiên precision.
        if is_penalty:
            config.update({
                "max_final_k": 3,
                "relative_threshold": 0.97,
                "absolute_min_score": 0.45,
                "profile": "penalty_precise_097_k3",
            })
            return config

        # 6. Câu số liệu/thời hạn ngắn gọn: rất dễ cần 1 điều chính.
        if is_exact and not is_multi and not is_broad:
            config.update({
                "max_final_k": 2,
                "relative_threshold": 0.98,
                "absolute_min_score": 0.45,
                "profile": "exact_precise_098_k2",
            })
            return config

        # 7. Câu số liệu nhưng có thêm thủ tục/ngữ cảnh.
        if is_exact and (is_broad or is_procedure or is_multi):
            config.update({
                "max_final_k": 4,
                "relative_threshold": 0.96,
                "absolute_min_score": 0.45,
                "profile": "exact_with_context_096_k4",
            })
            return config

        # 8. Câu ngắn, trực tiếp: giảm trả dư.
        if q_len < 120:
            config.update({
                "max_final_k": 3,
                "relative_threshold": 0.97,
                "absolute_min_score": 0.45,
                "profile": "short_direct_097_k3",
            })
            return config

        return config

    def _contains_any(self, text: str, markers: List[str]) -> bool:
        return any(marker in text for marker in markers)

    def _count_any(self, text: str, markers: List[str]) -> int:
        return sum(1 for marker in markers if marker in text)
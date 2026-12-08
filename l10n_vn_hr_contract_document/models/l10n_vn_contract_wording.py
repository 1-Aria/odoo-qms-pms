# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models

# The generic texts of the company's own clauses (D5); a company replaces them
# with its wording record. No placeholders: values come from the templates.
DEFAULT_WORDING = {
    # form 01 (v1.1, 2026-12-05), generic where it names the company's choices (D69)
    "duties": (
        "thực hiện các công việc của chức danh theo bản mô tả công việc, định mức lao động "
        "và sự phân công, điều hành của người quản lý trực tiếp."
    ),
    "payday": (
        "mỗi tháng một lần, theo Quy chế trả lương của Công ty. Trường hợp ngày trả lương trùng "
        "ngày nghỉ hằng tuần hoặc ngày nghỉ lễ, tết thì trả vào ngày làm việc liền kề trước đó."
    ),
    "bonus": (
        "<p>1. Bên B được xét thưởng theo Quy chế thưởng của Công ty, căn cứ kết quả sản xuất, kinh "
        "doanh và mức độ hoàn thành công việc của Bên B.</p>"
    ),
    "raises": (
        "<p>Bên B được xem xét nâng bậc, nâng lương theo điều kiện, thời gian và mức quy định "
        "trong thang lương, bảng lương và Quy chế trả lương của Công ty. Việc xếp và điều chỉnh "
        "bậc năng suất hoặc nấc lương của Bên B thực hiện theo Quy chế trả lương và được thông "
        "báo bằng văn bản cho Bên B.</p>"
    ),
    "hours": (
        "<p>1. Thời giờ làm việc bình thường không quá 08 giờ trong 01 ngày và không quá 48 giờ "
        "trong 01 tuần, theo Nội quy lao động của Công ty.</p>"
        "<p>2. Làm thêm giờ: khi có nhu cầu, Bên A được tổ chức làm thêm giờ khi Bên B đồng ý, "
        "trong giới hạn của pháp luật.</p>"
        "<p>3. Nghỉ hằng tuần, nghỉ hằng năm, nghỉ lễ, tết, nghỉ việc riêng và nghỉ không hưởng "
        "lương: theo Bộ luật Lao động và Nội quy lao động của Công ty.</p>"
    ),
    "equipment": (
        "<p>1. Bên B được cấp phát phương tiện bảo vệ cá nhân theo Danh mục trang cấp phương "
        "tiện bảo vệ cá nhân của Công ty đối với chức danh công việc của Bên B, bao gồm chủng "
        "loại, số lượng và thời hạn sử dụng; được cấp lại khi hư hỏng hoặc hết thời hạn sử dụng "
        "theo Danh mục.</p>"
        "<p>2. Bên B có nghĩa vụ sử dụng, bảo quản phương tiện bảo vệ cá nhân được cấp phát và "
        "chấp hành nội quy, quy trình về an toàn, vệ sinh lao động.</p>"
        "<p>3. Bên B được Bên A tổ chức huấn luyện an toàn, vệ sinh lao động và khám sức khỏe "
        "định kỳ ít nhất 01 lần mỗi năm theo quy định của pháp luật.</p>"
    ),
    "employee_rights": (
        "<p>1. Được trả lương đầy đủ, đúng hạn và hưởng các chế độ theo hợp đồng này, các quy chế "
        "của Công ty và quy định của pháp luật.</p>"
        "<p>2. Hoàn thành công việc được giao; chấp hành Nội quy lao động, quy định về an toàn, vệ "
        "sinh lao động và sự điều hành hợp pháp của Bên A.</p>"
        "<p>3. Bồi thường thiệt hại khi làm hư hỏng, mất dụng cụ, thiết bị, tài sản của Bên A "
        "theo Nội quy lao động và quy định của pháp luật.</p>"
        "<p>4. Thông báo cho Bên A khi thay đổi nơi cư trú, số điện thoại hoặc tài khoản ngân "
        "hàng nhận lương.</p>"
        "<p>5. Các quyền và nghĩa vụ khác theo quy định của pháp luật.</p>"
    ),
    "employer_rights": (
        "<p>1. Bố trí, điều hành công việc; khen thưởng và xử lý kỷ luật lao động theo Nội quy lao "
        "động và quy định của pháp luật.</p>"
        "<p>2. Trả lương đầy đủ, đúng hạn; bảo đảm điều kiện làm việc, an toàn, vệ sinh lao "
        "động.</p>"
        "<p>3. Đóng bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp và thực hiện các nghĩa vụ "
        "khác theo hợp đồng này và quy định của pháp luật.</p>"
        "<p>4. Bảo vệ dữ liệu cá nhân của Bên B theo quy định của pháp luật.</p>"
    ),
    # forms 05 and 06 (v1.1, 2026-12-05) (D79)
    "probation_equipment": (
        "<p>1. Bên B được cấp phát phương tiện bảo vệ cá nhân theo Danh mục trang cấp phương "
        "tiện bảo vệ cá nhân của Công ty đối với chức danh công việc thử việc.</p>"
        "<p>2. Bên B được huấn luyện an toàn, vệ sinh lao động trước khi làm việc; có nghĩa vụ sử "
        "dụng, bảo quản phương tiện bảo vệ cá nhân được cấp phát và chấp hành nội quy, quy trình "
        "về an toàn, vệ sinh lao động.</p>"
        "<p>3. Trường hợp Bên B bị tai nạn lao động trong thời gian thử việc, Bên A thực hiện "
        "trách nhiệm đối với người bị tai nạn lao động theo quy định của pháp luật về an toàn, vệ "
        "sinh lao động.</p>"
    ),
    "probation_rights": (
        "<p>1. Bên B: hoàn thành công việc được giao; chấp hành Nội quy lao động và sự điều hành "
        "hợp pháp của Bên A; giữ bí mật các thông tin, tài liệu, mẫu mã, rập, sản phẩm mẫu và số "
        "liệu sản xuất của Công ty và của khách hàng; bồi thường thiệt hại khi làm hư hỏng, mất "
        "dụng cụ, thiết bị, tài sản của Bên A theo Nội quy lao động và quy định của pháp luật.</p>"
        "<p>2. Bên A: bố trí, hướng dẫn công việc; trả lương đầy đủ, đúng hạn; bảo đảm điều kiện "
        "làm việc an toàn; bảo vệ dữ liệu cá nhân của Bên B theo quy định của pháp luật.</p>"
    ),
    "training_equipment": (
        "<p>1. Bên B được cấp phát phương tiện bảo vệ cá nhân theo Danh mục trang cấp phương "
        "tiện bảo vệ cá nhân của Công ty đối với nghề, công việc tập nghề.</p>"
        "<p>2. Bên B được huấn luyện an toàn, vệ sinh lao động trước khi tập nghề; có nghĩa vụ sử "
        "dụng, bảo quản phương tiện bảo vệ cá nhân được cấp phát và chấp hành nội quy, quy trình "
        "về an toàn, vệ sinh lao động.</p>"
        "<p>3. Trường hợp Bên B bị tai nạn lao động trong thời gian tập nghề, Bên A thực hiện "
        "trách nhiệm đối với người bị tai nạn lao động theo quy định của pháp luật về an toàn, vệ "
        "sinh lao động.</p>"
    ),
    "training_rights": (
        "<p>1. Bên B: tham gia đầy đủ thời gian tập nghề; làm theo sự hướng dẫn của người hướng "
        "dẫn; chấp hành Nội quy lao động; giữ bí mật các thông tin, tài liệu, mẫu mã, rập, sản "
        "phẩm mẫu và số liệu sản xuất của Công ty và của khách hàng; bồi thường thiệt hại khi làm "
        "hư hỏng, mất dụng cụ, thiết bị, tài sản của Bên A theo Nội quy lao động và quy định của "
        "pháp luật.</p>"
        "<p>2. Bên A: tổ chức, hướng dẫn tập nghề theo Điều 2; trả lương đầy đủ, đúng hạn khi Bên "
        "B tham gia lao động; bảo đảm điều kiện làm việc an toàn; bảo vệ dữ liệu cá nhân của Bên "
        "B theo quy định của pháp luật.</p>"
    ),
    "training_content": (
        "<p>2. Nội dung tập nghề và tiêu chuẩn tay nghề cần đạt được thực hiện theo Quy định đánh "
        "giá tay nghề của Công ty đối với nghề, công việc nêu tại Điều 1.</p>"
    ),
    "training_evaluation": (
        "<p>1. Bên A đánh giá tay nghề của Bên B trong và khi kết thúc thời hạn tập nghề theo Quy "
        "định đánh giá tay nghề của Công ty, và thông báo kết quả cho Bên B bằng văn bản.</p>"
        "<p>2. Khi kết thúc thời hạn tập nghề, nếu Bên B đạt tiêu chuẩn tay nghề và đủ điều kiện "
        "theo quy định của Bộ luật Lao động, hai bên giao kết hợp đồng lao động đối với nghề, công "
        "việc nêu tại Điều 1, với thời điểm bắt đầu là ngày liền kề sau ngày kết thúc tập nghề. "
        "Thời gian tập nghề được tính là thời gian làm việc để tính số ngày nghỉ hằng năm theo quy "
        "định của pháp luật.</p>"
        "<p>3. Nếu Bên B không đạt tiêu chuẩn tay nghề, hợp đồng này chấm dứt khi hết thời hạn tập "
        "nghề.</p>"
        "<p>4. Mỗi bên có quyền chấm dứt hợp đồng này trước thời hạn, với điều kiện báo trước cho "
        "bên kia ít nhất 03 ngày làm việc.</p>"
        "<p>5. Khi hợp đồng này chấm dứt, Bên A thanh toán đầy đủ tiền lương cho thời gian Bên B "
        "đã tham gia lao động trong thời hạn 14 ngày làm việc.</p>"
    ),
}


class L10nVnContractWording(models.Model):
    _name = "l10n_vn.contract.wording"
    _description = "Contract Wording"
    _rec_name = "company_id"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        ondelete="cascade",
    )
    duties = fields.Text(
        string="Duties (Art. 2.2)", default=lambda self: DEFAULT_WORDING["duties"]
    )
    payday = fields.Char(
        string="Payday (Art. 3)", default=lambda self: DEFAULT_WORDING["payday"]
    )
    # step 4 (D69): article 4.1 of the labour form
    bonus = fields.Html(
        string="Bonuses (Art. 4.1)", default=lambda self: DEFAULT_WORDING["bonus"]
    )
    raises = fields.Html(string="Raises", default=lambda self: DEFAULT_WORDING["raises"])
    # the labour form prints its schedule from the calendar from step 4 (D64, D69)
    hours = fields.Html(
        string="Working and Rest Time (no longer printed)",
        default=lambda self: DEFAULT_WORDING["hours"],
    )
    equipment = fields.Html(
        string="Protective Equipment", default=lambda self: DEFAULT_WORDING["equipment"]
    )
    employee_rights = fields.Html(
        string="Employee's Rights and Duties",
        default=lambda self: DEFAULT_WORDING["employee_rights"],
    )
    employer_rights = fields.Html(
        string="Employer's Rights and Duties",
        default=lambda self: DEFAULT_WORDING["employer_rights"],
    )
    # forms 05 and 06 (step 5, D79)
    probation_equipment = fields.Html(
        string="Probation: Equipment and Safety (Art. 5)",
        default=lambda self: DEFAULT_WORDING["probation_equipment"],
    )
    probation_rights = fields.Html(
        string="Probation: Rights and Duties (Art. 6)",
        default=lambda self: DEFAULT_WORDING["probation_rights"],
    )
    training_content = fields.Html(
        string="Apprenticeship: Content (Art. 2.2)",
        default=lambda self: DEFAULT_WORDING["training_content"],
    )
    training_equipment = fields.Html(
        string="Apprenticeship: Equipment and Safety (Art. 5)",
        default=lambda self: DEFAULT_WORDING["training_equipment"],
    )
    training_rights = fields.Html(
        string="Apprenticeship: Rights and Duties (Art. 6)",
        default=lambda self: DEFAULT_WORDING["training_rights"],
    )
    training_evaluation = fields.Html(
        string="Apprenticeship: Assessment and End (Art. 7)",
        default=lambda self: DEFAULT_WORDING["training_evaluation"],
    )

    # extra articles of the forms (step 1.1, D15)
    article_ids = fields.One2many(
        "l10n_vn.contract.article",
        "wording_id",
        string="Extra Articles",
        context={"active_test": False},
    )

    _sql_constraints = [
        (
            "company_unique",
            "unique(company_id)",
            "A company has one contract wording.",
        ),
    ]

    @api.model
    def _for_company(self, company):
        """The company's wording, or an unsaved record holding the generic texts."""
        wording = self.sudo().search([("company_id", "=", company.id)], limit=1)
        if wording:
            return wording
        return self.sudo().new(dict(DEFAULT_WORDING, company_id=company.id))

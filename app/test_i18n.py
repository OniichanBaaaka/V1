import unittest
from i18n import tr, t, set_language, get_language, LANG_ZH, LANG_EN, LANG_VI, SUPPORTED_LANGUAGES

class I18nTests(unittest.TestCase):
    def setUp(self):
        self.original_lang = get_language()

    def tearDown(self):
        set_language(self.original_lang)

    def test_supported_languages(self):
        codes = [code for code, _ in SUPPORTED_LANGUAGES]
        self.assertIn(LANG_VI, codes)
        self.assertIn(LANG_EN, codes)
        self.assertIn(LANG_ZH, codes)

    def test_zh_passthrough(self):
        set_language(LANG_ZH)
        self.assertEqual(get_language(), LANG_ZH)
        self.assertEqual(tr("设置"), "设置")
        self.assertEqual(t("待命"), "待命")

    def test_vi_translation(self):
        set_language(LANG_VI)
        self.assertEqual(get_language(), LANG_VI)
        self.assertEqual(tr("设置"), "Cài đặt")
        self.assertEqual(t("待命"), "Chờ lệnh")
        self.assertEqual(tr("桌面设置"), "Cài đặt bàn làm việc")

    def test_en_translation(self):
        set_language(LANG_EN)
        self.assertEqual(get_language(), LANG_EN)
        self.assertEqual(tr("设置"), "Settings")
        self.assertEqual(t("待命"), "Standby")
        self.assertEqual(tr("桌面设置"), "Desktop Settings")

    def test_vi_token_and_reset_cards(self):
        set_language(LANG_VI)
        self.assertEqual(tr("全部"), "Tất cả")
        self.assertEqual(tr("额外重置"), "Reset bổ sung")
        self.assertEqual(tr("暂无安排"), "Chưa có lịch trình")
        self.assertEqual(tr("有新公告会提醒"), "Sẽ thông báo khi có tin mới")
        self.assertEqual(tr("累计用量相当于约"), "Lượng dùng tích lũy tương đương khoảng")
        self.assertEqual(tr("（第三方）"), " (Bên thứ ba)")
        self.assertEqual(tr("显示时区"), "Múi giờ hiển thị")

    def test_vi_books(self):
        set_language(LANG_VI)
        self.assertEqual(tr("八十天环游地球"), "Tám mươi ngày vòng quanh thế giới")
        self.assertEqual(tr("海底两万里"), "Hai vạn dặm dưới đáy biển")

    def test_vi_chat_and_quota_ui(self):
        set_language(LANG_VI)
        self.assertEqual(tr("下次"), "Lần tới")
        self.assertEqual(tr("额度 · 接口 06:06"), "Hạn ngạch · API 06:06")
        self.assertEqual(tr("额度 · 接口 06:06 · 待刷新"), "Hạn ngạch · API 06:06 · Chờ làm mới")
        self.assertEqual(tr("额度 · 会话记录 12:30"), "Hạn ngạch · Lịch sử hội thoại 12:30")
        self.assertEqual(tr("这里是与白龙的对话；Codex 进度可切换到状态页查看。"), "Đây là cuộc trò chuyện với Bé Long; tiến độ Codex có thể chuyển sang trang trạng thái để xem.")
        self.assertEqual(tr("Enter 发送，Shift+Enter 换行"), "Enter gửi, Shift+Enter xuống dòng")
        self.assertEqual(tr("Enter 发送, Shift+Enter 换行"), "Enter gửi, Shift+Enter xuống dòng")
        self.assertEqual(tr("重试上条"), "Thử lại tin trước")
        self.assertEqual(tr("白龙正在回复…"), "Bé Long đang trả lời…")
        self.assertEqual(tr("跟随桌宠"), "Đi theo Pet")
        self.assertEqual(tr("我"), "Tôi")
        self.assertEqual(tr("白龙"), "Bé Long")
        self.assertEqual(tr("Codex 额度提醒"), "Nhắc nhở hạn ngạch Codex")
        self.assertEqual(tr("5小时额度仅剩 10%"), "Hạn ngạch 5 giờ chỉ còn 10%")
        self.assertEqual(tr("确认删除"), "Xác nhận xóa")
        self.assertEqual(tr("配置已保存；尚未验证连通，请主动发送消息验证。"), "Đã lưu cấu hình; chưa kiểm tra kết nối, hãy chủ động gửi tin nhắn để kiểm tra.")
        self.assertEqual(tr('删除服务“MyService”及其已保存的密钥？聊天记录会保留。'), 'Xóa dịch vụ "MyService" cùng khóa đã lưu? Lịch sử trò chuyện sẽ được giữ lại.')
        self.assertEqual(tr('清除服务“MyService”的密钥？下次发送前需要重新填写。'), 'Xóa khóa của dịch vụ "MyService"? Lần gửi tới bạn sẽ cần nhập lại.')
        token_caption = "今日 Token：0\n本机 Codex 日志；输入含缓存，输出含推理。此数值不表示套餐额度。"
        self.assertIn("Token hôm nay: 0", tr(token_caption))
        self.assertIn("Số liệu này không đại diện cho hạn ngạch gói.", tr(token_caption))
        self.assertEqual(tr("请填写服务的 API 地址。"), "Vui lòng điền địa chỉ API của dịch vụ.")
        self.assertEqual(tr("你是白龙娘，是陪伴用户工作的桌面伙伴。用自然、简洁的中文回应。"), "Bạn là Bé Long, người bạn đồng hành cùng chủ nhân trong công việc bàn làm việc. Hãy trả lời bằng tiếng Việt tự nhiên, súc tích.")
        self.assertEqual(tr("至今"), "Hiện tại")
        self.assertEqual(tr("套餐或窗口变化"), "Thay đổi gói hoặc khung giờ")
        self.assertEqual(tr("剩余 64%"), "Còn lại 64%")
        self.assertEqual(tr("再观察 1 个百分点可估算总量"), "Quan sát thêm 1 điểm phần trăm để ước tính tổng lượng")
        self.assertEqual(tr("再观察 16 个百分点，才达对比门槛。"), "Quan sát thêm 16 điểm phần trăm mới đạt ngưỡng so sánh.")
        self.assertEqual(tr("已观察 4 / 20 个百分点"), "Đã quan sát 4 / 20 điểm phần trăm")
        self.assertEqual(tr("正在思考下一步"), "Đang suy nghĩ bước tiếp theo")
        self.assertEqual(tr("今日"), "Hôm nay")
        self.assertEqual(tr("服务端暂时异常，请稍后重试"), "Máy chủ tạm thời gặp sự cố, vui lòng thử lại sau")

    def test_en_chat_and_quota_ui(self):
        set_language(LANG_EN)
        self.assertEqual(tr("下次"), "Next")
        self.assertEqual(tr("额度 · 接口 06:06"), "Quota · API 06:06")
        self.assertEqual(tr("额度 · 接口 06:06 · 待刷新"), "Quota · API 06:06 · Pending refresh")
        self.assertEqual(tr("这里是与白龙的对话；Codex 进度可切换到状态页查看。"), "This is a chat with Bailong; Codex progress can be viewed on the status tab.")
        self.assertEqual(tr("Enter 发送，Shift+Enter 换行"), "Enter to send, Shift+Enter for newline")
        self.assertEqual(tr("重试上条"), "Retry last")
        self.assertEqual(tr("Codex 额度提醒"), "Codex Quota Reminder")
        self.assertEqual(tr("5小时额度仅剩 10%"), "5 hours quota only 10% remaining")
        self.assertEqual(tr("确认删除"), "Confirm Delete")
        self.assertEqual(tr('删除服务“MyService”及其已保存的密钥？聊天记录会保留。'), 'Delete service "MyService" and its saved key? Chat history will be kept.')
        token_caption = "今日 Token：0\n本机 Codex 日志；输入含缓存，输出含推理。此数值不表示套餐额度。"
        self.assertIn("Today's Tokens: 0", tr(token_caption))
        self.assertEqual(tr("请填写服务的 API 地址。"), "Please enter the service API URL.")

    def test_fallback_untranslated(self):
        set_language(LANG_VI)
        unknown = "Chuỗi chưa có trong từ điển 12345"
        self.assertEqual(tr(unknown), unknown)

if __name__ == '__main__':
    unittest.main()

/* License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
/* The screens' texts in Vietnamese; the English source is kept beside each for maintenance. */
(function () {
    "use strict";
    const MES = (window.MES = window.MES || {});
    const TEXTS = {
        scan_badge: "Quét thẻ nhân viên", // Scan your badge
        scan_coupon: "Mời quét phiếu", // Scan a ticket
        unknown_badge: "Thẻ {badge}: không có trong danh sách", // Badge {badge}: not in the list
        started: "{name} — Bắt đầu: {style} · {operation} · {qty}", // {name} — Started: …
        finished: "{name} — Hoàn thành: {operation} · {minutes} phút", // {name} — Finished: … min
        already: "Đã quét rồi", // Already scanned
        unknown_ticket: "Phiếu không xác định, đã lưu để kiểm tra", // Unknown ticket, saved for checking
        taken: "{name} đã quét phiếu này, đã lưu để kiểm tra", // Started by {name}, saved for checking
        badge_first: "Vui lòng quét thẻ trước", // Scan your badge first
        undone: "Đã hủy lần quét cuối", // Last scan undone
        nothing_to_undo: "Không có lần quét nào để hủy", // Nothing to undo
        repair_button: "Sửa hàng", // Repair
        repair_armed: "Sửa hàng: mời quét phiếu", // Repair: scan the ticket
        repair_cancelled: "Đã hủy sửa hàng", // Repair cancelled
        repair_started: "{name} — Sửa hàng: {style} · {operation}, đã lưu để kiểm tra", // {name} — Repair: …, saved for checking
        repair_finished: "{name} — Sửa xong: {operation} · {minutes} phút", // {name} — Repair finished: … min
        undo_button: "Hủy lần quét cuối", // Undo last scan
        not_set_up: "Máy chưa được cài đặt: quét mã cài đặt", // This terminal is not set up: scan its setup code
        set_up: "Đã cài đặt máy số {id}", // Terminal {id} set up
        wrong_server: "Mã này dùng cho máy chủ khác", // This code is for another server
        refused: "Máy chưa được cấp quyền ({code}): gọi tổ trưởng", // Terminal not authorised ({code}): call a supervisor
        invalid: "Mã không đọc được", // Unreadable code
        online: "Đã kết nối", // Connected
        offline: "Mất kết nối", // Offline
        unsent: "Chưa gửi: {count}", // Unsent: {count}
        last_sync: "Gửi lần cuối: {time}", // Last sent: {time}
        old_unsent: "Có lượt quét chưa gửi quá {hours} giờ: kiểm tra kết nối", // Scans unsent for over {hours} h: check the connection
    };

    MES.t = function (key, params) {
        const text = TEXTS[key] || key;
        return text.replace(/\{(\w+)\}/g, (match, name) =>
            params && params[name] !== undefined && params[name] !== null ? String(params[name]) : ""
        );
    };
})();

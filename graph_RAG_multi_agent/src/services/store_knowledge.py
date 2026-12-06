"""
store_knowledge.py
==================
Module quản lý tri thức nội bộ về:
1. Chính sách cửa hàng: Bảo hành, đổi trả, mua hàng, trả góp 0%, giờ mở cửa, địa chỉ liên hệ.
2. Cẩm nang chẩn đoán sự cố phần cứng & phần mềm: Bắt bệnh triệu chứng, mã lỗi BSOD, đèn Debug LED,
   và các lỗi thao tác phổ biến (cắm nhầm cáp, lỏng RAM, thiếu nguồn phụ, BIOS cũ).

Lưu ý: Module này được thiết kế theo cấu trúc mở, sẵn sàng tích hợp với Neo4j Vector Index
khi cơ sở tri thức trên đồ thị được nạp hoàn chỉnh.
"""

from typing import Dict, List, Any, Optional
import json
import re


# ===========================================================================
# 1. DỮ LIỆU CHÍNH SÁCH CỬA HÀNG (STORE POLICIES & FAQ)
# ===========================================================================

STORE_POLICIES: Dict[str, Any] = {
    "opening_hours": {
        "title": "Giờ mở cửa & Hệ thống Showroom AI Build",
        "keywords": ["giờ mở cửa", "mở cửa", "đóng cửa", "mấy giờ", "thời gian làm việc", "lịch làm việc", "chủ nhật", "địa chỉ", "chi nhánh", "showroom", "đậu xe", "gửi xe", "tết", "ngày lễ"],
        "content": (
            "**Thời gian làm việc của AI Build:**\n"
            "- **Thứ Hai đến Thứ Sáu:** 08:00 – 21:30 (Không nghỉ trưa)\n"
            "- **Thứ Bảy & Chủ Nhật:** 08:00 – 22:00\n"
            "- **Ngày Lễ:** 09:00 – 21:00\n"
            "**Hệ thống Showroom AI Build:**\n"
            "- **TP.HCM:** 123 Lê Lợi, P. Bến Thành, Q.1 (miễn phí gửi xe máy trước cửa & hỗ trợ 100% phí gửi ô tô hầm B2 Saigon Centre)\n"
            "- **Hà Nội:** 456 Xuân Thủy, P. Dịch Vọng Hậu, Q. Cầu Giấy (có bãi đỗ ô tô & xe máy miễn phí)\n"
            "- **Đà Nẵng:** 78 Nguyễn Văn Linh, P. Nam Dương, Q. Hải Châu (có chỗ đỗ ô tô & xe máy miễn phí)\n"
            "**Hotline:** 1900 1234 | **Website:** https://aibuild.ap.vn | **Email:** support@aibuild.ap.vn"
        )
    },
    "warranty_policy": {
        "title": "Chính sách Bảo hành",
        "keywords": ["bảo hành", "thời hạn bảo hành", "hư hỏng", "sửa chữa", "tem bảo hành", "bảo hành bao lâu"],
        "content": (
            "🛡️ **Chính sách bảo hành tiêu chuẩn:**\n"
            "- **Bảo hành 1 đổi 1:** Áp dụng trong vòng **30 ngày đầu tiên** nếu linh kiện phát sinh lỗi từ nhà sản xuất (giữ nguyên hộp và phụ kiện).\n"
            "- **Linh kiện mới 100%:** Được bảo hành chính hãng từ **24 đến 36 tháng** tùy loại:\n"
            "  + CPU, Mainboard, RAM, SSD: 36 tháng.\n"
            "  + VGA (Card màn hình): 36 tháng (bảo hành tiêu chuẩn nhà sản xuất).\n"
            "  + Nguồn (PSU): 36 đến 60 tháng (tùy chuẩn Bronze/Gold).\n"
            "  + Vỏ case, Fan, Tản nhiệt nước: 12 đến 24 tháng.\n"
            "- **Hỗ trợ trọn đời:** Miễn phí vệ sinh PC, tra keo tản nhiệt định kỳ và cài đặt phần mềm cơ bản trọn đời máy."
        )
    },
    "return_refund_policy": {
        "title": "Chính sách Đổi trả & Hoàn tiền",
        "keywords": ["đổi trả", "hoàn tiền", "trả hàng", "đổi máy", "đổi linh kiện", "không ưng ý"],
        "content": (
            "🔄 **Chính sách Đổi trả & Hoàn tiền:**\n"
            "- **Trong 7 ngày đầu:** Khách hàng được đổi sang linh kiện khác miễn phí (chỉ bù chênh lệch giá nếu chọn linh kiện cao hơn) nếu sản phẩm chưa qua sử dụng nhiều và còn nguyên vẹn 100% seal/hộp.\n"
            "- **Lỗi do nhà sản xuất trong 30 ngày:** Đổi mới ngay lập tức sản phẩm cùng model hoặc tương đương.\n"
            "- **Điều kiện từ chối đổi trả:** Sản phẩm bị biến dạng vật lý, cong chân socket, chập cháy do nguồn điện không ổn định, rách tem bảo hành hoặc dính chất lỏng."
        )
    },
    "installment_payment": {
        "title": "Chính sách Trả góp & Thanh toán",
        "keywords": ["trả góp", "lãi suất", "thẻ tín dụng", "trả trước", "thanh toán", "chuyển khoản", "quẹt thẻ", "mpos", "fe credit"],
        "content": (
            "💳 **Chính sách Trả góp & Thanh toán linh hoạt:**\n"
            "- **Trả góp 0% qua Thẻ tín dụng:** Hỗ trợ hơn 25 ngân hàng lớn qua cổng mPos (kỳ hạn 3, 6, 9, 12 tháng). Thủ tục duyệt online nhanh chóng trong 5 phút.\n"
            "- **Trả góp qua Công ty Tài chính (HD Saison / FE Credit / Home Credit):** Chỉ cần CCCD gắn chip, trả trước từ 10% - 30% giá trị đơn hàng, duyệt hồ sơ trong 15 phút.\n"
            "- **Hình thức thanh toán khác:** Tiền mặt, chuyển khoản ngân hàng (miễn phí), quét mã QR VietQR, quẹt thẻ POS tại cửa hàng."
        )
    },
    "shipping_delivery": {
        "title": "Chính sách Giao hàng & Lắp đặt",
        "keywords": ["giao hàng", "ship", "vận chuyển", "lắp đặt tại nhà", "nội thành", "toàn quốc"],
        "content": (
            "🚚 **Chính sách Giao hàng & Lắp đặt:**\n"
            "- **Nội thành:** Giao hàng hỏa tốc trong **2 giờ**; Miễn phí giao hàng và hỗ trợ kỹ thuật viên lắp đặt tận nhà cho dàn PC nguyên bộ.\n"
            "- **Toàn quốc:** Giao qua chuyển phát nhanh có bảo hiểm hàng hóa 100%, đóng thùng xốp chống sốc hai lớp an toàn, thời gian từ 1 - 3 ngày làm việc.\n"
            "- **Kiểm tra hàng:** Khách hàng được quyền đồng kiểm cùng bưu tá trước khi nhận hàng và thanh toán (COD)."
        )
    }
}


# ===========================================================================
# 2. CẨM NANG SỰ CỐ & CHẨN ĐOÁN (HARDWARE / SOFTWARE TROUBLESHOOTING)
# ===========================================================================

TROUBLESHOOTING_KNOWLEDGE: List[Dict[str, Any]] = [
    {
        "id": "ERR_SCREEN_STRIPES_ARTIFACT",
        "symptom": "Màn hình bị sọc dọc/ngang, nhấp nháy, chảy mực, ám màu hoặc rác hình (Artifact)",
        "keywords": [
            "bị sọc", "sọc màn", "sọc dọc", "sọc ngang", "sọc nhiều", "màn hình bị sọc",
            "chảy mực", "nứt màn", "nhấp nháy", "chớp tắt", "rác hình", "artifact",
            "ám màu", "chết điểm", "hở sáng", "lỗi màn hình", "màn hình bị lỗi"
        ],
        "causes": [
            "**Hỏng tấm nền (Panel LCD/IPS/OLED) hoặc đứt cáp tín hiệu COF bên trong màn hình** (thường gặp sau va đập nhẹ, tì đè, ẩm hoặc linh kiện lão hóa — chiếm ~70% trường hợp sọc dọc/ngang cố định).",
            "**Dây cáp xuất hình (HDMI / DisplayPort / eDP) bị lỏng, gãy ngầm hoặc nhiễu tín hiệu** khiến màn hình xuất hiện sọc nhiễu, chớp tắt.",
            "**Lỗi chip đồ họa (GPU) hoặc VRAM card màn hình bị quá nhiệt / xuống cấp** (thường gây sọc kèm rác hình caro, nhòe màu khi vào game hoặc tải nặng).",
            "**Xung đột Driver card đồ họa hoặc thiết lập tần số quét (Hz) vượt ngưỡng hỗ trợ** của cáp/màn hình."
        ],
        "diagnostic_steps": [
            "1. **Kiểm tra nhanh tách lỗi Màn hình vs Card đồ họa (Quan trọng nhất):**\n   - **Thử chụp ảnh màn hình (PrintScreen / Windows + Shift + S)** rồi gửi sang điện thoại xem. Nếu ảnh chụp **KHÔNG có sọc** → 100% do phần cứng màn hình hoặc dây cáp. Nếu ảnh chụp **CÓ sọc/rác hình** → lỗi từ GPU hoặc Driver.\n   - **Thử vào màn hình BIOS lúc mới bật máy** (nhấn `Del` hoặc `F2`): Nếu ngay trong BIOS vẫn bị sọc thì chắc chắn là lỗi phần cứng (panel/cáp/GPU), không phải lỗi Windows.",
            "2. **Kiểm tra lại dây cáp & cổng kết nối:** Tháo và cắm chặt lại 2 đầu dây HDMI/DisplayPort, hoặc đổi sang một sợi cáp khác / cổng xuất hình khác trên GPU. Với màn hình tần số quét cao (144Hz/165Hz), thử hạ xuống 60Hz trong *Display Settings* xem sọc có giảm không.",
            "3. **Cài lại sạch Driver GPU:** Dùng phần mềm **DDU (Display Driver Uninstaller)** gỡ sạch driver cũ trong Safe Mode rồi cài lại bản mới nhất từ NVIDIA/AMD/Intel.",
            "4. **Hướng xử lý tại AI Build:** Nếu đã đổi cáp và test sang màn hình/máy khác mà màn hình vẫn bị sọc cố định → tấm nền LCD đã bị lỗi phần cứng. Bạn có thể mang qua kỹ thuật viên AI Build kiểm tra miễn phí, bảo hành hãng (nếu còn hạn) hoặc tham khảo đổi màn hình mới chính hãng nhé!"
        ],
        "severity": "High"
    },
    {
        "id": "ERR_NO_DISPLAY_CABLE",
        "symptom": "Màn hình đen, không lên hình, báo No Signal dù quạt PC vẫn quay",
        "keywords": ["không lên hình", "màn hình đen", "màn đen", "no signal", "không lên màn", "bật máy không lên"],
        "causes": [
            "Cắm nhầm dây cáp xuất hình (HDMI / DisplayPort) vào cổng trên Mainboard thay vì cổng nằm ngang của Card màn hình rời (GPU).",
            "Dây cáp tín hiệu HDMI/DP bị lỏng, đứt ngầm hoặc cắm chưa chặt vào màn hình/card.",
            "Nguồn phụ PCIe 8-pin / 12VHPWR cấp cho GPU chưa được cắm hoặc cắm lỏng."
        ],
        "diagnostic_steps": [
            "1. **Kiểm tra vị trí cắm dây:** Quan sát phía sau thùng máy, đảm bảo dây HDMI/DP đang cắm vào các cổng **nằm ngang ở cụm card màn hình rời**, tuyệt đối không cắm vào cổng dọc trên cụm cổng Mainboard (vì phần lớn CPU hiện đại không có iGPU).",
            "2. **Kiểm tra nguồn phụ GPU:** Mở nắp hông case, kiểm tra đèn LED trên card màn hình có sáng không và dây cấp nguồn PCIe 6+2 pin đã cắm chặt chưa.",
            "3. **Thử cổng và cáp khác:** Đổi sang dây cáp HDMI/DP khác hoặc cắm sang cổng DP/HDMI khác trên card."
        ],
        "severity": "High"
    },
    {
        "id": "ERR_RAM_LOOSE",
        "symptom": "Máy bật quạt quay vài giây rồi tự tắt và khởi động lại liên tục (Boot Loop), hoặc đèn Debug LED DRAM sáng",
        "keywords": ["boot loop", "tự tắt", "khởi động lại liên tục", "đèn dram", "ram", "không nhận ram", "quạt quay rồi tắt"],
        "causes": [
            "Chân tiếp xúc RAM bị lỏng hoặc bụi bẩn sau quá trình vận chuyển.",
            "Cắm sai khe ưu tiên: Mainboard 4 khe cần cắm cặp khe 2 và 4 (tính từ CPU sang) để kích hoạt Dual Channel.",
            "Bật XMP/EXPO ở mức bus quá cao mà CPU IMC không kéo nổi."
        ],
        "diagnostic_steps": [
            "1. **Vệ sinh và cắm lại RAM:** Tắt nguồn, rút dây điện. Tháo các thanh RAM, dùng gôm (tẩy) hoặc khăn mềm lau sạch chân mạ vàng của RAM.",
            "2. **Cắm đúng khe ưu tiên:** Cắm chặt lại RAM vào khe số **2 và 4** cho tới khi nghe 2 tiếng 'tách' rõ ràng ở 2 đầu lẫy.",
            "3. **Kiểm tra từng thanh (Isolation):** Nếu có 2 thanh RAM, hãy thử cắm duy nhất 1 thanh vào khe số 2 để test thử xem có thanh nào bị lỗi không.",
            "4. **Clear CMOS:** Tháo pin cúc áo CMOS trên mainboard khoảng 5 phút rồi gắn lại để đưa BIOS về thiết lập mặc định (nếu trước đó có bật XMP/EXPO)."
        ],
        "severity": "Medium"
    },
    {
        "id": "ERR_BIOS_OUTDATED",
        "symptom": "Máy không POST được, đèn Debug LED CPU sáng đỏ liên tục, không nhận chip đời mới",
        "keywords": ["đèn cpu", "led cpu", "bios", "không nhận chip", "ryzen 5000", "ryzen 9000", "gen 14", "không post"],
        "causes": [
            "Mainboard xuất xưởng với phiên bản BIOS cũ trước khi dòng CPU đó ra mắt (ví dụ Main B450 chạy Ryzen 5000, hoặc Main B650 chạy Ryzen 9000).",
            "Chân socket CPU bị cong (đối với socket LGA của Intel hoặc AM5 của AMD)."
        ],
        "diagnostic_steps": [
            "1. **Kiểm tra tính năng BIOS Flashback:** Kiểm tra xem phía sau Mainboard có nút 'BIOS Flashback' / 'Q-Flash Plus' hay không.",
            "2. **Cập nhật BIOS không cần CPU:** Tải bản BIOS mới nhất từ trang chủ hãng mainboard vào USB (định dạng FAT32), đổi tên file theo hướng dẫn và cắm vào cổng USB Flashback để cập nhật.",
            "3. **Liên hệ cửa hàng:** Nếu mainboard không có nút BIOS Flashback, hãy mang máy hoặc mainboard đến cửa hàng để được kỹ thuật viên hỗ trợ dùng CPU mồi update BIOS miễn phí."
        ],
        "severity": "High"
    },
    {
        "id": "ERR_BSOD_CRASH",
        "symptom": "Màn hình xanh BSOD khi chơi game hoặc render nặng (VIDEO_TDR_FAILURE, DPC_WATCHDOG_VIOLATION)",
        "keywords": ["màn hình xanh", "bsod", "dump", "video_tdr_failure", "dpc_watchdog", "văng game", "crash"],
        "causes": [
            "Xung đột driver card đồ họa NVIDIA / AMD hoặc driver bị lỗi sau bản cập nhật Windows.",
            "Nguồn PSU bị sụt áp tức thời khi GPU spike điện trong game nặng.",
            "Nhiệt độ CPU hoặc GPU vượt ngưỡng an toàn (Thermal Throttling / Overheating)."
        ],
        "diagnostic_steps": [
            "1. **Cài lại Driver GPU sạch bằng DDU:** Tải phần mềm DDU (Display Driver Uninstaller), khởi động vào Safe Mode để gỡ sạch driver cũ, sau đó cài lại bản Driver Game Ready mới nhất từ trang chủ NVIDIA/AMD.",
            "2. **Theo dõi nhiệt độ:** Dùng phần mềm HWMonitor hoặc MSI Afterburner theo dõi nhiệt độ lúc chơi game (nếu CPU > 95°C hoặc GPU > 90°C thì cần kiểm tra tản nhiệt và keo tản nhiệt).",
            "3. **Tắt XMP tạm thời:** Vào BIOS tắt XMP/DOCP để RAM chạy bus mặc định và kiểm tra xem còn bị crash hay không."
        ],
        "severity": "Medium"
    },
    {
        "id": "ERR_OVERHEATING_SHUTDOWN",
        "symptom": "Máy đang dùng tự tắt ngúm, bật lại phải chờ một lúc mới lên, quạt tản rú rất to",
        "keywords": ["nóng", "quá nhiệt", "tự tắt", "sập nguồn khi chơi", "nhiệt độ cao", "rú quạt", "keo tản nhiệt", "nilon tản"],
        "causes": [
            "Quên bóc miếng dán nilon trong suốt ở đáy cụm tản nhiệt trước khi gắn lên CPU (lỗi rất phổ biến khi tự lắp máy).",
            "Khô keo tản nhiệt hoặc cụm tản nhiệt bắt ốc không đều làm kênh mặt tiếp xúc.",
            "Bơm tản nhiệt nước (AIO Pump) bị hỏng hoặc chưa cắm dây cấp nguồn PUMP_FAN."
        ],
        "diagnostic_steps": [
            "1. **Kiểm tra mặt tiếp xúc tản nhiệt:** Tháo tản nhiệt CPU ra và kiểm tra xem có còn miếng nilon bảo vệ màu xanh/trong suốt dưới đáy đồng hay không.",
            "2. **Tra lại keo tản nhiệt:** Lau sạch keo cũ bằng cồn 90 độ, tra một lượng keo mới bằng hạt đậu vào giữa bề mặt CPU và siết ốc đối xứng hình chữ X.",
            "3. **Kiểm tra dây bơm AIO:** Đảm bảo dây cắm bơm tản nhiệt nước được cắm vào chân AIO_PUMP / PUMP_FAN trên mainboard và được đặt ở mức 100% tốc độ trong BIOS."
        ],
        "severity": "High"
    },
    {
        "id": "ERR_NO_POWER_BUTTON",
        "symptom": "Bấm nút nguồn thùng máy nhưng hoàn toàn không có phản ứng, quạt không quay, đèn không sáng",
        "keywords": ["bấm nút nguồn", "không có phản ứng", "quạt không quay", "đèn không sáng", "kích nguồn", "bật nút nguồn", "không vào điện", "mất nguồn hoàn toàn", "bấm nguồn không lên"],
        "causes": [
            "Công tắc I/O phía sau bộ nguồn (PSU) đang ở vị trí 'O' (Tắt) hoặc phích cắm điện bị lỏng/chưa có điện.",
            "Dây cáp Front Panel (chân cắm POWER SW) nối từ nút nguồn case vào bo mạch chủ bị cắm lỏng, rơi ra hoặc cắm sai chân Header.",
            "Dây nguồn chính 24-pin Mainboard hoặc 8-pin CPU từ PSU chưa được cắm chặt khít ngàm tiếp xúc."
        ],
        "diagnostic_steps": [
            "1. **Kiểm tra công tắc nguồn và ổ điện:** Quan sát phía sau bộ nguồn PSU, đảm bảo công tắc rocker I/O đang bật ở nấc **'I'** (On). Kiểm tra lại phích cắm điện hoặc thử ổ cắm khác.",
            "2. **Kiểm tra giắc Front Panel (POWER SW):** Mở nắp hông case, quan sát cụm chân cắm JFP1 ở góc dưới bên phải bo mạch chủ. Đảm bảo đầu cắm **POWER SW** đã cắm chặt đúng vị trí.",
            "3. **Thử kích nguồn bằng tuốc-nơ-vít:** Rút dây POWER SW ra, dùng đầu tuốc-nơ-vít kim loại chạm nhẹ nối 2 chân POWER SW trên bo mạch chủ. Nếu máy khởi động quạt quay, chứng tỏ nút bấm hoặc dây case bị hỏng.",
            "4. **Kiểm tra dây nguồn 24-pin và 8-pin CPU:** Đảm bảo giắc 24-pin bo mạch chủ và giắc 8-pin cấp nguồn CPU đã cắm chặt hoàn toàn, khớp lẫy nhựa an toàn."
        ],
        "severity": "High"
    },
    {
        "id": "ERR_RAM_XMP_FAIL",
        "symptom": "Sau khi bật XMP/EXPO trong BIOS thì máy không vào được Win, tự restart 3 lần rồi báo lỗi ép xung thất bại (Overclocking Failed)",
        "keywords": ["bật xmp", "xmp", "expo", "báo lỗi ép xung", "ép xung thất bại", "overclocking failed", "restart 3 lần", "không vào được bios sau khi bật xmp", "lỗi xmp"],
        "causes": [
            "Bộ điều khiển bộ nhớ tích hợp trên CPU (IMC) không chạy ổn định ở mức bus XMP cao định danh.",
            "Cắm RAM sai khe ưu tiên: Bo mạch chủ 4 khe cần cắm cặp khe số 2 và 4 (tính từ CPU sang) để tín hiệu tối ưu nhất.",
            "Phiên bản BIOS của bo mạch chủ quá cũ, bảng AGESA/Microcode chưa tối ưu tương thích chip nhớ RAM."
        ],
        "diagnostic_steps": [
            "1. **Cắm đúng khe ưu tiên:** Đảm bảo 2 thanh RAM đang cắm ở khe **DIMM 2 và DIMM 4** (khe A2 và B2). Tuyệt đối không cắm khe 1 và 3 khi chỉ dùng 2 thanh.",
            "2. **Hạ mức xung bus RAM:** Vào lại BIOS, thay vì chọn Profile XMP cao nhất, hãy hạ bus xuống 1 nấc (ví dụ từ 6000MHz xuống 5600MHz hoặc 3600MHz xuống 3200MHz) hoặc chọn Profile XMP 2.",
            "3. **Cập nhật BIOS bo mạch chủ:** Tải và cập nhật phiên bản BIOS mới nhất từ trang chủ hãng sản xuất (MSI, Asus, Gigabyte, ASRock) để bổ sung vi mã tương thích RAM.",
            "4. **Clear CMOS nếu bị treo màn hình:** Rút dây nguồn, tháo pin cúc áo CR2032 trên mainboard khoảng 5 phút rồi gắn lại để đưa BIOS về mặc định an toàn."
        ],
        "severity": "Medium"
    },
    {
        "id": "ERR_BEEP_VGA",
        "symptom": "Máy khởi động kêu 1 tiếng bíp dài 2 tiếng bíp ngắn, đèn Debug LED VGA sáng đỏ và không xuất hình",
        "keywords": ["1 bíp dài 2 bíp ngắn", "1 dài 2 ngắn", "tiếng bíp vga", "đèn vga", "debug led vga", "còi bíp dài ngắn", "beep vga", "1 beep dài 2 beep ngắn"],
        "causes": [
            "Bo mạch chủ không nhận diện được card màn hình (GPU) do chân cắm PCIe bị lỏng hoặc bám bụi sau khi di chuyển máy.",
            "Giắc cấp nguồn phụ PCIe 8-pin / 12VHPWR cắm vào card màn hình bị lỏng hoặc cắm thiếu đầu dây.",
            "Màn hình chưa bật nguồn hoặc cáp tín hiệu HDMI/DisplayPort cắm lỏng, đứt ngầm."
        ],
        "diagnostic_steps": [
            "1. **Cắm lại Card màn hình:** Tắt máy, rút nguồn điện. Tháo ốc cố định card vào case, mở chốt PCIe, nhấc card ra lau sạch chân tiếp xúc mạ vàng bằng khăn mềm hoặc gôm tẩy, sau đó cắm chặt lại vào khe PCIe x16 trên cùng cho tới khi chốt khóa đóng lại.",
            "2. **Kiểm tra dây nguồn phụ GPU:** Đảm bảo các đầu cấp nguồn phụ 6+2 pin PCIe từ nguồn đã cắm khít chặt vào card màn hình, đèn báo nguồn phụ trên card (nếu có) chuyển sang màu trắng/xanh.",
            "3. **Kiểm tra cáp màn hình:** Đảm bảo cáp DisplayPort/HDMI đang cắm chặt vào cổng nằm ngang của card rời và màn hình đã được cắm điện, bật nguồn."
        ],
        "severity": "High"
    },
    {
        "id": "ERR_THERMAL_THROTTLING_FPS",
        "symptom": "Chơi game được khoảng 10-15 phút thì FPS tụt thảm hại, giật lag dữ dội dù lúc mới vào game rất mượt",
        "keywords": ["tụt fps sau", "chơi một lúc thì giật", "tụt fps", "drop fps", "giật lag sau", "nóng tụt fps", "thermal throttling", "nghẽn nhiệt", "fps tụt"],
        "causes": [
            "CPU hoặc GPU bị quá nhiệt (Thermal Throttling): Khi nhiệt độ chạm ngưỡng 95°C - 100°C, phần cứng tự động hạ xung nhịp để chống cháy nổ.",
            "Keo tản nhiệt bị khô hoặc lắp tản nhiệt bị kênh / quên bóc seal nilon bảo vệ đế tản nhiệt.",
            "Quạt tản nhiệt hoặc máy bơm tản nước AIO bị hỏng, quạt case bí gió không hút được gió mát vào thùng máy."
        ],
        "diagnostic_steps": [
            "1. **Theo dõi nhiệt độ bằng phần mềm:** Tải HWMonitor hoặc bật OSD MSI Afterburner khi chơi game. Nếu CPU > 90°C hoặc GPU > 85°C (Hotspot > 100°C) khi bắt đầu giật lag thì chắc chắn hệ thống bị quá nhiệt.",
            "2. **Kiểm tra quạt và bơm tản nhiệt:** Mở nắp hông case khi chơi game, quan sát quạt tản CPU có quay đều không, sờ 2 ống tản nhiệt nước AIO xem có 1 ống nóng 1 ống ấm và cảm nhận độ rung nhẹ của bơm.",
            "3. **Tra lại keo tản nhiệt:** Tháo tản nhiệt CPU ra, lau sạch keo cũ bằng cồn 90 độ, kiểm tra xem còn miếng seal nilon trong suốt dưới đáy tản hay không, tra keo mới rồi siết ốc đều tay hình chữ X.",
            "4. **Cải thiện luồng gió case (Airflow):** Đảm bảo thùng máy có quạt hút gió mát ở mặt trước và quạt thổi khí nóng ra ở phía sau/nóc case."
        ],
        "severity": "High"
    }
]


# ===========================================================================
# 3. STORE POLICY HYBRID RAG RETRIEVER (SINGLE SOURCE OF TRUTH)
# ===========================================================================

_CACHED_POLICY_CHUNKS: Optional[List[Dict[str, Any]]] = None


def _tokenize_vi(text: str) -> List[str]:
    """Tách từ nhẹ không dấu/có dấu cho TF-IDF + keyword matching tiếng Việt."""
    cleaned = re.sub(r"[^\w\s]", " ", (text or "").lower())
    return [t for t in cleaned.split() if len(t) >= 2]


def _load_policy_kb_chunks() -> List[Dict[str, Any]]:
    """
    Nạp và cắt chunk theo từng mục (## / ###) từ tài liệu chính thức:
    KLTN_final/Data/KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md
    """
    global _CACHED_POLICY_CHUNKS
    if _CACHED_POLICY_CHUNKS is not None:
        return _CACHED_POLICY_CHUNKS

    from pathlib import Path
    chunks: List[Dict[str, Any]] = []
    # Tìm file KB ở repo gốc
    here = Path(__file__).resolve()
    candidates = [
        here.parents[3] / "KLTN_final" / "Data" / "KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md",
        here.parents[2] / "Data" / "KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md",
        Path(r"d:\KLTN\KLTN_final\Data\KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md"),
    ]
    kb_path = next((p for p in candidates if p.exists()), None)

    if kb_path:
        try:
            raw = kb_path.read_text(encoding="utf-8")
            # Tách theo đề mục cấp 2 hoặc cấp 3 để mỗi chunk trọn ý và không cắt ngang bảng/mục
            raw_sections = re.split(r"\n(?=##\s+|###\s+)", raw)
            current_h2 = ""
            for idx, sec in enumerate(raw_sections):
                s = sec.strip()
                if len(s) < 40 or s.startswith("## MỤC LỤC"):
                    continue
                first_line = s.splitlines()[0].strip()
                if first_line.startswith("## "):
                    current_h2 = first_line.lstrip("# ").strip()
                    # Nếu mục ## chỉ là tiêu đề ngắn trước ### thì bỏ qua để tránh chunk rỗng
                    if len(s) < 90:
                        continue
                title = first_line.lstrip("# ").strip()
                full_title = f"{current_h2} > {title}" if current_h2 and title != current_h2 else title
                chunks.append({
                    "id": f"kb_sec_{idx}",
                    "title": full_title,
                    "content": s,
                    "tokens": set(_tokenize_vi(full_title + " " + s)),
                    "lower": (full_title + "\n" + s).lower(),
                })
        except Exception as e:
            print(f"[StoreKnowledgeRAG] Lỗi nạp KB chính sách: {e}")

    # Bổ sung fallback từ STORE_POLICIES nếu không tìm thấy file markdown
    if not chunks:
        for key, pol in STORE_POLICIES.items():
            txt = f"{pol['title']}\n{pol['content']}"
            chunks.append({
                "id": f"fallback_{key}",
                "title": pol["title"],
                "content": pol["content"],
                "tokens": set(_tokenize_vi(txt)),
                "lower": txt.lower(),
            })

    _CACHED_POLICY_CHUNKS = chunks
    return chunks


def retrieve_store_policy_chunks(query: str, top_k: int = 4) -> List[Dict[str, Any]]:
    """
    Truy xuất Top-K đoạn tri thức chính sách cửa hàng liên quan nhất bằng Hybrid Scoring:
    - Exact bigram / domain phrase boost (chính xác cao với tiếng Việt)
    - IDF-weighted token overlap
    - Title match bonus
    """
    import math
    chunks = _load_policy_kb_chunks()
    if not chunks:
        return []

    q_low = (query or "").lower().strip()
    q_tokens = _tokenize_vi(q_low)
    q_token_set = set(q_tokens)
    q_bigrams = {f"{q_tokens[i]} {q_tokens[i+1]}" for i in range(len(q_tokens) - 1)}

    # Tính IDF đơn giản trên tập chunks
    n_docs = len(chunks)
    df: Dict[str, int] = {}
    for ch in chunks:
        for t in ch["tokens"]:
            df[t] = df.get(t, 0) + 1

    # Ánh xạ nhóm chủ đề để boost chính xác
    topic_boosts = [
        (["địa chỉ", "chi nhánh", "showroom", "ở đâu", "hà nội", "đà nẵng", "hồ chí minh", "tp.hcm", "lê lợi", "xuân thủy", "gửi xe", "đậu xe", "bãi xe", "ô tô", "xe máy"], "showroom"),
        (["giờ mở cửa", "mở cửa", "đóng cửa", "mấy giờ", "chủ nhật", "thứ 7", "ngày lễ", "tết", "làm việc"], "khung giờ"),
        (["hotline", "tổng đài", "số điện thoại", "sđt", "email", "liên hệ", "website", "fanpage", "zalo", "mã số thuế", "tên công ty", "tên shop"], "hotline"),
        (["bảo hành", "1 đổi 1", "đổi trả", "hoàn tiền", "khấu hao", "mượn máy", "zero-downtime", "từ chối bảo hành", "sla"], "bảo hành"),
        (["thanh toán", "trả góp", "lãi suất", "thẻ tín dụng", "cccd", "vietqr", "sepay", "cod", "momo", "vnpay", "quẹt thẻ"], "thanh toán"),
        (["giao hàng", "vận chuyển", "ship", "freeship", "hỏa tốc", "đồng kiểm", "tỉnh", "toàn quốc"], "giao hàng"),
        (["điểm thưởng", "tích điểm", "loyalty", "voucher", "vòng quay", "50 điểm", "1 điểm"], "tích điểm"),
        (["vệ sinh", "tra keo", "lắp ráp", "build pc", "thu cũ", "đổi mới", "trade-in", "stress test", "bios"], "dịch vụ"),
    ]

    active_boost_terms: List[str] = []
    for triggers, target_hint in topic_boosts:
        if any(tr in q_low for tr in triggers):
            active_boost_terms.append(target_hint)

    scored = []
    for ch in chunks:
        score = 0.0
        # 1. IDF-weighted unigram overlap
        for t in q_token_set:
            if t in ch["tokens"]:
                idf = math.log((n_docs + 1) / (df.get(t, 1) + 1)) + 1.0
                score += idf
        # 2. Bigram exact match (rất quan trọng với cụm từ tiếng Việt như "đậu xe", "đổi trả", "hà nội", "mượn máy")
        for bg in q_bigrams:
            if bg in ch["lower"]:
                score += 3.5
        # 3. Title match bonus
        title_low = ch["title"].lower()
        for t in q_token_set:
            if t in title_low:
                score += 1.5
        for hint in active_boost_terms:
            if hint in title_low or hint in ch["lower"]:
                score += 3.0

        if score > 0:
            scored.append((score, ch))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:top_k]]


def search_store_policy(query: str) -> Optional[Dict[str, Any]]:
    """Tra cứu chính sách cửa hàng ưu tiên RAG từ Knowledge Base chính thức, fallback từ khóa."""
    rag_hits = retrieve_store_policy_chunks(query, top_k=2)
    if rag_hits:
        return {
            "title": rag_hits[0]["title"],
            "content": "\n\n".join(h["content"] for h in rag_hits),
        }

    query_lower = query.lower()
    best_match = None
    max_score = 0

    for key, policy in STORE_POLICIES.items():
        score = sum(1 for kw in policy["keywords"] if kw in query_lower)
        if score > max_score:
            max_score = score
            best_match = policy

    return best_match if max_score > 0 else None


def diagnose_hardware_symptom(query: str) -> Optional[Dict[str, Any]]:
    """Chẩn đoán sự cố phần cứng/phần mềm dựa trên triệu chứng hoặc mã lỗi."""
    query_lower = query.lower()
    best_match = None
    max_score = 0

    for item in TROUBLESHOOTING_KNOWLEDGE:
        score = sum(1 for kw in item["keywords"] if kw in query_lower)
        # Thưởng điểm nếu query chứa chính xác ID lỗi (như VIDEO_TDR_FAILURE)
        if item["id"].lower() in query_lower:
            score += 5
        if score > max_score:
            max_score = score
            best_match = item

    return best_match if max_score > 0 else None


def classify_user_intent(query: str) -> str:
    """
    Phân loại ý định khách hàng (Triage Router):
    - 'store_policy': Hỏi giờ mở cửa, địa chỉ, bảo hành, đổi trả, trả góp, vận chuyển.
    - 'troubleshoot': Báo lỗi, sự cố, màn đen, sập nguồn, không lên hình, dump xanh, quạt quay tắt.
    - 'greeting': Chào hỏi, cảm ơn, hỏi năng lực của bot ("chào bạn", "hello", "bạn làm được gì").
    - 'component_comparison': So sánh 2 linh kiện ("so sánh RTX 4060 và RX 7600", "nên chọn i5 hay Ryzen 5").
    - 'upgrade_consultation': Nâng cấp 1-2 linh kiện lẻ ("nâng cấp card", "thay RAM", "muốn lên VGA 8 triệu").
    - 'basic_compatibility': Kiểm tra tương thích trực tiếp linh kiện (CPU này lắp main kia được không).
    - 'component_inquiry': Tra cứu thông số, giá, đánh giá 1 linh kiện cụ thể ("RTX 4060 giá bao nhiêu", "thông số i5 13400F").
    - 'deep_consultation': Tư vấn ráp trọn bộ dàn PC mới hoàn chỉnh theo ngân sách và nhu cầu.
    """
    query_lower = query.lower().strip()

    # 0.1. Kiểm tra yêu cầu gửi mail báo giá cấu hình (Email Quote)
    has_email_addr = bool(re.search(r'[\w\.-]+@[\w\.-]+\.\w+', query_lower))
    email_keywords = [
        "gửi mail", "gửi email", "báo giá qua mail", "báo giá qua email",
        "báo giá vào email", "báo giá vào mail", "vào email", "vào mail",
        "qua email", "qua mail", "tới email", "tới mail", "send mail", "send email",
        "mail cho tôi", "email cho tôi", "gửi báo giá", "gửi cấu hình"
    ]
    if (any(kw in query_lower for kw in email_keywords) and ("mail" in query_lower or "email" in query_lower or has_email_addr)) or (has_email_addr and ("gửi" in query_lower or "báo giá" in query_lower)):
        return "email_quote"

    # 0. Kiểm tra chủ đề phi công nghệ / ngoài phạm vi (Out-of-Scope Guardrail)
    out_of_scope_keywords = [
        "du lịch", "đi chơi", "vé máy bay", "khách sạn", "resort", "nghỉ dưỡng",
        "thời trang", "quần áo", "váy", "giày dép", "túi xách", "son môi", "mỹ phẩm",
        "ẩm thực", "nấu ăn", "món ăn", "quán ăn", "nhà hàng", "công thức nấu", "bún chả", "bún", "phở", "quán", "quán ngon", "ăn uống", "đồ ăn", "thức ăn", "uống gì", "ăn gì", "cafe", "cà phê", "trà sữa",
        "xe máy", "ô tô", "mua xe", "xe đạp", "xe hơi", "bằng lái",
        "bất động sản", "nhà đất", "tình yêu", "hẹn hò", "tâm sự", "thú cưng", "chó mèo", "thời tiết",
        # Các sản phẩm máy chủ chuyên dụng và Apple/Điện thoại ngoài hệ sinh thái TechShop
        "ram ecc", "ecc registered", "ram server", "xeon", "máy chủ", "server", "pin macbook", "sạc macbook", "iphone", "ipad", "điện thoại", "smartphone"
    ]
    tech_keywords = [
        "pc", "máy tính", "laptop", "cpu", "gpu", "vga", "card", "ram", "ssd",
        "hdd", "mainboard", "bo mạch", "psu", "nguồn", "cooler", "tản nhiệt",
        "case", "vỏ máy", "linh kiện", "màn hình", "monitor", "hardware", "phần cứng",
        "bàn phím", "bàn phím cơ", "phím cơ", "keyboard", "keycap",
        "chuột", "mouse", "lót chuột", "mousepad", "pad chuột",
        "tai nghe", "headset", "headphone", "earphone", "loa", "speaker", "soundbar", "audio",
        "webcam", "micro", "mic",
        "router", "wifi", "bộ phát wifi", "cục phát wifi", "mesh", "switch", "dây mạng", "usb wifi", "card wifi",
        "thẻ nhớ", "usb", "ổ cứng di động", "box ssd", "hub", "hub usb", "dock",
        "keo tản nhiệt", "fan case", "quạt case", "arm màn hình", "giá treo", "ghế gaming", "bàn gaming",
        "phần mềm", "windows", "office", "bản quyền", "antivirus", "diệt virus", "phụ kiện"
    ]
    # 0.5. Kiểm tra chính sách & thông tin cửa hàng AI Build TRƯỚC out_of_scope
    # (để các câu như "shop có chỗ đậu xe ô tô / gửi xe máy không?" không bị chặn nhầm bởi từ khóa "ô tô"/"xe máy"!)
    policy_keywords = [
        "bảo hành", "1 đổi 1", "đổi trả", "trả góp", "giờ mở cửa", "mở cửa mấy giờ", "mấy giờ mở cửa",
        "đóng cửa", "mấy giờ đóng cửa", "địa chỉ shop", "địa chỉ cửa hàng", "showroom", "chi nhánh",
        "chỗ đậu xe", "bãi đậu xe", "bãi gửi xe", "gửi xe", "đậu xe",
        "thanh toán thế nào", "hình thức thanh toán", "phương thức thanh toán", "vietqr", "sepay",
        "giao hàng", "freeship", "miễn phí ship", "vận chuyển", "đồng kiểm", "hoàn tiền", "chính sách",
        "tích điểm", "điểm thưởng", "vòng quay", "kho voucher", "mượn máy", "zero-downtime",
        "vệ sinh máy", "vệ sinh pc", "tra keo miễn phí", "thu cũ đổi mới", "trade-in",
        "hotline", "tổng đài", "số điện thoại shop", "email hỗ trợ", "liên hệ shop", "liên hệ cửa hàng",
        "tên cửa hàng", "tên shop", "website của shop", "ai build ở đâu", "cửa hàng ở đâu", "shop ở đâu",
        "mã số thuế", "tết có mở cửa", "ngày lễ có mở cửa", "chủ nhật có mở cửa",
    ]
    if any(kw in query_lower for kw in policy_keywords):
        return "store_policy"

    # Ngoại lệ: Nếu câu hỏi về RAM ECC / Server hoặc Macbook mà không phải hỏi PC/Laptop AI Build -> coi là out_of_scope
    server_mac_phone_kw = ["ram ecc", "ecc registered", "ram server", "xeon", "máy chủ", "server", "pin macbook", "sạc macbook", "iphone", "ipad", "điện thoại", "smartphone"]
    if any(re.search(r"\b" + re.escape(sk) + r"\b", query_lower) for sk in server_mac_phone_kw):
        return "out_of_scope"

    has_tech_kw = any(tk in query_lower for tk in tech_keywords)
    if any(re.search(r"\b" + re.escape(ok) + r"\b", query_lower) for ok in out_of_scope_keywords) and not has_tech_kw:
        return "out_of_scope"

    # 2. Kiểm tra sự cố / Bắt bệnh phần cứng & phần mềm (Troubleshooting)
    troubleshoot_keywords = [
        "không lên hình", "màn hình đen", "màn đen", "không lên màn", "bật không lên",
        "tự tắt", "sập nguồn", "khởi động lại", "boot loop", "màn hình xanh",
        "bsod", "dump", "đèn đỏ", "đèn dram", "đèn cpu", "đèn vga",
        "quạt quay rồi tắt", "quạt rú", "quá nhiệt", "nóng quá", "không nhận ram", "bị lỗi", "sự cố",
        "không có phản ứng", "quạt không quay", "đèn không sáng", "bấm nút nguồn", "kích nguồn", "bật nút nguồn", "không vào điện",
        "báo lỗi ép xung", "ép xung thất bại", "overclocking failed", "bật xmp", "lỗi xmp", "restart 3 lần",
        "tiếng bíp", "tiếng beep", "bíp bíp", "1 bíp", "1 dài 2 ngắn", "tiếng còi",
        "tụt fps", "drop fps", "giật lag", "nóng tụt fps", "thermal throttling", "nghẽn nhiệt",
        # Triệu chứng màn hình, phần cứng hỏng hóc & câu hỏi chẩn đoán tự nhiên
        "bị sọc", "sọc màn", "sọc dọc", "sọc ngang", "sọc nhiều", "chảy mực", "nứt màn",
        "nhấp nháy", "chớp tắt", "rác hình", "artifact", "ám màu", "chết điểm", "hở sáng",
        "lỗi màn hình", "màn hình bị", "bị đơ", "bị treo", "treo máy", "đơ máy",
        "kêu to", "mùi khét", "bị rè", "mất tiếng", "không nhận ổ cứng", "không nhận ssd",
        "không nhận wifi", "không nhận usb", "không vào được win", "bị hư", "bị hỏng",
        "là bị gì", "là bị sao", "bị lỗi gì", "khắc phục thế nào", "sửa như thế nào"
    ]
    if any(kw in query_lower for kw in troubleshoot_keywords):
        return "troubleshoot"

    # 2.5. Phát hiện hiểu nhầm thuật ngữ phần cứng hoặc câu hỏi định hướng cơ bản (Hardware Misconceptions / Beginner Guide / General QA)
    has_cpu_case_misconception = (
        any(k in query_lower for k in ["cục cpu", "vỏ cpu", "thùng cpu", "hộp cpu", "cục máy tính"]) and
        any(k in query_lower for k in ["màu trắng", "đèn led", "để trên bàn", "vỏ ngoài", "cho đẹp", "led", "vỏ"])
    )
    is_beginner_start_guide = (
        any(k in query_lower for k in ["mới tìm hiểu", "chưa biết gì", "bắt đầu từ đâu", "tự chọn", "người mới", "tự build"]) and
        any(k in query_lower for k in ["máy tính", "pc", "dàn máy", "bộ pc"])
    )
    is_budget_general_query = (
        any(k in query_lower for k in ["bao nhiêu tiền là đủ", "tầm bao nhiêu là đủ", "bao nhiêu tiền thì chơi mượt", "tầm khoảng bao nhiêu tiền"]) and
        any(k in query_lower for k in ["liên minh", "fifa", "lol", "fo4", "game", "văn phòng", "học tập"])
    )
    is_build_justification = (
        any(k in query_lower for k in [
            "sao tư vấn", "sao lại tư vấn", "sao không lấy", "sao không dùng", "tại sao không lấy", "sao không chọn",
            "sao lại đổi", "tại sao lại đổi", "sao shop lại đổi", "tại sao shop lại đổi", "lại đổi sang", "đổi i5", "đổi chip", "sao lại thay"
        ])
    )
    if has_cpu_case_misconception or is_beginner_start_guide or is_budget_general_query or is_build_justification:
        return "general_qa"

    # 3. Chào hỏi, cảm ơn, hỏi thăm thông thường (Greeting / Capabilities)
    greeting_patterns = [
        r"\b(chào|hello|hi|alo|hê nhô|xin chào|cảm ơn|thank|thanks|tks|tạm biệt|bye)\b"
    ]
    greeting_phrases = [
        "bạn là ai", "bạn tên gì", "làm được gì", "có thể làm gì",
        "giúp được gì", "có thể giúp gì", "hỗ trợ được gì", "tính năng", "chức năng"
    ]
    is_greeting_match = any(re.search(pat, query_lower) for pat in greeting_patterns) or any(gp in query_lower for gp in greeting_phrases)
    # Loại trừ nếu trong câu có từ khóa build pc, nâng cấp hoặc linh kiện cụ thể
    has_action_intent = any(k in query_lower for k in [
        "build", "mua", "nâng cấp", "tư vấn", "lắp ráp", "giá bao nhiêu",
        "rtx", "gtx", "radeon", "rx 6", "rx 7", "core i", "ryzen", "mainboard"
    ])
    if is_greeting_match and not has_action_intent:
        return "greeting"

    # -------------------------------------------------------------------------
    # 3.5. Kiểm tra Tư vấn / Tra cứu Laptop (Laptop Consultation)
    # -------------------------------------------------------------------------
    laptop_keywords = [
        "laptop", "máy tính xách tay", "macbook", "máy xách tay", "lap top"
    ]
    if any(lk in query_lower for lk in laptop_keywords):
        return "laptop_consultation"

    # -------------------------------------------------------------------------
    # 3.6. Kiểm tra Tư vấn / Tra cứu Máy tính để bàn / PC Lắp sẵn / Đồng bộ (Desktop Consultation)
    # -------------------------------------------------------------------------
    desktop_keywords = [
        "pc lắp sẵn", "pc dựng sẵn", "máy tính để bàn", "pc đồng bộ", "pc nguyên bộ",
        "thùng pc lắp sẵn", "dàn pc lắp sẵn", "pc gaming lắp sẵn", "pc văn phòng lắp sẵn",
        "máy bộ", "máy tính đồng bộ", "hp pro tower", "hp omnidesk", "msi mpg infinite",
        "gaming apollo", "pc pv gaming", "phong vũ gaming", "pc ráp sẵn", "máy ráp sẵn",
        "mua máy tính để bàn", "tư vấn máy tính để bàn", "tư vấn pc lắp sẵn"
    ]
    if any(dk in query_lower for dk in desktop_keywords):
        return "desktop_consultation"
    if ("máy tính để bàn" in query_lower) or (("lắp sẵn" in query_lower or "ráp sẵn" in query_lower or "đồng bộ" in query_lower) and ("pc" in query_lower or "máy" in query_lower or "thùng" in query_lower)):
        return "desktop_consultation"

    # -------------------------------------------------------------------------
    # 4. Kiểm tra so sánh 2 linh kiện (Component Comparison)
    # -------------------------------------------------------------------------
    compare_keywords = [
        "so sánh", "khác gì", "versus", "đối đầu", "so với", "hơn hay kém",
        "cái nào tốt nhất", "con nào tốt nhất", "nào tốt nhất", "tốt nhất",
        "ngon nhất", "đáng mua nhất", "đáng tiền nhất", "tối ưu nhất", "phù hợp nhất",
        "cái nào tốt hơn", "con nào tốt hơn", "nào tốt hơn", "cái nào hơn", "con nào hơn",
        "trong 3 cái trên", "trong các cái trên", "trong những cái trên",
        "trong 3 con trên", "trong các con trên", "trong số trên",
        "nên chọn cái nào", "nên chọn con nào", "nên mua cái nào", "nên mua con nào",
        "nên lấy cái nào", "nên lấy con nào", "chọn cái nào", "chọn con nào",
        "lấy cái nào", "lấy con nào", "chốt con nào", "chốt cái nào", "chốt 1 con", "chọn 1 con"
    ]
    has_vs = bool(re.search(r"\bvs\b", query_lower))
    has_choose_between = bool(re.search(r"nên (mua|chọn|lấy|dùng)\s+.+\s+(hay|hay là|hoặc)\s+", query_lower))
    if any(kw in query_lower for kw in compare_keywords) or has_vs or has_choose_between:
        return "component_comparison"

    # -------------------------------------------------------------------------
    # 5. Kiểm tra Tư vấn Mua lẻ hoặc Nâng cấp 1 linh kiện (Single Component)
    # Ví dụ: "tôi có 20 triệu muốn mua card đồ họa thì nên cái nào",
    #        "mua CPU tầm 5 triệu", "nâng cấp card màn hình"
    # -------------------------------------------------------------------------
    single_comp_action_keywords = [
        # Nhóm từ khóa nâng cấp / thay thế
        "nâng cấp", "thay thế", "thay card", "thay vga", "thay gpu", "thay cpu", "thay chip",
        "thay main", "thay nguồn", "thay psu", "thay ram", "thay ssd", "thay ổ cứng", "thay tản", "thay tản nhiệt", "thay case", "thêm ram", "gắn thêm ram",
        "lên card", "lên vga", "lên gpu", "lên cpu", "lên đời", "đổi card", "đổi cpu", "đổi vga", "đổi tản",
        "tư vấn nâng", "lắp thêm", "cần nâng", "muốn nâng", "muốn thay", "nâng vga", "nâng gpu",
        "nâng cpu", "nâng ram", "nâng ssd", "nâng tản", "đang dùng", "muốn đổi",
        # Nhóm từ khóa MUA LẺ linh kiện (kèm tên linh kiện cụ thể)
        "mua card", "mua vga", "mua gpu", "mua cpu", "mua chip", "mua ram", "mua ssd",
        "mua ổ cứng", "mua nguồn", "mua psu", "mua main", "mua bo mạch", "mua tản", "mua tản nhiệt", "mua cooler", "mua case", "mua vỏ case",
        "chọn card", "chọn vga", "chọn gpu", "chọn cpu", "chọn chip", "chọn ram", "chọn ssd", "chọn nguồn", "chọn psu", "chọn tản", "chọn tản nhiệt", "chọn case",
        "tư vấn card", "tư vấn vga", "tư vấn gpu", "tư vấn cpu", "tư vấn ram", "tư vấn tản", "tư vấn tản nhiệt", "tư vấn nguồn", "tư vấn psu", "tư vấn case",
        "tư vấn bàn phím", "tư vấn phím cơ", "tư vấn bàn phím cơ", "tư vấn tai nghe", "tư vấn loa", "mua bàn phím", "mua phím cơ", "mua tai nghe",
        "tản nhiệt nào", "tản nào tốt", "tản khí nào", "tản nước nào", "vỏ case nào", "case nào tốt", "nguồn nào tốt", "ssd nào tốt", "ram nào tốt", "cpu nào tốt", "card nào tốt", "vga nào tốt",
        "bàn phím nào tốt", "bàn phím cơ nào", "phím cơ nào tốt", "tai nghe nào tốt"
    ]

    # Kiểm tra nếu câu có đề cập đến linh kiện đơn lẻ hoặc thiết bị ngoại vi
    has_single_comp_mention = any(c in query_lower for c in [
        "card đồ họa", "card màn hình", "card rời", "vga", "gpu", "cpu", "chip", "vi xử lý",
        "thanh ram", "ram", "bộ nhớ", "ổ ssd", "ssd", "ổ cứng", "nvme", "storage",
        "bộ nguồn", "nguồn", "psu", "power",
        "tản nhiệt", "tản khí", "tản nước", "tản", "cooler", "fan cpu", "quạt tản", "aio",
        "vỏ case", "vỏ máy", "thùng máy", "chassis", "case",
        "bo mạch chủ", "mainboard", "main",
        "bàn phím", "bàn phím cơ", "phím cơ", "keyboard", "tai nghe", "headphone", "loa", "audio"
    ])
    has_buy_choice_intent = any(a in query_lower for a in [
        "mua", "chọn", "nên lấy", "nên mua", "tầm giá", "ngân sách", "khoảng",
        "nào tốt", "nào ngon", "nào êm", "nào mát", "nào bền", "tư vấn", "dưới", "tầm"
    ])

    # Nhận diện các câu yêu cầu BUILD TRỌN BỘ PC (Full System Build) hoặc tư vấn dàn máy từ linh kiện có sẵn
    is_full_build = any(kw in query_lower for kw in [
        "build pc", "build dàn", "dàn pc", "dàn máy", "mua máy mới", "lắp nguyên dàn", "nguyên bộ", "full bộ",
        "bộ máy tính", "cả dàn", "nguyên cây", "build máy", "build máy tính", "ráp máy", "ráp pc", "ráp máy tính",
        "lắp máy", "lắp pc", "lắp máy tính", "cấu hình máy", "cấu hình pc", "build case", "bộ case", "build giúp", "thùng máy", "bộ pc",
        "dàn pc gaming", "dàn máy gaming", "tư vấn máy", "tư vấn pc", "tư vấn dàn", "mua máy tính", "mua pc", "tư vấn cấu hình",
        "linh kiện còn lại", "món còn lại", "phần còn lại", "các món còn lại", "cả thùng máy", "thùng máy lẫn", "trọn bộ",
        "bộ máy", "cây máy", "thùng pc", "cây pc", "dàn máy tính", "máy chiến game", "máy chơi game", "máy làm việc", "máy lập trình"
    ])

    if ((any(kw in query_lower for kw in single_comp_action_keywords) or (has_single_comp_mention and has_buy_choice_intent))
            and not is_full_build):
        return "upgrade_consultation"

    # -------------------------------------------------------------------------
    # 6. Kiểm tra tương thích cơ bản 2 linh kiện (Direct Pair Compatibility)
    # -------------------------------------------------------------------------
    compat_patterns = [
        r"(lắp|cắm|dùng|đi|ghép|chạy|nhét|gắn)\s+(được|với|chung|cùng|vừa|vào|vô|hông|không)\b",
        r"tương thích\s+(không|với|hông)",
        r"(có|hỗ trợ)\s+socket",
        r"(hỗ trợ|nhận)\s+(ram|ddr4|ddr5)",
        r"cân được\s+",
        r"gánh được\s+",
        r"lắp\s+thay\s+thế",
        r"có\s+lắp\s+vừa",
        r"nhét\s+vừa",
        r"lắp\s+vừa",
        r"cắm\s+vừa",
        r"gắn\s+vừa",
        r"có\s+cần\s+(nâng\s+cấp|thay|dùng)\s+tản\s+nước",
        r"có\s+lên\s+hình\s+được\s+không",
        r"không\s+có\s+card\s+rời\s+có\s+lên\s+hình",
        r"(gắn|lắp)\s+(lên|vào|vô).*(được\s+không|vừa\s+không|ổn\s+không)",
        r"(lắp|dùng|chạy|xài)\s+(?:bộ\s+)?(?:nguồn|nguốn|psu)\s*\d+\s*w",
        r"(?:nguồn|nguốn|psu)\s*\d+\s*w.*(đủ|thiếu|ổn|chạy|gánh|cân)",
        r"(lắp|gắn|cắm|dùng)\s+.{1,40}\s+có\s+(được|vừa|ổn|chạy|tương\s+thích)",
        r"có\s+(đủ\s+công\s+suất|chạy\s+ổn|chạy\s+được|xuất\s+hình)"
    ]
    if any(re.search(pat, query_lower) for pat in compat_patterns) and not any(kw in query_lower for kw in ["tư vấn", "build pc", "cấu hình", "nâng cấp", "ngân sách", "triệu"]):
        return "basic_compatibility"

    # -------------------------------------------------------------------------
    # 7. Tra cứu thông số, giá bán hoặc Liệt kê danh mục sản phẩm (Specs / Catalog Listing / Superlatives)
    # -------------------------------------------------------------------------
    inquiry_keywords = [
        "giá bao nhiêu", "bao nhiêu tiền", "thông số", "specs", "thông tin về",
        "còn hàng không", "còn không", "có sẵn không", "tồn kho", "tình trạng kho",
        "check hàng", "có hàng không", "còn hàng hay hết", "còn hàng hay không",
        "mấy gb", "mấy nhân", "mấy luồng", "xung nhịp", "tdp", "ăn bao nhiêu watt",
        "tiêu thụ điện", "khe cắm", "có cổng gì", "đánh giá", "có tốt không",
        "liệt kê", "danh sách", "có những", "có các", "các dòng", "các loại", "những mẫu",
        "mẫu nào", "danh mục", "bên shop có", "có bán những", "tất cả các", "sản phẩm nào", "linh kiện nào",
        # Các mẫu câu hỏi tìm kiếm sản phẩm / hỏi tồn tại sản phẩm trong shop
        "tìm sản phẩm", "muốn tìm sản phẩm", "muốn tìm", "tìm kiếm sản phẩm", "tìm kiếm", "tra cứu",
        "tìm giúp", "tìm cho", "tìm hộ", "tìm linh kiện", "tìm món", "tìm đồ",
        "shop có không", "có không", "có bán không", "shop có bán không", "bên shop có không", "bên shop có bán không",
        "có bán", "shop có", "có sản phẩm", "có linh kiện", "có món nào", "có con nào", "có mẫu nào",
        # Từ khóa cực trị giá / tra cứu giá sản phẩm rẻ nhất - đắt nhất / mắc nhất toàn cửa hàng hoặc theo danh mục
        "rẻ nhất", "re nhat", "giá rẻ nhất", "gia re nhat", "thấp nhất", "thap nhat", "giá thấp nhất", "gia thap nhat",
        "ít tiền nhất", "tiết kiệm nhất", "mềm nhất", "bình dân nhất",
        "đắt nhất", "dat nhat", "giá cao nhất", "gia cao nhat", "cao nhất", "xịn nhất", "khủng nhất", "cao cấp nhất",
        "mắc nhất", "mac nhat", "giá mắc nhất", "gia mac nhat", "mắc nhất shop", "mắc nhất trong đây", "mắc nhất trong shop",
        "sản phẩm rẻ nhất", "sản phẩm đắt nhất", "sản phẩm mắc nhất", "món rẻ nhất", "món đắt nhất", "món mắc nhất", "đồ rẻ nhất", "đồ đắt nhất", "đồ mắc nhất",
        "rẻ nhất trong đây", "rẻ nhất shop", "rẻ nhất của shop", "đắt nhất trong đây", "đắt nhất shop", "đắt nhất của shop"
    ]
    comp_mentions = [
        "rtx", "gtx", "radeon", "rx 6", "rx 7", "intel arc", "core i3", "core i5",
        "core i7", "core i9", "ryzen 3", "ryzen 5", "ryzen 7", "ryzen 9",
        "b650", "b760", "h610", "z790", "a520", "x670", "ddr4", "ddr5",
        "thermalright", "cr1000", "cr-1000", "deepcool", "ak400", "ak620", "se-214",
        "jonsbo", "peerless", "assassin", "frost", "liquid", "aquafusion", "cooler master",
        "xigmatek", "montech", "corsair", "kingston", "samsung 980", "samsung 990",
        "tản nhiệt", "tản", "cooler", "quạt tản", "aio", "vỏ case", "case", "thùng máy",
        "nguồn", "psu", "ram", "ssd", "hdd", "ổ cứng", "mainboard", "bo mạch chủ", "main",
        "cpu", "chip", "vga", "gpu", "card màn hình", "card đồ họa",
        "chuột", "mouse", "lót chuột", "mousepad", "pad chuột", "bàn phím", "keyboard", "keycap",
        "tai nghe", "headphone", "headset", "earphone", "loa", "speaker", "soundbar", "webcam", "micro", "mic",
        "màn hình", "monitor", "router", "wifi", "bộ phát wifi", "mesh", "switch", "thẻ nhớ", "usb", "ổ cứng di động",
        "phụ kiện", "arm màn hình", "ghế gaming", "bàn gaming", "keo tản nhiệt", "fan case", "windows", "office", "laptop"
    ]
    has_comp_mention = any(cm in query_lower for cm in comp_mentions)
    has_inquiry_kw = any(ik in query_lower for ik in inquiry_keywords)

    is_build_releated = is_full_build or any(kw in query_lower for kw in ["build", "dàn pc", "dàn máy", "cấu hình", "nguyên bộ", "linh kiện còn lại", "món còn lại"])
    is_compat_or_trouble = any(re.search(pat, query_lower) for pat in compat_patterns) or any(kw in query_lower for kw in troubleshoot_keywords)

    if (has_inquiry_kw or has_comp_mention) and not is_build_releated and not is_compat_or_trouble:
        return "component_inquiry"

    # -------------------------------------------------------------------------
    # 7.5. Xử lý câu hỏi ngoài phạm vi (Out-of-Scope)
    # Không tự suy diễn hay bẻ lái chủ đề ngoài máy tính/công nghệ thành nhu cầu mua linh kiện
    # -------------------------------------------------------------------------
    out_of_scope_keywords = [
        "du lịch", "đi chơi", "vé máy bay", "khách sạn", "resort", "nghỉ dưỡng",
        "thời trang", "quần áo", "váy", "giày dép", "túi xách", "son môi", "mỹ phẩm",
        "ẩm thực", "nấu ăn", "món ăn", "quán ăn", "nhà hàng", "công thức nấu", "bún chả", "bún", "phở", "quán", "quán ngon", "ăn uống", "đồ ăn", "thức ăn", "uống gì", "ăn gì", "cafe", "cà phê", "trà sữa",
        "xe máy", "ô tô", "mua xe", "xe đạp", "xe hơi", "bằng lái",
        "bất động sản", "nhà đất", "tình yêu", "hẹn hò", "tâm sự"
    ]
    tech_keywords = [
        "pc", "máy tính", "laptop", "cpu", "gpu", "vga", "card", "ram", "ssd",
        "hdd", "mainboard", "bo mạch", "psu", "nguồn", "cooler", "tản nhiệt",
        "case", "vỏ máy", "linh kiện", "màn hình", "monitor", "hardware", "phần cứng",
        "bàn phím", "bàn phím cơ", "phím cơ", "keyboard", "keycap",
        "chuột", "mouse", "lót chuột", "mousepad", "pad chuột",
        "tai nghe", "headset", "headphone", "earphone", "loa", "speaker", "soundbar", "audio",
        "webcam", "micro", "mic",
        "router", "wifi", "bộ phát wifi", "cục phát wifi", "mesh", "switch", "dây mạng", "usb wifi", "card wifi",
        "thẻ nhớ", "usb", "ổ cứng di động", "box ssd", "hub", "hub usb", "dock",
        "keo tản nhiệt", "fan case", "quạt case", "arm màn hình", "giá treo", "ghế gaming", "bàn gaming",
        "phần mềm", "windows", "office", "bản quyền", "antivirus", "diệt virus", "phụ kiện"
    ]
    has_tech_kw = any(tk in query_lower for tk in tech_keywords)
    if any(re.search(r"\b" + re.escape(ok) + r"\b", query_lower) for ok in out_of_scope_keywords) and not has_tech_kw:
        return "out_of_scope"

    # -------------------------------------------------------------------------
    # 8. Yêu cầu Tư vấn Ráp Trọn Bộ Dàn PC & Sửa lại cấu hình (Deep Consultation vs Clarification First)
    # -------------------------------------------------------------------------
    repair_rebuild_keywords = [
        "tiến hành sửa", "sửa cho tôi", "sửa lại cấu hình", "sửa cấu hình",
        "sửa lại giúp", "sửa giúp tôi", "tiến hành đi", "sửa hộ tôi",
        "fix lại", "fix cấu hình", "chỉnh lại cấu hình", "sửa lỗi", "sửa lại dàn",
        "nâng cấp lại", "nâng cấp cấu hình", "tối ưu lại", "tối ưu lại cấu hình",
        "thay main", "đổi main", "sửa main", "lệch socket", "amd gắn intel",
        "intel gắn amd", "0 đồng", "không đưa ra được giá", "tổng cộng 0", "chưa tương thích",
        "sửa lại bảng", "sửa lại giá",
        "giữ nguyên cấu hình", "giữ nguyên cấu hình trên", "nâng ổ ssd", "nâng ram", "báo lại tổng tiền", "cắt giảm giúp", "cắt giảm xuống"
    ]
    if any(kw in query_lower for kw in repair_rebuild_keywords):
        return "deep_consultation"

    build_pc_keywords = [
        "build pc", "build dàn", "dàn pc", "dàn máy", "cấu hình", "lắp máy mới",
        "lắp pc", "nguyên bộ", "nguyên dàn", "full bộ", "bộ máy tính", "case máy tính",
        "tư vấn máy", "tư vấn pc", "tư vấn dàn", "ráp máy", "ráp pc", "mua máy tính", "mua pc",
        "cần tư vấn máy", "tư vấn cấu hình", "build máy", "build máy tính", "lắp máy", "lắp máy tính",
        "cấu hình máy", "cấu hình pc", "build case", "thùng máy", "bộ pc", "dàn pc gaming", "dàn máy gaming",
        "ráp case", "ráp dàn", "ráp máy tính",
        "bộ máy", "cây máy", "thùng pc", "cây pc", "dàn máy tính", "máy chiến game", "máy chơi game",
        "máy làm việc", "máy lập trình", "bộ máy chơi game", "bộ máy chiến game", "thùng máy chiến game",
        "tư vấn cho tôi bộ máy", "tư vấn bộ máy", "tư vấn thùng máy", "tư vấn dàn máy", "tư vấn dàn"
    ]

    has_build_kw = any(kw in query_lower for kw in build_pc_keywords)
    has_budget = bool(re.search(r"\d+\s*(triệu|tr|củ|vnd|đ|k|m|đồng)\b", query_lower))
    query_cleaned_for_purpose = re.sub(r"card\s+đồ\s+họa", "", query_lower)
    has_purpose = any(p in query_cleaned_for_purpose for p in [
        "chơi game", "chiến game", "cày game", "đánh game", "quẩy game", "bắn game", "gaming", "game",
        "đồ họa", "render", "văn phòng", "làm việc", "ai", "học tập", "lập trình", "code", "coder", "dev",
        "edit video", "dựng phim", "livestream", "stream", "treo máy", "chạy máy ảo", "giả lập",
        "cs2", "valorant", "lol", "cyberpunk", "gta", "blender", "premiere", "photoshop", "autocad", "2k", "4k", "1080p"
    ])

    if has_build_kw or (has_budget and has_purpose):
        # QUY TẮC LÀM RÕ THÔNG TIN (Clarification First):
        # Khi người dùng chỉ đưa câu hỏi quá vắn tắt hoặc mơ hồ ("build pc", "cần tư vấn máy", "mua máy tính"),
        # KHÔNG tự ý phỏng đoán ngân sách. Bắt buộc kích hoạt clarification_needed nếu thiếu cả ngân sách và mục đích
        if not has_budget and not has_purpose:
            return "clarification_needed"
        return "deep_consultation"

    # -------------------------------------------------------------------------
    # 9. Fallback an toàn:
    # - Nếu câu hỏi ngắn (<= 3 từ) -> coi là chào hỏi greeting.
    # - Mọi câu hỏi tự nhiên khác -> general_qa (LLM trả lời trực tiếp, không ép build dàn).
    # -------------------------------------------------------------------------
    if len(query_lower.split()) <= 3 and not has_comp_mention:
        return "greeting"

    return "general_qa"


# ===========================================================================
# 4. BỘ PHÂN LOẠI Ý ĐỊNH BẰNG LLM ROUTER (11 NHÓM INTENT CHUẨN)
# ===========================================================================

VALID_INTENTS = {
    "upgrade_consultation",
    "deep_consultation",
    "basic_compatibility",
    "component_inquiry",
    "component_comparison",
    "troubleshoot",
    "store_policy",
    "greeting",
    "general_qa",
    "out_of_scope",
    "clarification_needed",
    "laptop_consultation",
    "desktop_consultation",
}


def classify_user_intent_with_llm(
    query: str,
    llm: Optional[Any] = None,
    return_details: bool = False,
    conversation_context: Optional[str] = None
) -> Any:
    """
    Bộ định tuyến phân loại ý định (Triage Router) của hệ thống PC Advisor.
    Nhiệm vụ: Phân loại câu hỏi của người dùng vào ĐÚNG 1 trong các nhãn:
    1. 'deep_consultation': Tư vấn ráp trọn bộ / build cả dàn PC khi ĐÃ CÓ ngân sách hoặc nhu cầu cụ thể.
    2. 'clarification_needed': Khách hỏi chung chung/quá ngắn (ví dụ: 'tôi muốn mua PC', 'tư vấn máy tính') thiếu cả ngân sách và mục đích -> Yêu cầu hỏi làm rõ.
    3. 'out_of_scope': Khách hỏi chủ đề ngoài máy tính/công nghệ (du lịch, thời trang, ẩm thực, xe cộ...). Tuyệt đối không tự bẻ lái sang linh kiện.
    4. 'troubleshoot': Lỗi máy tính, sự cố (màn hình đen, không lên nguồn, BSOD, quạt rú, debug LED).
    5. 'basic_compatibility': Kiểm tra 2 hay nhiều linh kiện cụ thể có cắm vừa/tương thích với nhau không.
    6. 'component_comparison': So sánh đối đầu giữa 2 linh kiện cụ thể hoặc chọn ra cái tốt nhất trong các lựa chọn vừa bàn.
    7. 'component_inquiry': Thông số kỹ thuật, giá tiền hoặc chi tiết về 1 linh kiện duy nhất.
    8. 'upgrade_consultation': Chỉ muốn nâng cấp 1 hoặc 2 món lẻ cho máy cũ.
    9. 'store_policy': Chính sách bảo hành, đổi trả, trả góp, giờ làm việc cửa hàng.
    10. 'greeting': Chào hỏi, cảm ơn, hỏi hệ thống là ai.
    11. 'general_qa': Các câu hỏi kiến thức công nghệ chung khác hoặc giải đáp nối tiếp theo ngữ cảnh.

    Trả về định dạng JSON: {"intent": "<nhãn_được_chọn>", "extracted_entities": {...}}
    """
    if not query or not query.strip():
        if return_details:
            return {"intent": "greeting", "extracted_entities": {}}
        return "greeting"

    # 1. Thử phân loại bằng LLM Router với Prompt 11 nhóm intent chuẩn JSON kèm Ngữ cảnh Hội thoại
    if llm:
        try:
            system_prompt = (
                "Bạn là bộ định tuyến phân loại ý định (Triage Router) của hệ thống PC Advisor.\n"
                "Nhiệm vụ: Phân loại câu hỏi của người dùng vào ĐÚNG 1 trong các nhãn sau:\n\n"
                '1. "out_of_scope": Khách hỏi về các chủ đề HOÀN TOÀN KHÔNG liên quan đến máy tính, thiết bị hay phụ kiện công nghệ (như du lịch, thời trang, quần áo, son môi, mỹ phẩm, ẩm thực, nấu ăn, xe cộ, bất động sản, thú cưng, tâm sự tình cảm...). '
                'LƯU Ý: Cửa hàng TechShop bán đầy đủ: Máy tính để bàn (PC), Laptop, Màn hình (Monitor), Toàn bộ linh kiện (CPU, GPU, RAM, Main, Nguồn, Tản, Case, SSD/HDD), Thiết bị ngoại vi & Phụ kiện (Chuột, Bàn phím, Lót chuột, Tai nghe, Loa, Webcam, Micro, Giá treo Arm, Ghế/Bàn gaming), Thiết bị mạng (Router, Wifi, Mesh, Dây mạng), Lưu trữ (USB, Thẻ nhớ, Ổ cứng di động) và Phần mềm bản quyền (Windows, Office, Diệt virus). TUYỆT ĐỐI KHÔNG xếp bất kỳ sản phẩm/phụ kiện công nghệ nào vào out_of_scope!\n'
                '2. "clarification_needed": Khách yêu cầu tư vấn build PC hoặc mua máy nhưng câu hỏi QUÁ NGẮN hoặc THIẾU DỮ KIỆN CỐT LÕI (ví dụ: chỉ nói "tôi muốn mua PC", "tư vấn máy tính", "cần mua PC", "tư vấn cấu hình máy tính" mà KHÔNG có ngân sách dự kiến và KHÔNG có mục đích sử dụng cụ thể). Bắt buộc phân loại là "clarification_needed" để hệ thống hỏi làm rõ 3 yếu tố cốt lõi (Ngân sách, Nhu cầu, Đã có màn hình/phụ kiện chưa) thay vì tự ý sinh cấu hình mặc định.\n'
                '3. "deep_consultation": Khách hàng yêu cầu tư vấn ráp trọn bộ / build cả dàn PC / cấu hình hoàn chỉnh từ A-Z theo ngân sách hoặc mục đích sử dụng cụ thể (ví dụ: "Build PC 20 triệu chơi game", "Tư vấn máy làm đồ họa 25tr", "Dàn PC văn phòng 10 triệu").\n'
                '4. "troubleshoot": Khách hỏi về lỗi máy tính, sự cố (màn hình đen, không lên nguồn, BSOD xanh màn hình, quạt rú, đèn debug LED, reset liên tục).\n'
                '5. "basic_compatibility": Khách hỏi kiểm tra xem 2 hay nhiều linh kiện cụ thể có cắm vừa/tương thích với nhau không (CPU này cắm main kia được không, RAM này main nhận không).\n'
                '6. "component_comparison": Khách yêu cầu so sánh đối đầu giữa 2 hay nhiều linh kiện/phụ kiện cụ thể (ví dụ: RTX 4060 vs RX 7600, Chuột G102 vs DeathAdder), hoặc hỏi chọn cái nào tốt nhất trong các lựa chọn ĐÃ ĐƯỢC NÊU ở các lượt chat trước.\n'
                '7. "component_inquiry": Khách hỏi tra cứu thông số kỹ thuật, giá tiền của 1 linh kiện/phụ kiện/sản phẩm cụ thể (như Chuột, Bàn phím, Laptop, Main, CPU, Màn hình, Tai nghe...), HOẶC hỏi shop có bán sản phẩm/món đồ đó không, HOẶC tìm kiếm một sản phẩm cụ thể theo tên (ví dụ: "Tôi muốn tìm sản phẩm hungne shop có không", "Shop có bán bàn phím Akko không", "Tìm sản phẩm X", "Cho tôi sản phẩm rẻ nhất trong đây", "Cho tôi sản phẩm mắc nhất trong shop", "RTX 4060 giá bao nhiêu").\n'
                '8. "upgrade_consultation": Khách có nhu cầu tư vấn mua lẻ hoặc nâng cấp 1-2 linh kiện/phụ kiện theo ngân sách/nhu cầu (ví dụ: "Có khoảng 10 triệu nên mua card màn hình nào để chơi game?", "Tầm 1 triệu nên mua chuột gaming nào?", "Tầm 2 triệu nên chọn bàn phím cơ nào?", "Tư vấn tai nghe chơi game 1tr5", "Tầm 5 triệu nên mua CPU nào?"). Bất kỳ câu hỏi nào có dạng "Có X triệu / tầm X triệu nên mua/chọn [linh kiện/phụ kiện] nào" BẮT BUỘC phân loại là "upgrade_consultation".\n'
                '9. "store_policy": Khách hỏi về chính sách bảo hành, đổi trả, trả góp, giờ làm việc cửa hàng.\n'
                '10. "greeting": Chào hỏi, cảm ơn, hỏi hệ thống là ai.\n'
                '11. "general_qa": Các câu hỏi kiến thức công nghệ chung khác hoặc thắc mắc giải thích thêm theo ngữ cảnh hội thoại.\n'
                '12. "laptop_consultation": Khách có nhu cầu tìm kiếm, hỏi giá, tư vấn hoặc so sánh máy tính xách tay / Laptop (ví dụ: "Tư vấn laptop 20 triệu", "Laptop gaming tầm 25tr", "Có laptop văn phòng mỏng nhẹ nào?", "Nên mua laptop Asus hay Lenovo?").\n'
                '13. "desktop_consultation": Khách có nhu cầu tìm kiếm, hỏi giá, tư vấn hoặc mua máy tính để bàn / PC lắp sẵn / PC đồng bộ nguyên bộ (ví dụ: "Tư vấn cho mình bộ PC lắp sẵn tầm 15 triệu", "Có máy tính để bàn nào tầm 10-20 triệu không?", "PC đồng bộ văn phòng tầm 10tr", "PC HP Pro Tower giá bao nhiêu?", "Tư vấn PC gaming lắp sẵn", "Tìm bộ máy tính để bàn").\n\n'
                'LƯU Ý ĐẶC BIỆT VỀ NGỮ CẢNH HỘI THOẠI (MULTI-TURN CONTEXT):\n'
                '- Nếu câu hỏi của người dùng là câu hỏi nối tiếp có chứa đại từ chỉ định ("trong 3 cái vừa nêu", "nó", "cái này", "con đó", "thay con kia"), '
                'hãy nhìn vào [NGỮ CẢNH HỘI THOẠI TRƯỚC ĐÓ] để trích xuất tên chính xác các linh kiện liên quan vào "components".\n'
                '- Ví dụ: Nếu bot vừa gợi ý [RTX 4060, RX 7600, RTX 3060] và khách hỏi "trong 3 cái bạn vừa nêu thì cái nào chơi game tốt nhất", '
                'hãy phân loại là "component_comparison" và trích xuất "components": ["RTX 4060", "RX 7600", "RTX 3060"].\n\n'
                'Chỉ trả về định dạng JSON duy nhất:\n'
                '{"intent": "<nhãn_được_chọn>", "extracted_entities": {"category": "<Cooler/Case/GPU/CPU/RAM/Storage/Mainboard/PSU/Mouse/Keyboard/Audio/Monitor/Networking/Software/Laptop/Desktop>", "components": [...], "budget": ..., "workload": "..."}}'
            )
            user_content = query
            if conversation_context and conversation_context.strip():
                user_content = f"[NGỮ CẢNH HỘI THOẠI TRƯỚC ĐÓ]:\n{conversation_context.strip()}\n\n[CÂU HỎI HIỆN TẠI CỦA KHÁCH HÀNG]:\n{query}"

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ]
            raw_res = llm.call(messages)
            if raw_res:
                cleaned = raw_res.strip()
                # Parse JSON block
                json_match = re.search(r"\{[\s\S]*\}", cleaned)
                if json_match:
                    parsed = json.loads(json_match.group(0))
                    intent = parsed.get("intent", "").lower().strip()
                    if intent in VALID_INTENTS:
                        if return_details:
                            return {
                                "intent": intent,
                                "extracted_entities": parsed.get("extracted_entities", {})
                            }
                        return intent
                # Fallback if raw text contains intent
                for candidate in VALID_INTENTS:
                    if candidate in cleaned.lower():
                        if return_details:
                            return {"intent": candidate, "extracted_entities": {}}
                        return candidate
        except Exception as e:
            print(f"[classify_user_intent_with_llm] LLM classification error: {e}")

    # 2. Fallback sang Rule-based (Regex/Keyword) nếu LLM không khả dụng hoặc lỗi
    fallback_intent = classify_user_intent(query)
    if return_details:
        return {"intent": fallback_intent, "extracted_entities": {}}
    return fallback_intent




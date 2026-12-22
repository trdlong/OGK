"""Tên chương trình và tên miền do Windows/trình duyệt tự chạy ngầm — không đưa vào báo cáo (F3.2, F3.3).

Vì sao cần: Windows 11 tự mở bảng tiện ích, tự kiểm tra mạng, tự cập nhật; mỗi trang web lại gọi thêm máy chủ phụ
(CDN, đo lường). Trẻ không mở những thứ này, nên để trong "Ứng dụng em dùng / Trang web em vào" sẽ gây hiểu lầm.

Chỉ lọc khi HIỂN THỊ bảng xếp hạng: luật chặn, số lần bị chặn và tổng thời gian dùng máy không đổi.
Đánh đổi: Edge gọi bing.com, live.com, office.com mỗi lần mở trang mới, DNS không phân biệt được với lúc trẻ tự vào.
Để lại thì báo cáo ghi hàng chục phút cho trang trẻ không mở, nên chọn ẩn (SafeSearch của Bing vẫn được cưỡng chế).
"""
from __future__ import annotations

BACKGROUND_APPS = frozenset({
    "defendersessionhelper.exe", "widgetboard.exe", "widgetservice.exe", "widgets.exe",
    "microsoftstartfeedprovider.exe", "filecoauth.exe", "identity_helper.exe", "onedrive.exe", "onedrivelauncher.exe",
    "storedesktopextension.exe", "msedgewebview2.exe", "microsoftedgeupdate.exe", "crossdeviceservice.exe",
    "phoneexperiencehost.exe", "backgroundtaskhost.exe", "onedrivestandaloneupdater.exe", "googleupdater.exe",
    "windowspackagemanagerserver.exe",
    # Thanh trò chơi Xbox của Windows tự chạy nền, không phải trẻ đang chơi game
    "gamebar.exe", "gamebarftserver.exe", "xboxgamebarwidgets.exe", "xboxpcappft.exe", "gamingservices.exe",
    "gamingservicesnet.exe",
})

BACKGROUND_DOMAINS = frozenset({
    # Windows và mạng nội bộ của máy ảo Hyper-V
    "mshome.net", "microsoft.com", "windows.com", "windows.net", "windowsupdate.com", "msftconnecttest.com",
    "msftncsi.com", "msedge.net", "s-microsoft.com", "core.microsoft", "static.microsoft", "cloud.microsoft",
    "aka.ms", "azure.com", "azure.net", "xboxservices.com", "xboxlive.com",
    # Kiểm tra chứng chỉ
    "digicert.com", "lencr.org", "globalsign.com", "sectigo.com",
    # Bảng tin mở sẵn trong trang đầu của Edge và bảng tiện ích
    "msn.com", "msn.cn", "msftstatic.com", "bing.com", "bing.net", "bingapis.com", "skype.com",
    # Đăng nhập và thanh bên Microsoft 365 của Edge
    "live.com", "office.com", "office.net", "msocdn.com", "microsoftonline.com", "msauth.net",
    # Máy chủ phụ: phân phối nội dung, đo lường
    "azureedge.net", "azurefd.net", "trafficmanager.net", "akamaized.net", "akamai.net", "akadns.net",
    "akamaiedge.net", "edgekey.net", "edgesuite.net", "cloudfront.net", "fastly.net", "clarity.ms",
    "nelreports.net", "scorecardresearch.com", "gstatic.com", "googleapis.com",
    "gvt1.com", "google-analytics.com", "googletagmanager.com", "doubleclick.net",
})

HIDDEN_BY_EVENT = {"app_stop": BACKGROUND_APPS, "domain_query": BACKGROUND_DOMAINS}

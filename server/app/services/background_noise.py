"""Tên chương trình và tên miền do Windows/trình duyệt tự chạy ngầm — không đưa vào báo cáo (F3.2, F3.3).

Vì sao cần: Windows 11 tự mở bảng tiện ích, tự kiểm tra mạng, tự cập nhật; mỗi trang web lại gọi thêm máy chủ phụ
(CDN, đo lường). Trẻ không mở những thứ này, nên để trong "Ứng dụng em dùng / Trang web em vào" sẽ gây hiểu lầm.

Chỉ lọc khi HIỂN THỊ bảng xếp hạng: luật chặn, số lần bị chặn và tổng thời gian dùng máy không đổi. Không đưa vào đây
các trang trẻ có thể tự vào (bing.com, youtube.com, facebook.com…), kể cả khi trình duyệt cũng hay tự gọi.
"""
from __future__ import annotations

BACKGROUND_APPS = frozenset({
    "defendersessionhelper.exe", "widgetboard.exe", "widgetservice.exe", "widgets.exe",
    "microsoftstartfeedprovider.exe", "filecoauth.exe", "identity_helper.exe", "onedrive.exe", "onedrivelauncher.exe",
    "storedesktopextension.exe", "msedgewebview2.exe", "microsoftedgeupdate.exe", "crossdeviceservice.exe",
    "phoneexperiencehost.exe", "backgroundtaskhost.exe",
})

BACKGROUND_DOMAINS = frozenset({
    # Windows và mạng nội bộ của máy ảo Hyper-V
    "mshome.net", "microsoft.com", "windows.com", "windows.net", "windowsupdate.com", "msftconnecttest.com",
    "msftncsi.com", "msedge.net", "s-microsoft.com", "digicert.com", "lencr.org",
    # Bảng tin mở sẵn trong trang đầu của Edge và bảng tiện ích
    "msn.com", "msn.cn", "msftstatic.com",
    # Máy chủ phụ: phân phối nội dung, đo lường
    "azureedge.net", "azurefd.net", "trafficmanager.net", "akamaized.net", "akamai.net", "akadns.net",
    "edgesuite.net", "cloudfront.net", "nelreports.net", "scorecardresearch.com", "gstatic.com", "googleapis.com",
    "gvt1.com", "google-analytics.com", "googletagmanager.com", "doubleclick.net",
})

HIDDEN_BY_EVENT = {"app_stop": BACKGROUND_APPS, "domain_query": BACKGROUND_DOMAINS}

# OGK - dat/khoi phuc DNS card mang va quy tac tuong lua (F2.3, F2.7). CAN QUYEN ADMINISTRATOR (tru -Upstream, -ShowBlockList).
# Chi dung ky tu ASCII de tranh loi bang ma.
#   -Backup        : luu DNS hien tai cua cac card dang hoat dong (kem co DHCP) vao ProgramData\OGK\dns_backup.json
#   -Set           : dat DNS cua cac card ve 127.0.0.1 (DNS proxy cua OGK) + them quy tac tuong lua
#   -Restore       : khoi phuc DNS tu ban luu + xoa quy tac tuong lua
#   -Upstream      : in ra danh sach DNS goc (khong phai 127.0.0.1) de agent dung lam thuong nguon
#   -ShowBlockList : in ra cac DNS cong cong se bi chan cong 53 (khong can Admin; dung cho kiem thu)
#   -BackupFile    : duong dan ban luu khac mac dinh (dung cho kiem thu)
param([switch]$Backup, [switch]$Set, [switch]$Restore, [switch]$Upstream, [switch]$ShowBlockList, [string]$BackupFile = "")

$ErrorActionPreference = "Stop"
$dataDir = Join-Path $env:ProgramData "OGK"
$backupFile = if ($BackupFile) { $BackupFile } else { Join-Path $dataDir "dns_backup.json" }
$rulePrefix = "OGK - "
# Cac DNS cong cong pho bien: chan cong 53 di ra cac dia chi nay de tre khong doi DNS sang day (F2.7)
$publicResolvers = @("8.8.8.8","8.8.4.4","1.1.1.1","1.0.0.1","9.9.9.9","149.112.112.112","208.67.222.222","208.67.220.220","94.140.14.14","94.140.15.15","2001:4860:4860::8888","2001:4860:4860::8844","2606:4700:4700::1111","2606:4700:4700::1001")

function Get-ActiveAdapters { Get-NetAdapter | Where-Object { $_.Status -eq "Up" } }

# DNS thuong nguon cua agent = DNS goc cua card mang (thuong la router); khong co thi 1.1.1.1.
# install_agent_service.bat lay dung danh sach nay (qua -Upstream) de truyen cho agent (--upstream).
function Get-UpstreamServers {
  $servers = @()
  if (Test-Path $backupFile) {
    foreach ($i in (Get-Content $backupFile -Raw | ConvertFrom-Json)) { $servers += $i.v4 }
  }
  $servers = @($servers | Where-Object { $_ -and $_ -ne "127.0.0.1" } | Select-Object -Unique)
  if ($servers.Count -eq 0) { $servers = @("1.1.1.1") }
  return ,$servers
}

# Vi sao loai thuong nguon khoi danh sach chan: luat chan cua tuong lua Windows ap cho MOI chuong trinh va luon
# thang luat cho phep, ke ca dich vu OGK. Neu DNS goc cua may la 8.8.8.8/1.1.1.1 (hoac khong luu duoc, mac dinh
# 1.1.1.1) ma van chan, DNS proxy khong hoi tiep duoc -> moi ten mien duoc phep cung khong phan giai, may mat mang.
# Danh doi: tre co the dung chinh DNS thuong nguon do neu doi duoc DNS card mang - viec nay can quyen Admin.
function Get-BlockedResolvers {
  $up = Get-UpstreamServers
  return ,@($publicResolvers | Where-Object { $up -notcontains $_ })
}

# DNS do DHCP cap (router) hay dat tay? Khoa registry NameServer rong = DHCP. Luu lai de -Restore tra card ve
# "tu dong": neu dat cung dia chi router cu thi mang sang mang khac (Wi-Fi truong, hotspot) se mat DNS.
function Test-DhcpDns($adapter) {
  try {
    $k = "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\$($adapter.InterfaceGuid)"
    return [string]::IsNullOrWhiteSpace((Get-ItemProperty -Path $k -Name NameServer -ErrorAction Stop).NameServer)
  } catch { return $true }
}

if ($Backup) {
  # Da co ban luu thi giu nguyen (khong ghi de DNS goc bang 127.0.0.1) va CHAY TIEP cac buoc sau (vd -Set).
  if (Test-Path $backupFile) {
    Write-Output "Da co ban luu DNS, giu nguyen: $backupFile"
  } else {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $backupFile) | Out-Null
    $items = @()
    foreach ($a in Get-ActiveAdapters) {
      $v4 = (Get-DnsClientServerAddress -InterfaceIndex $a.ifIndex -AddressFamily IPv4).ServerAddresses
      $v6 = (Get-DnsClientServerAddress -InterfaceIndex $a.ifIndex -AddressFamily IPv6).ServerAddresses
      $items += [pscustomobject]@{ ifIndex = $a.ifIndex; name = $a.Name; v4 = @($v4); v6 = @($v6); dhcp4 = (Test-DhcpDns $a) }
    }
    ConvertTo-Json -InputObject @($items) -Depth 4 | Set-Content -Encoding UTF8 $backupFile
    Write-Output "Da luu DNS goc vao $backupFile"
  }
}

if ($Upstream) {
  Write-Output ((Get-UpstreamServers) -join ",")
}

if ($ShowBlockList) {
  Write-Output ((Get-BlockedResolvers) -join ",")
}

if ($Set) {
  foreach ($a in Get-ActiveAdapters) {
    Set-DnsClientServerAddress -InterfaceIndex $a.ifIndex -ServerAddresses ("127.0.0.1","::1")
    Write-Output "Da dat DNS cua '$($a.Name)' ve 127.0.0.1"
  }
  Clear-DnsClientCache
  Get-NetFirewallRule -DisplayName "$rulePrefix*" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
  New-NetFirewallRule -DisplayName "${rulePrefix}chan DNS-over-TLS (853)" -Direction Outbound -Protocol TCP -RemotePort 853 -Action Block | Out-Null
  $blocked = Get-BlockedResolvers
  $exempt = @($publicResolvers | Where-Object { $blocked -notcontains $_ })
  if ($exempt.Count -gt 0) {
    Write-Output "Khong chan $($exempt -join ', ') vi day la DNS thuong nguon cua OGK"
  }
  # QUIC (HTTP/3) di qua UDP: OGK khong ngat duoc trang dang mo khi bo me vua chan -> cho trinh duyet quay ve TCP.
  New-NetFirewallRule -DisplayName "${rulePrefix}chan QUIC (UDP 443)" -Direction Outbound -Protocol UDP -RemotePort 443 -Action Block | Out-Null
  if ($blocked.Count -gt 0) {
    New-NetFirewallRule -DisplayName "${rulePrefix}chan DNS cong cong UDP 53" -Direction Outbound -Protocol UDP -RemotePort 53 -RemoteAddress $blocked -Action Block | Out-Null
    New-NetFirewallRule -DisplayName "${rulePrefix}chan DNS cong cong TCP 53" -Direction Outbound -Protocol TCP -RemotePort 53 -RemoteAddress $blocked -Action Block | Out-Null
  }
  Write-Output "Da them quy tac tuong lua chan DoT va $($blocked.Count) DNS cong cong pho bien"
}

if ($Restore) {
  if (Test-Path $backupFile) {
    foreach ($i in (Get-Content $backupFile -Raw | ConvertFrom-Json)) {
      $addrs = @($i.v4) + @($i.v6) | Where-Object { $_ }
      try {
        if ($i.dhcp4 -eq $true) { Set-DnsClientServerAddress -InterfaceIndex $i.ifIndex -ResetServerAddresses }
        elseif ($addrs.Count -gt 0) { Set-DnsClientServerAddress -InterfaceIndex $i.ifIndex -ServerAddresses $addrs }
        else { Set-DnsClientServerAddress -InterfaceIndex $i.ifIndex -ResetServerAddresses }
        Write-Output "Da khoi phuc DNS cua '$($i.name)'"
      } catch { Write-Output "Khong khoi phuc duoc '$($i.name)': $_" }
    }
    Remove-Item $backupFile -Force
  } else {
    foreach ($a in Get-ActiveAdapters) { Set-DnsClientServerAddress -InterfaceIndex $a.ifIndex -ResetServerAddresses }
    Write-Output "Khong co ban luu: dat DNS cac card ve tu dong (DHCP)"
  }
  Get-NetFirewallRule -DisplayName "$rulePrefix*" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
  Clear-DnsClientCache
  Write-Output "Da xoa quy tac tuong lua cua OGK"
}

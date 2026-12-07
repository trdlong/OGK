<#
.SYNOPSIS
  Configure Windows DNS resolver for OpenGuard Kids local DNS Shield while preserving DHCP IP/Gateway
  and optionally blocking DNS-over-TLS (TCP/UDP port 853).
.EXAMPLE
  .\configure_dns.ps1 -Action Enable
  .\configure_dns.ps1 -Action Reset
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("Enable", "Reset")]
    [string]$Action,

    [string[]]$FallbackDns = @("1.1.1.1", "8.8.8.8")
)

$ErrorActionPreference = "Stop"
$RuleTcp = "OpenGuardKids-Block-DoT-TCP853"
$RuleUdp = "OpenGuardKids-Block-DoT-UDP853"

$adapters = Get-NetAdapter | Where-Object { $_.Status -eq "Up" -and $_.HardwareInterface -eq $true }

if ($Action -eq "Enable") {
    $dnsList = @("127.0.0.1") + $FallbackDns
    foreach ($nic in $adapters) {
        # Only touches DNS servers; never disables DHCP for IPv4 address / default gateway!
        Set-DnsClientServerAddress -InterfaceIndex $nic.ifIndex -ServerAddresses $dnsList
        Write-Host "[OpenGuard DNS] Interface '$($nic.Name)' -> DNS: $($dnsList -join ', ')"
    }
    if (-not (Get-NetFirewallRule -DisplayName $RuleTcp -ErrorAction SilentlyContinue)) {
        New-NetFirewallRule -DisplayName $RuleTcp -Direction Outbound -Action Block -Protocol TCP -RemotePort 853 | Out-Null
    }
    if (-not (Get-NetFirewallRule -DisplayName $RuleUdp -ErrorAction SilentlyContinue)) {
        New-NetFirewallRule -DisplayName $RuleUdp -Direction Outbound -Action Block -Protocol UDP -RemotePort 853 | Out-Null
    }
    Write-Host "[OpenGuard DNS] Blocked outbound DoT port 853 (TCP+UDP) and preserved DHCP."
}
elseif ($Action -eq "Reset") {
    foreach ($nic in $adapters) {
        Set-DnsClientServerAddress -InterfaceIndex $nic.ifIndex -ResetServerAddresses
        Write-Host "[OpenGuard DNS] Interface '$($nic.Name)' -> Restored DHCP DNS"
    }
    Get-NetFirewallRule -DisplayName $RuleTcp -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    Get-NetFirewallRule -DisplayName $RuleUdp -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    Write-Host "[OpenGuard DNS] Removed DoT firewall rules and restored automatic DNS."
}

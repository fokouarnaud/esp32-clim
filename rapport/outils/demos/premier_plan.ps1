# Met au premier plan et agrandit la fenêtre d'un processus (console de démonstration filmée par OBS).
# Usage : powershell -File premier_plan.ps1 -ProcId <id>   (astuce ALT : Windows refuse sinon SetForegroundWindow)
param([int]$ProcId)
Add-Type @"
using System; using System.Runtime.InteropServices;
public class Fen {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
}
"@
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 40 -and $h -eq [IntPtr]::Zero; $i++) {
  Start-Sleep -Milliseconds 250
  $h = (Get-Process -Id $ProcId).MainWindowHandle
}
[Fen]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero); [Fen]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
[Fen]::ShowWindow($h, 3) | Out-Null
"premier plan : " + [Fen]::SetForegroundWindow($h)

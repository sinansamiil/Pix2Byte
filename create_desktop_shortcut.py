"""
create_desktop_shortcut.py
Creates a direct Desktop shortcut with the custom Pix2Byte logo icon on Windows.
Runs via pythonw.exe so no black terminal console window appears.
"""

import os
import sys
import subprocess


def create_shortcut():
    # Resolve paths
    project_dir = os.path.dirname(os.path.abspath(__file__))
    main_py = os.path.join(project_dir, "main.py")
    ico_path = os.path.join(project_dir, "assets", "pix2byte.ico")

    # Find pythonw.exe
    python_dir = os.path.dirname(sys.executable)
    pythonw_exe = os.path.join(python_dir, "pythonw.exe")
    if not os.path.exists(pythonw_exe):
        pythonw_exe = sys.executable

    # Desktop path
    desktop = os.path.expanduser(r"~\Desktop")
    shortcut_path = os.path.join(desktop, "Pix2Byte.lnk")

    # PowerShell command to create WScript.Shell shortcut
    ps_script = f"""
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut('{shortcut_path}')
$Shortcut.TargetPath = '{pythonw_exe}'
$Shortcut.Arguments = '"{main_py}"'
$Shortcut.WorkingDirectory = '{project_dir}'
$Shortcut.IconLocation = '{ico_path}'
$Shortcut.Description = 'Pix2Byte — OLED & Embedded Bitmap Dönüştürücü'
$Shortcut.Save()
Write-Host "Kısayol oluşturuldu: $Shortcut.FullName"
"""

    result = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"Başarılı: Masaüstü kısayolu oluşturuldu -> {shortcut_path}")
        return True
    else:
        print(f"Hata: {result.stderr}", file=sys.stderr)
        return False


if __name__ == "__main__":
    create_shortcut()

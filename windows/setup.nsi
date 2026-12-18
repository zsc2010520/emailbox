Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
Name "Emailbox 0.1.2"
OutFile "Emailbox-Setup-0.1.2-x64.exe"
InstallDir "$LOCALAPPDATA\SupAnchor\Emailbox"
SetCompressor /SOLID lzma
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\SupAnchorEmailbox"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\runtime\pythonw.exe"
!define MUI_FINISHPAGE_RUN_PARAMETERS "-I -B -X utf8 -m emailbox_settings"
!define MUI_FINISHPAGE_RUN_TEXT "打开邮箱设置"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK "需要 64 位 Windows。"
    Abort
  ${EndIf}
FunctionEnd

Section
  SetShellVarContext current
  SetOutPath "$INSTDIR\runtime"
  File /r "runtime\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\Emailbox.lnk" "$INSTDIR\runtime\pythonw.exe" "-I -B -X utf8 -m emailbox_settings"
  WriteRegStr HKCU "${REGKEY}" "DisplayName" "Emailbox"
  WriteRegStr HKCU "${REGKEY}" "DisplayVersion" "0.1.2"
  WriteRegStr HKCU "${REGKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${REGKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${REGKEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  SetOutPath "$TEMP"
  ClearErrors
  ExecWait '"$INSTDIR\runtime\pythonw.exe" -I -B -X utf8 -m emailbox_settings --uninstall' $0
  IfErrors warn
  StrCmp $0 0 clean
  warn:
    MessageBox MB_OK|MB_ICONEXCLAMATION "配置或凭据清理失败，请先检查 Codex 配置和 Windows 凭据管理器。" /SD IDOK
    SetErrorLevel 1
    Abort
  clean:
  Delete "$SMPROGRAMS\Emailbox.lnk"
  DeleteRegKey HKCU "${REGKEY}"
  !include "remove.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd

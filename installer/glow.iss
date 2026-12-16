; Inno Setup 6 script. Build with: python installer/build.py
; Per-user install (no admin): GLOW writes glow.json and its profiles next to GLOW.exe.

#ifndef AppVer
  #define AppVer "0.0.0"
#endif

[Setup]
AppId=GLOW
AppName=GLOW
AppVersion={#AppVer}
AppPublisher=Pablo Romero
AppPublisherURL=https://github.com/pablo29855/Glow
DefaultDirName={localappdata}\Programs\GLOW
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=GLOW-Setup
SetupIconFile=..\glow.ico
UninstallDisplayIcon={app}\GLOW.exe
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"

[Files]
; never a settings file left in dist by a test run: it would overwrite the user's on upgrade
Source: "..\dist\GLOW\*"; DestDir: "{app}"; Excludes: "glow.json,glow_profiles.json,glow.json.bak"; Flags: recursesubdirs ignoreversion createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\GLOW"; Filename: "{app}\GLOW.exe"
Name: "{userdesktop}\GLOW"; Filename: "{app}\GLOW.exe"; Tasks: desktopicon

[Registry]
; Written by the settings window ("start with Windows"); only removed here, never created.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "OpenClawGlow"; ValueType: none; Flags: uninsdeletevalue
; where the settings window remembers its size and place
Root: HKCU; Subkey: "Software\GLOW"; Flags: uninsdeletekeyifempty
Root: HKCU; Subkey: "Software\GLOW\GLOW"; Flags: uninsdeletekey

[Run]
Filename: "{app}\GLOW.exe"; Description: "Launch GLOW"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\GLOW.exe"; Parameters: "quit"; RunOnceId: "QuitGlow"; Flags: runhidden waituntilterminated

[UninstallDelete]
; settings and profiles the app saved; not part of the installed files
Type: files; Name: "{app}\glow.json"
Type: files; Name: "{app}\glow.json.bak"
Type: files; Name: "{app}\glow_profiles.json"
; the error log
Type: filesandordirs; Name: "{localappdata}\GLOW"

[Code]
// The running GLOW (1.x or 2.x) holds its files open. Its own `quit` closes it (2.x also
// closes a 1.x overlay) before the new files are copied over the old ones.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  if FileExists(ExpandConstant('{app}\GLOW.exe')) then
    Exec(ExpandConstant('{app}\GLOW.exe'), 'quit', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Result := '';
end;

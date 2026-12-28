; Inno Setup: the installer. It installs for one person and needs no administrator rights.
#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{6E0B7F0C-3B0E-4C57-9A43-6B1D5E2C8A71}
AppName=iPad Deck
AppVersion={#Version}
AppPublisher=iPad Deck
AppPublisherURL=https://github.com/tsh9l/ipad-deck
DefaultDirName={autopf}\iPad Deck
DefaultGroupName=iPad Deck
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=..\icon.ico
UninstallDisplayIcon={app}\iPad Deck.exe
WizardStyle=modern
UsePreviousTasks=no
Compression=lzma2
SolidCompression=yes
CloseApplications=no
OutputDir=..\dist
OutputBaseFilename=iPad-Deck-Setup-{#Version}

[Tasks]
Name: startup; Description: "Start the deck when I sign in to Windows (recommended)"
Name: desktop; Description: "Add a desktop icon"; Flags: unchecked

[InstallDelete]
; Left by "Start with Windows.bat" from the source version. Two decks can't run at once.
Type: files; Name: "{userstartup}\iPad Deck.bat"; Tasks: startup
Type: filesandordirs; Name: "{app}\_internal"
; Version 1.0 had more shortcuts. The app window does their work now.
Type: files; Name: "{group}\*.lnk"
Type: files; Name: "{userstartup}\iPad Deck.lnk"

[Files]
Source: "..\dist\iPad Deck\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\video-extension\*"; DestDir: "{app}\video-extension"; Flags: recursesubdirs ignoreversion
Source: "..\Add to Chrome.bat"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\iPad Deck"; Filename: "{app}\iPad Deck.exe"
Name: "{group}\Add iPad Deck to Chrome"; Filename: "{app}\Add to Chrome.bat"; IconFilename: "{app}\iPad Deck.exe"
Name: "{group}\Uninstall iPad Deck"; Filename: "{uninstallexe}"
Name: "{userdesktop}\iPad Deck"; Filename: "{app}\iPad Deck.exe"; Tasks: desktop

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "iPad Deck"; ValueData: """{app}\iPad Deck.exe"" --hidden"; Tasks: startup
; Task Manager keeps its own off switch. Ticking the box above clears it.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"; ValueType: none; ValueName: "iPad Deck"; Flags: deletevalue uninsdeletevalue; Tasks: startup
; Written by the app too, so it always goes when the app does.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "iPad Deck"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\iPad Deck.exe"; Description: "Start iPad Deck now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\iPad Deck.exe"; Parameters: "--stop --quiet"; RunOnceId: "Stop"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\iPad Deck.exe')) then
    Exec(ExpandConstant('{app}\iPad Deck.exe'), '--stop --quiet', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

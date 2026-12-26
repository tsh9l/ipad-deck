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
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\iPad Deck.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=no
OutputDir=..\dist
OutputBaseFilename=iPad-Deck-Setup-{#Version}

[Tasks]
Name: startup; Description: "Start the deck when I sign in to Windows"
Name: desktop; Description: "Add a desktop icon"; Flags: unchecked

[InstallDelete]
; Left by "Start with Windows.bat" from the source version. Two decks can't run at once.
Type: files; Name: "{userstartup}\iPad Deck.bat"; Tasks: startup
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\iPad Deck\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\video-extension\*"; DestDir: "{app}\video-extension"; Flags: recursesubdirs ignoreversion
Source: "..\Add to Chrome.bat"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\iPad Deck"; Filename: "{app}\iPad Deck.exe"
Name: "{group}\Show iPad address"; Filename: "{app}\iPad Deck.exe"; Parameters: "--address"
Name: "{group}\iPad Deck settings"; Filename: "{app}\iPad Deck.exe"; Parameters: "--settings"
Name: "{group}\Add iPad Deck to Chrome"; Filename: "{app}\Add to Chrome.bat"; IconFilename: "{app}\iPad Deck.exe"
Name: "{group}\Stop iPad Deck"; Filename: "{app}\iPad Deck.exe"; Parameters: "--stop"
Name: "{group}\Uninstall iPad Deck"; Filename: "{uninstallexe}"
Name: "{userdesktop}\iPad Deck"; Filename: "{app}\iPad Deck.exe"; Tasks: desktop
Name: "{userstartup}\iPad Deck"; Filename: "{app}\iPad Deck.exe"; Tasks: startup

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

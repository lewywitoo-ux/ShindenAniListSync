#ifndef MyAppVersion
  #define MyAppVersion "2.0.0"
#endif

[Setup]
AppId={{8D6B9E3A-6A52-4E21-9A2F-4B9E27B01C77}
AppName=ShindenAniListSync
AppVersion={#MyAppVersion}
AppPublisher=lewywitoo-ux
AppPublisherURL=https://github.com/lewywitoo-ux/ShindenAniListSync
AppSupportURL=https://github.com/lewywitoo-ux/ShindenAniListSync/issues
AppUpdatesURL=https://github.com/lewywitoo-ux/ShindenAniListSync/releases
DefaultDirName={autopf}\ShindenAniListSync
DefaultGroupName=ShindenAniListSync
UninstallDisplayIcon={app}\ShindenAniListSync.exe
SetupIconFile=..\..\app_icon.ico
LicenseFile=..\..\LICENSE
OutputDir=..\..\release-out
OutputBaseFilename=ShindenAniListSync-Setup-{#MyAppVersion}-win-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
MinVersion=10.0

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\dist\ShindenAniListSync.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\app_icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\ShindenAniListSync"; Filename: "{app}\ShindenAniListSync.exe"; IconFilename: "{app}\app_icon.ico"
Name: "{autodesktop}\ShindenAniListSync"; Filename: "{app}\ShindenAniListSync.exe"; IconFilename: "{app}\app_icon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\ShindenAniListSync.exe"; Description: "{cm:LaunchProgram,ShindenAniListSync}"; Flags: nowait postinstall skipifsilent

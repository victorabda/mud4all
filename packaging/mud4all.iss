; Instalador do MUD4all (Inno Setup 6.3 ou mais novo).
; Normal: Windows 10 e 11. Com /DLegacy: Windows 7 SP1, 8 e 8.1 (experimental).
; Com /DLegacy /DX86: Windows de 32 bits, do 7 SP1 ao 10 (experimental).
; Use packaging\build_windows.py, que gera o programa e passa a versão.

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

#ifdef Legacy
  #define MinWindows "6.1sp1"
#else
  #define MinWindows "10.0"
#endif

#ifdef X86
  #define FileSuffix "-Windows-32bits"
#else
  #ifdef Legacy
    #define FileSuffix "-Windows7-8"
  #else
    #define FileSuffix ""
  #endif
#endif

[Setup]
; Identifica o programa nas atualizações. Não mude.
AppId={{7C1E4B0A-3F6D-4E58-9A2B-D4C81F5E6A93}
AppName=MUD4all
AppVersion={#AppVersion}
AppPublisher=BrMUD Engine
DefaultDirName={autopf}\MUD4all
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
MinVersion={#MinWindows}
; O de 32 bits instala em qualquer Windows; os outros, só no de 64 bits.
#ifndef X86
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#endif
LicenseFile=..\LICENSE
SetupIconFile=..\mud4all\assets\icon.ico
UninstallDisplayIcon={app}\MUD4all.exe
OutputDir=..\dist
OutputBaseFilename=MUD4all-Setup-{#AppVersion}{#FileSuffix}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Evita que bibliotecas de uma versão anterior sobrem na atualização
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\MUD4all\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
; A GPL pede que a licença acompanhe o programa.
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\EXCEPTION.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD-PARTY.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\MUD4all"; Filename: "{app}\MUD4all.exe"
Name: "{autodesktop}\MUD4all"; Filename: "{app}\MUD4all.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MUD4all.exe"; Description: "{cm:LaunchProgram,MUD4all}"; Flags: nowait postinstall skipifsilent

[CustomMessages]
pt.DeleteData=Apagar também seus mundos, senhas, scripts, sons e logs?%n%nSe você pretende instalar o MUD4all de novo, escolha Não.%n%nPasta: %1
es.DeleteData=¿Borrar también sus mundos, contraseñas, scripts, sonidos y registros?%n%nSi piensa volver a instalar MUD4all, elija No.%n%nCarpeta: %1
en.DeleteData=Also delete your worlds, passwords, scripts, sounds and logs?%n%nIf you plan to install MUD4all again, choose No.%n%nFolder: %1

[Code]
{ Depois de remover o programa, pergunta se apaga os dados do jogador. O padrão é Não,
  e uma desinstalação silenciosa nunca apaga. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Folder: String;
begin
  if CurUninstallStep <> usPostUninstall then
    Exit;
  Folder := ExpandConstant('{userappdata}\mud4all');
  if not DirExists(Folder) then
    Exit;
  if SuppressibleMsgBox(FmtMessage(CustomMessage('DeleteData'), [Folder]),
                        mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
    DelTree(Folder, True, True, True);
end;

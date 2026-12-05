/* Desde Visual Studio x64 Native Tools:
   cl /nologo /O1 /GS- BodegaWOM.c /link /entry:iniciar /subsystem:windows /out:BodegaWOM.exe kernel32.lib shell32.lib user32.lib
   El ejecutable se distribuye junto a Abrir_bodega.cmd. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shellapi.h>

static WCHAR carpeta[32768];
static WCHAR script[32768];
static const WCHAR nombre[] = L"Abrir_bodega.cmd";

void WINAPI iniciar(void) {
    DWORD largo = GetModuleFileNameW(NULL, carpeta, 32768);
    if (largo && largo < 32768) {
        DWORD i = largo;
        while (i && carpeta[i - 1] != L'\\') --i;
        if (i && i + sizeof(nombre) / sizeof(nombre[0]) <= 32768) {
            carpeta[i] = 0;
            for (DWORD j = 0; j < i; ++j) script[j] = carpeta[j];
            for (DWORD j = 0; j < sizeof(nombre) / sizeof(nombre[0]); ++j)
                script[i + j] = nombre[j];
            if ((INT_PTR)ShellExecuteW(NULL, L"open", script, NULL, carpeta, SW_SHOWNORMAL) > 32)
                ExitProcess(0);
        }
    }
    MessageBoxW(NULL, L"Extrae el proyecto completo y comprueba que Abrir_bodega.cmd esté junto al ejecutable.",
                L"Bodega WOM", MB_OK | MB_ICONERROR);
    ExitProcess(1);
}

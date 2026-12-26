@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "receiver\sdk.c" goto missing
if not exist "join\blood0.res" goto missing

set "flags=/NOLOGO /MACHINE:X64 /SUBSYSTEM:CONSOLE /NODEFAULTLIB:libcmt /STACK:8388608 /OPT:REF /OPT:ICF /MANIFEST:NO /INCREMENTAL:NO"
set "runtime=kernel32.lib synchronization.lib bcrypt.lib ws2_32.lib legacy_stdio_definitions.lib msvcrt.lib ucrt.lib vcruntime.lib"
cl /nologo /c /O2 /MD /std:c11 /Fo"receiver\sdk.obj" "receiver\sdk.c" || goto failed
link %flags% /OUT:scubadive-link.exe receiver\*.obj receiver\blood0.res %runtime% shell32.lib ole32.lib oleaut32.lib uuid.lib user32.lib advapi32.lib wtsapi32.lib || goto failed
link %flags% /OUT:join.exe join\*.obj join\blood0.res %runtime% || goto failed
echo Built scubadive-link.exe and join.exe in the link bundle.
popd
exit /b 0

:missing
echo Run the copy of build-windows.cmd inside the bundle produced by build-windows.sh. 1>&2
:failed
popd
exit /b 1

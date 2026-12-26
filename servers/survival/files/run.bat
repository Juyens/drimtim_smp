@echo off
setlocal
cd /d "%~dp0"

set "JAR=paper-26.2-135.jar"
rem Minecraft 26.2 does not start with an older version.
set "JAVA_VERSION=25"
set "JAVA_EXE="

call :findJava %JAVA_VERSION%

if not defined JAVA_EXE (
    echo Java %JAVA_VERSION% was not found. Install it from https://adoptium.net
    pause
    exit /b 1
)

echo Using Java %JAVA_VERSION%: %JAVA_EXE%
"%JAVA_EXE%" -Xms4096M -Xmx4096M -XX:+AlwaysPreTouch -XX:+DisableExplicitGC -XX:+PerfDisableSharedMem -XX:+UnlockExperimentalVMOptions -XX:+UseG1GC -XX:G1HeapRegionSize=8M -XX:G1MaxNewSizePercent=40 -XX:G1MixedGCCountTarget=4 -XX:G1MixedGCLiveThresholdPercent=90 -XX:G1NewSizePercent=30 -XX:G1RSetUpdatingPauseTimePercent=5 -XX:G1ReservePercent=20 -XX:InitiatingHeapOccupancyPercent=15 -XX:MaxTenuringThreshold=1 -XX:SurvivorRatio=32 -XX:+UseCompactObjectHeaders -Dusing.aikars.flags=https://mcflags.emc.gs -Daikars.new.flags=true -jar "%JAR%" --nogui

pause
exit /b

:findJava
for /f "delims=" %%J in ('where java 2^>nul') do call :checkJava %1 "%%~J"
if defined JAVA_HOME call :checkJava %1 "%JAVA_HOME%\bin\java.exe"
for /d %%D in ("%ProgramFiles%\Eclipse Adoptium\*" "%ProgramFiles%\Java\*" "%ProgramFiles%\Microsoft\jdk*" "%ProgramFiles%\Zulu\*" "%ProgramFiles%\Amazon Corretto\*" "%USERPROFILE%\.jdks\*") do call :checkJava %1 "%%~D\bin\java.exe"
exit /b

:checkJava
if defined JAVA_EXE exit /b
if not exist "%~2" exit /b
"%~2" -version 2>&1 | findstr /r /c:"version .%1[^0-9]" >nul
if errorlevel 1 exit /b
set "JAVA_EXE=%~2"
exit /b

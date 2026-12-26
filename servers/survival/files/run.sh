#!/bin/sh
cd "$(dirname "$0")" || exit 1

JAR="paper-26.2-135.jar"
# Minecraft 26.2 does not start with an older version.
JAVA_VERSION=25

JAVA_EXE=""

check_java() {
	[ -z "$JAVA_EXE" ] && [ -x "$1" ] || return 0
	if "$1" -version 2>&1 | grep -q "version \"$JAVA_VERSION[^0-9]"; then
		JAVA_EXE="$1"
	fi
}

[ -n "$JAVA_HOME" ] && check_java "$JAVA_HOME/bin/java"
check_java "$(command -v java)"
for folder in /usr/lib/jvm/* /usr/java/* /opt/java/* /opt/jdk* "$HOME"/.sdkman/candidates/java/* "$HOME"/.jdks/*; do
	check_java "$folder/bin/java"
done

if [ -z "$JAVA_EXE" ]; then
	echo "Java $JAVA_VERSION was not found. Install it from https://adoptium.net or with your package manager" >&2
	exit 1
fi

echo "Using Java $JAVA_VERSION: $JAVA_EXE"
exec "$JAVA_EXE" -Xms4096M -Xmx4096M -XX:+AlwaysPreTouch -XX:+DisableExplicitGC -XX:+PerfDisableSharedMem -XX:+UnlockExperimentalVMOptions -XX:+UseG1GC -XX:G1HeapRegionSize=8M -XX:G1MaxNewSizePercent=40 -XX:G1MixedGCCountTarget=4 -XX:G1MixedGCLiveThresholdPercent=90 -XX:G1NewSizePercent=30 -XX:G1RSetUpdatingPauseTimePercent=5 -XX:G1ReservePercent=20 -XX:InitiatingHeapOccupancyPercent=15 -XX:MaxTenuringThreshold=1 -XX:SurvivorRatio=32 -XX:+UseCompactObjectHeaders -Dusing.aikars.flags=https://mcflags.emc.gs -Daikars.new.flags=true -jar "$JAR" --nogui

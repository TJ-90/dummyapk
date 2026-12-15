#!/usr/bin/env bash
set -euo pipefail

image=$1
expected_page_size=$2
export ANDROID_AVD_HOME="$RUNNER_TEMP/avd"
mkdir -p "$ANDROID_AVD_HOME"
name="smoke-$expected_page_size"
avdmanager create avd -n "$name" -k "$image" -d pixel
emulator="$ANDROID_HOME/emulator/emulator"
"$emulator" -list-avds | grep -Fx "$name"
"$emulator" -avd "$name" -no-window -no-audio \
  -no-snapshot -no-boot-anim -gpu software -no-metrics -accel on &
emulator_pid=$!
trap 'adb emu kill || kill "$emulator_pid" || true; wait "$emulator_pid" || true' EXIT
for attempt in {1..120}; do
  if ! kill -0 "$emulator_pid" 2>/dev/null; then
    echo "Emulator exited before boot"
    exit 1
  fi
  if [[ "$(adb shell getprop sys.boot_completed 2>/dev/null)" == 1 ]]; then break; fi
  sleep 2
done
test "$(adb shell getprop sys.boot_completed)" = 1
page_size=$(adb shell getconf PAGE_SIZE 2>/dev/null ||
  adb shell cat /proc/self/smaps | awk '/^KernelPageSize:/ && !seen++ {print $2 * 1024}')
echo "Android page size $page_size"
test "$page_size" = "$expected_page_size"
adb shell input keyevent 82

adb install g8-test.apk
for pass in fresh reinstall; do
  echo "Checking $pass"
  if [[ "$pass" == reinstall ]]; then adb install -r g8-test.apk; fi
  adb shell am start -W -S -n com.a4a.g8invoicing/.MainActivity
  sleep 8
  adb shell dumpsys activity activities | grep -E '(topResumedActivity|mResumedActivity).*com\.a4a\.g8invoicing/\.MainActivity'
  adb shell pidof com.a4a.g8invoicing
done

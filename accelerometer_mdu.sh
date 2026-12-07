#!/usr/bin/env bash
# Inspect the MDU accelerometer and any readable IIO acceleration axes.
shopt -s nullglob
host=$(hostname -s) || exit 1
kernel=$(uname -r) || exit 1
printf 'Computer: %s\nKernel: %s\n' "$host" "$kernel"
if [[ ${host,,} != mdu ]]; then
    echo 'Run this accelerometer check on MDU.' >&2
    exit 1
fi

device=/sys/bus/i2c/devices/3-0018
if [[ -d $device ]]; then
    printf 'I2C device: %s\n' "${device##*/}"
    for field in name modalias; do
        [[ -r $device/$field ]] && printf '%s: %s\n' "$field" "$(cat "$device/$field")"
    done
    if driver=$(readlink "$device/driver"); then
        printf 'Driver: %s\n' "${driver##*/}"
    else
        echo 'Driver: unbound'
    fi
else
    echo 'The previously observed I2C device 3-0018 is absent.'
fi
printf '\n=== Kernel configuration ===\n'
if [[ -r /proc/config.gz ]]; then
    zcat /proc/config.gz | grep -Ei 'BMI08|BMG160' || true
elif [[ -r /boot/config-$kernel ]]; then
    grep -Ei 'BMI08|BMG160' "/boot/config-$kernel" || true
else
    echo 'Kernel configuration unavailable'
fi
printf '\n=== Accelerometer readings ===\n'
echo 'Keep the robot stationary.'
found=0
for iio in /sys/bus/iio/devices/iio:device*; do
    for axis in x y z; do
        for suffix in raw input; do
            file="$iio/in_accel_${axis}_${suffix}"
            if [[ -r $file ]] && value=$(cat "$file"); then
                printf '%s: %s\n' "$file" "$value"
                found=1
            fi
        done
    done
done
if (( ! found )); then
    echo 'UNVERIFIED: no readable IIO accelerometer axes found.'
    exit 1
fi
echo 'Readings shown above; verify their units and expected values for this sensor.'

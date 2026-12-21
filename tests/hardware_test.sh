#!/bin/bash
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
fail=0; check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }

machine() {
    local root="$T/$1" n=0 d; shift
    local cpu=$1 bat=$2; shift 2
    mkdir -p "$root/proc" "$root/sys/bus/pci/devices" "$root/sys/class/power_supply"
    printf 'processor\t: 0\nvendor_id\t: %s\n' "$cpu" > "$root/proc/cpuinfo"
    [ "$bat" = yes ] && mkdir "$root/sys/class/power_supply/BAT0"
    mkdir -p "$root/etc"; touch "$root/etc/mkinitcpio.conf"
    for d in "$@"; do
        local dir="$root/sys/bus/pci/devices/0000:0$n:00.0"; n=$((n + 1))
        mkdir -p "$dir"
        IFS=: read -r v dev class <<< "$d"
        echo "0x$v" > "$dir/vendor"; echo "0x$dev" > "$dir/device"; echo "0x$class" > "$dir/class"
    done
}
on() {
    local root="$T/$1"; shift
    local env=(); while [ "$1" != -- ]; do env+=("$1"); shift; done; shift
    env SYSROOT="$root" "${env[@]}" bash -c '. "$0/scripts/hardware.sh"; "$@"' "$REPO" "$@" 2>&1 | tr '\n' ' ' | sed 's/ $//'
}

machine laptop   GenuineIntel yes 8086:46a3:030000 10de:28a0:030000 8086:51f0:028000
machine ryzen    AuthenticAMD no  1002:73df:030000
machine pascal   GenuineIntel no  10de:1c03:030000
machine igpu     GenuineIntel yes 8086:9a49:030000
machine kepler   AuthenticAMD no  10de:1184:030000
machine amdnv    AuthenticAMD yes 1002:1638:030000 10de:2520:030200

check "intel cpu"                  '[ "$(on laptop -- cpu_vendor)" = intel ]'
check "amd cpu"                    '[ "$(on ryzen -- cpu_vendor)" = amd ]'
check "only display devices count" '[ "$(on laptop -- gpus)" = "intel 46a3 nvidia 28a0" ]'
check "3d controller is a gpu too" '[ "$(on amdnv -- gpus)" = "amd 1638 nvidia 2520" ]'
check "battery means laptop"       '[ "$(on laptop -- eval "is_laptop && echo yes")" = yes ] && [ -z "$(on ryzen -- eval "is_laptop && echo yes")" ]'

check "rtx 40 -> open modules"     '[ "$(on laptop -- nvidia_driver 28a0)" = open ]'
check "gtx 16 -> open modules"     '[ "$(on laptop -- nvidia_driver 1f99)" = open ]'
check "gtx 10 -> 580xx"            '[ "$(on laptop -- nvidia_driver 1c03)" = 580xx ]'
check "gtx 9 -> 580xx"             '[ "$(on laptop -- nvidia_driver 13c2)" = 580xx ]'
check "gtx 7 -> nouveau"           '[ "$(on laptop -- nvidia_driver 1184)" = nouveau ]'

has() { case " $1 " in *" $2 "*) return 0;; esac; return 1; }
P=$(on laptop KERNELS=linux MULTILIB=1 -- hardware_packages)
check "hybrid laptop: stock kernel gets nvidia-open" 'has "$P" "pacman:nvidia-open" && ! has "$P" "pacman:nvidia-open-dkms"'
check "hybrid laptop: both gpus, prime, microcode"  'has "$P" "pacman:vulkan-intel" && has "$P" "pacman:nvidia-prime" && has "$P" "pacman:intel-ucode" && has "$P" "pacman:nvidia-utils"'
check "multilib on: 32-bit libs"   'has "$P" "pacman:lib32-nvidia-utils"'
P=$(on laptop KERNELS=linux MULTILIB=0 -- hardware_packages)
check "multilib off: no 32-bit libs" '! echo "$P" | grep -q lib32'
P=$(on laptop KERNELS=linux-lts MULTILIB=0 -- hardware_packages)
check "lts kernel gets nvidia-open-lts" 'has "$P" "pacman:nvidia-open-lts"'
P=$(on laptop KERNELS="linux linux-zen" MULTILIB=0 -- hardware_packages)
check "other kernels get dkms and headers" 'has "$P" "pacman:nvidia-open-dkms" && has "$P" "pacman:linux-headers" && has "$P" "pacman:linux-zen-headers"'

P=$(on ryzen KERNELS=linux MULTILIB=1 -- hardware_packages)
check "amd box: radeon, amd microcode, nothing from nvidia" 'has "$P" "pacman:vulkan-radeon" && has "$P" "pacman:amd-ucode" && ! echo "$P" | grep -q nvidia'
P=$(on pascal KERNELS=linux MULTILIB=1 -- hardware_packages)
check "gtx 10: legacy driver from aur with headers" 'has "$P" "aur:nvidia-580xx-dkms" && has "$P" "aur:nvidia-580xx-utils" && has "$P" "pacman:linux-headers" && ! has "$P" "pacman:nvidia-open"'
check "single gpu: no prime"       '! has "$P" "pacman:nvidia-prime"'
P=$(on kepler KERNELS=linux MULTILIB=0 -- hardware_packages)
check "old card: nouveau only"     'has "$P" "pacman:vulkan-nouveau" && ! echo "$P" | grep -qE "nvidia-(open|580|utils)"'
P=$(on igpu KERNELS=linux MULTILIB=0 -- hardware_packages)
check "intel only: no nvidia"      'has "$P" "pacman:intel-media-driver" && ! echo "$P" | grep -q nvidia'
P=$(on pascal KERNELS=linux MULTILIB=0 NVIDIA_DRIVER=nouveau -- hardware_packages)
check "driver can be forced"       'has "$P" "pacman:vulkan-nouveau" && ! echo "$P" | grep -q 580xx'

check "hook target: stock"         '[ "$(on laptop KERNELS=linux -- nvidia_module_package)" = nvidia-open ]'
check "hook target: legacy"        '[ "$(on pascal KERNELS=linux -- nvidia_module_package)" = nvidia-580xx-dkms ]'
check "hook target: none without the proprietary driver" '[ -z "$(on kepler KERNELS=linux -- nvidia_module_package)" ] && [ -z "$(on ryzen KERNELS=linux -- nvidia_module_package)" ]'

H=$(mktemp -d)
out=$(SYSROOT="$T/ryzen" KERNELS=linux MULTILIB=0 HOME="$H" timeout 20 "$REPO/install.sh" --dry-run 2>&1 </dev/null); rc=$?
check "dry run works"              '[ $rc -eq 0 ]'
check "dry run touches nothing"    '[ -z "$(ls -A "$H")" ]'
check "amd box is not offered nvidia configs" '! echo "$out" | grep -q "modprobe.d/nvidia"'
check "amd box gets its packages"  'echo "$out" | grep -q "vulkan-radeon"'
out=$(SYSROOT="$T/laptop" KERNELS=linux MULTILIB=1 HOME="$H" timeout 20 "$REPO/install.sh" --dry-run 2>&1 </dev/null)
check "nvidia laptop is offered nvidia configs" 'echo "$out" | grep -q "modprobe.d/nvidia.conf"'
check "hook is written for the installed module" 'echo "$out" | grep -q "Target=nvidia-open" && echo "$out" | grep -q "Target=linux\$" && ! echo "$out" | grep -q "@"'
out=$(SYSROOT="$T/laptop" KERNELS=linux MULTILIB=1 HOME="$H" timeout 20 "$REPO/install.sh" --dry-run --no-packages --no-system 2>&1 </dev/null)
check "packages and system steps can be skipped" '! echo "$out" | grep -qE "pacman -S|modprobe.d"'
rm -rf "$H"

exit $fail

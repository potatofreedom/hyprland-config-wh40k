#!/bin/bash

SYSROOT="${SYSROOT:-}"

cpu_vendor() {
    case "$(grep -m1 '^vendor_id' "$SYSROOT/proc/cpuinfo" 2>/dev/null)" in
        *GenuineIntel*) echo intel ;;
        *AuthenticAMD*) echo amd ;;
        *)              echo other ;;
    esac
}

gpus() {
    local dir class vendor device name
    for dir in "$SYSROOT"/sys/bus/pci/devices/*; do
        read -r class 2>/dev/null < "$dir/class" || continue
        [[ $class == 0x03* ]] || continue
        read -r vendor < "$dir/vendor"
        read -r device < "$dir/device"
        case $vendor in
            0x10de) name=nvidia ;;
            0x8086) name=intel ;;
            0x1002) name=amd ;;
            *)      name=other ;;
        esac
        echo "$name ${device#0x}"
    done
}

is_laptop() {
    compgen -G "$SYSROOT/sys/class/power_supply/BAT*" > /dev/null
}

nvidia_driver() {
    local id=$((16#$1))
    if   ((id >= 0x1e00)); then echo open
    elif ((id >= 0x1340)); then echo 580xx
    else                        echo nouveau
    fi
}

installed_kernels() {
    if [ -n "${KERNELS+x}" ]; then
        echo "$KERNELS"
    else
        pacman -Qq linux linux-lts linux-zen linux-hardened 2>/dev/null | tr '\n' ' '
    fi
}

has_multilib() {
    if [ -n "${MULTILIB+x}" ]; then
        [ "$MULTILIB" = 1 ]
    else
        grep -q '^\[multilib\]' /etc/pacman.conf 2>/dev/null
    fi
}

nvidia_choice() {
    local id
    id=$(gpus | awk '$1 == "nvidia" { print $2; exit }')
    [ -n "$id" ] || return 0
    echo "${NVIDIA_DRIVER:-$(nvidia_driver "$id")}"
}

nvidia_module_package() {
    local kernels
    kernels=$(installed_kernels | xargs)
    case "$(nvidia_choice)" in
        open)
            case "$kernels" in
                linux)     echo nvidia-open ;;
                linux-lts) echo nvidia-open-lts ;;
                *)         echo nvidia-open-dkms ;;
            esac ;;
        580xx) echo nvidia-580xx-dkms ;;
    esac
}

hardware_packages() {
    local kernels choice module lib32=0 count k
    kernels=$(installed_kernels)
    choice=$(nvidia_choice)
    module=$(nvidia_module_package)
    count=$(gpus | wc -l)
    has_multilib && lib32=1

    {
        case "$(cpu_vendor)" in
            intel) echo pacman:intel-ucode ;;
            amd)   echo pacman:amd-ucode ;;
        esac

        if gpus | grep -q '^intel '; then
            echo pacman:mesa; echo pacman:vulkan-intel; echo pacman:intel-media-driver
            ((lib32)) && echo pacman:lib32-vulkan-intel
        fi
        if gpus | grep -q '^amd '; then
            echo pacman:mesa; echo pacman:vulkan-radeon
            ((lib32)) && echo pacman:lib32-vulkan-radeon
        fi

        case "$choice" in
            open)
                echo "pacman:$module"
                echo pacman:nvidia-utils; echo pacman:nvidia-settings; echo pacman:libva-nvidia-driver
                ((lib32)) && echo pacman:lib32-nvidia-utils
                ;;
            580xx)
                echo aur:nvidia-580xx-dkms; echo aur:nvidia-580xx-utils; echo pacman:libva-nvidia-driver
                ((lib32)) && echo aur:lib32-nvidia-580xx-utils
                ;;
            nouveau)
                echo pacman:mesa; echo pacman:vulkan-nouveau
                ;;
        esac
        if [[ $module == *dkms ]]; then
            for k in $kernels; do echo "pacman:$k-headers"; done
        fi
        if [ -n "$module" ] && ((count > 1)); then
            echo pacman:nvidia-prime
        fi
    } | awk '!seen[$0]++'
}

#!/bin/bash

RED="\033[0;31m"
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
BLUE="\033[0;34m"
CYAN="\033[0;36m"
MAGENTA="\033[0;35m"
BOLD="\033[1m"
RESET="\033[0m"

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_DIR="$BASE_DIR/config"
CONFIG_FILE="$CONFIG_DIR/linux_guardian.conf"
LOGS_DIR="$BASE_DIR/logs"
LOG_FILE="$LOGS_DIR/linux_guardian.log"
REPORTS_DIR="$BASE_DIR/reports"
DEFAULT_BACKUP_DIR="$BASE_DIR/backups"
DEFAULT_PROTECTED_DIR="$BASE_DIR/test_data"

BACKUP_DIR="$DEFAULT_BACKUP_DIR"
PROTECTED_DIR="$DEFAULT_PROTECTED_DIR"
AUTO_BACKUP_ENABLED="false"
BACKUP_INTERVAL="30"
LAST_BACKUP="Never"

init_system() {
    mkdir -p "$CONFIG_DIR"
    mkdir -p "$DEFAULT_BACKUP_DIR"
    mkdir -p "$REPORTS_DIR"
    mkdir -p "$LOGS_DIR"
    mkdir -p "$DEFAULT_PROTECTED_DIR"

    if [ ! -f "$CONFIG_FILE" ]; then
        save_config
    else
        load_config
    fi

    if [ ! -f "$LOG_FILE" ]; then
        touch "$LOG_FILE"
        log_activity "Linux Guardian initialized."
    fi
}

load_config() {
    if [ -f "$CONFIG_FILE" ]; then
        while IFS="=" read -r key value; do
            [[ "$key" =~ ^#.*$ ]] && continue
            [ -z "$key" ] && continue

            value=$(echo "$value" | tr -d \" | tr -d "'")

            case "$key" in
                BACKUP_DIR) BACKUP_DIR="$value" ;;
                PROTECTED_DIR) PROTECTED_DIR="$value" ;;
                AUTO_BACKUP_ENABLED) AUTO_BACKUP_ENABLED="$value" ;;
                BACKUP_INTERVAL) BACKUP_INTERVAL="$value" ;;
                LAST_BACKUP) LAST_BACKUP="$value" ;;
            esac
        done < "$CONFIG_FILE"
    fi

    [ -z "$BACKUP_DIR" ] && BACKUP_DIR="$DEFAULT_BACKUP_DIR"
    [ -z "$PROTECTED_DIR" ] && PROTECTED_DIR="$DEFAULT_PROTECTED_DIR"
    [ -z "$BACKUP_INTERVAL" ] && BACKUP_INTERVAL="30"
    [ -z "$AUTO_BACKUP_ENABLED" ] && AUTO_BACKUP_ENABLED="false"
    [ -z "$LAST_BACKUP" ] && LAST_BACKUP="Never"
}

save_config() {
    mkdir -p "$(dirname "$CONFIG_FILE")"
    cat << CFG_DATA > "$CONFIG_FILE"
BACKUP_DIR="$BACKUP_DIR"
PROTECTED_DIR="$PROTECTED_DIR"
AUTO_BACKUP_ENABLED="$AUTO_BACKUP_ENABLED"
BACKUP_INTERVAL="$BACKUP_INTERVAL"
LAST_BACKUP="$LAST_BACKUP"
CFG_DATA
}

log_activity() {
    local message="$1"
    local timestamp
    timestamp=$(date "+%Y-%m-%d %H:%M:%S")
    mkdir -p "$LOGS_DIR"
    echo "$timestamp - $message" >> "$LOG_FILE"
}

print_header() {
    local title="$1"
    clear
    echo -e "${CYAN}======================================================${RESET}"
    echo -e "${BOLD}${BLUE} LINUX GUARDIAN - System Health & File Protection${RESET}"
    echo -e "${CYAN}======================================================${RESET}"
    echo -e "${YELLOW}>>> ${title}${RESET}"
    echo -e "${CYAN}------------------------------------------------------${RESET}"
    echo ""
}

pause_screen() {
    echo ""
    echo -e "${CYAN}------------------------------------------------------${RESET}"
    read -rp "Press [Enter] to return..." dummy
}

system_health_monitor() {
    print_header "1. SYSTEM HEALTH MONITOR"

    local os_name
    if [ -f /etc/os-release ]; then
        os_name=$(grep -E "^PRETTY_NAME=" /etc/os-release | cut -d= -f2 | tr -d \")
    else
        os_name=$(uname -s)
    fi
    local kernel_ver
    kernel_ver=$(uname -r)
    local arch
    arch=$(uname -m)
    local uptime_info
    uptime_info=$(uptime -p 2>/dev/null || uptime)

    echo -e "${BOLD}Operating System:${RESET}  $os_name ($arch)"
    echo -e "${BOLD}Kernel Version:${RESET}    $kernel_ver"
    echo -e "${BOLD}System Uptime:${RESET}     $uptime_info"
    echo ""

    echo -e "${BOLD}${BLUE}[ Memory Usage ]${RESET}"
    local mem_total
    mem_total=$(free -m | awk '/^Mem:/ {print $2}')
    local mem_used
    mem_used=$(free -m | awk '/^Mem:/ {print $3}')
    local mem_free
    mem_free=$(free -m | awk '/^Mem:/ {print $4}')
    local mem_avail
    mem_avail=$(free -m | awk '/^Mem:/ {print $7}')
    local mem_pct=0
    if [[ "$mem_total" =~ ^[0-9]+$ ]] && [ "$mem_total" -gt 0 ]; then
        mem_pct=$(( (mem_used * 100) / mem_total ))
    fi

    echo "  Total Memory:     ${mem_total} MB"
    echo "  Used Memory:      ${mem_used} MB (${mem_pct}%)"
    echo "  Free Memory:      ${mem_free} MB"
    echo "  Available Memory: ${mem_avail} MB"

    if [ "$mem_pct" -ge 80 ]; then
        echo -e "  Memory Status:    ${RED}High Usage (Warning)${RESET}"
    else
        echo -e "  Memory Status:    ${GREEN}Normal${RESET}"
    fi
    echo ""

    echo -e "${BOLD}${BLUE}[ Disk Usage (Root Partition /) ]${RESET}"
    local disk_total
    disk_total=$(df -h / | awk 'NR==2 {print $2}')
    local disk_used
    disk_used=$(df -h / | awk 'NR==2 {print $3}')
    local disk_avail
    disk_avail=$(df -h / | awk 'NR==2 {print $4}')
    local disk_pct_str
    disk_pct_str=$(df -h / | awk 'NR==2 {print $5}')
    local disk_pct
    disk_pct=$(echo "$disk_pct_str" | tr -d "%")

    echo "  Total Size:       $disk_total"
    echo "  Used Space:       $disk_used ($disk_pct_str)"
    echo "  Available Space:  $disk_avail"

    if [[ "$disk_pct" =~ ^[0-9]+$ ]] && [ "$disk_pct" -ge 80 ]; then
        echo -e "  Disk Status:      ${RED}High Disk Usage (Warning)${RESET}"
    else
        echo -e "  Disk Status:      ${GREEN}Healthy${RESET}"
    fi

    log_activity "System health checked (Disk: ${disk_pct_str}, Mem: ${mem_pct}%)"
    pause_screen
}

file_analyzer() {
    print_header "2. FILE ANALYZER"

    echo "Enter directory path to analyze (or press Enter for current directory):"
    read -rp "Directory: " target_dir

    if [ -z "$target_dir" ]; then
        target_dir="."
    fi

    target_dir="${target_dir/#\~/$HOME}"

    if [ ! -d "$target_dir" ]; then
        echo ""
        echo -e "${RED}Error: Directory '$target_dir' does not exist.${RESET}"
        log_activity "File analysis failed - Directory '$target_dir' not found"
        pause_screen
        return
    fi

    local abs_dir
    abs_dir="$(cd "$target_dir" && pwd)"
    echo ""
    echo -e "${BOLD}Analyzing Directory:${RESET} $abs_dir"
    echo -e "${CYAN}----------------------------------------------------------------------${RESET}"
    printf "%-30s | %-14s | %-10s | %-12s\n" "Name" "Type" "Size" "Permissions"
    echo -e "${CYAN}----------------------------------------------------------------------${RESET}"

    local file_count=0
    local dir_count=0
    local hidden_count=0
    local other_count=0

    shopt -s nullglob dotglob
    for item in "$abs_dir"/*; do
        local item_name
        item_name=$(basename "$item")

        [ "$item_name" = "." ] && continue
        [ "$item_name" = ".." ] && continue

        if [[ "$item_name" == .* ]]; then
            hidden_count=$((hidden_count + 1))
        fi

        local item_type="Unknown"
        local item_size="-"
        local item_perm="-"

        if [ -d "$item" ]; then
            item_type="Directory"
            dir_count=$((dir_count + 1))
            item_size=$(du -sh "$item" 2>/dev/null | awk '{print $1}')
        elif [ -f "$item" ]; then
            item_type="Regular File"
            file_count=$((file_count + 1))
            item_size=$(ls -lh "$item" 2>/dev/null | awk '{print $5}')
        elif [ -L "$item" ]; then
            item_type="Symbolic Link"
            other_count=$((other_count + 1))
            item_size=$(ls -lh "$item" 2>/dev/null | awk '{print $5}')
        else
            item_type="Special File"
            other_count=$((other_count + 1))
        fi

        item_perm=$(stat -c "%A (%a)" "$item" 2>/dev/null || ls -ld "$item" 2>/dev/null | awk '{print $1}')

        local display_name="$item_name"
        if [ ${#display_name} -gt 28 ]; then
            display_name="${display_name:0:25}..."
        fi

        printf "%-30s | %-14s | %-10s | %-12s\n" "$display_name" "$item_type" "$item_size" "$item_perm"
    done
    shopt -u nullglob dotglob

    echo -e "${CYAN}----------------------------------------------------------------------${RESET}"
    echo -e "${BOLD}Summary:${RESET}"
    echo "  Total Files:        $file_count"
    echo "  Total Directories:  $dir_count"
    echo "  Hidden Items:       $hidden_count"
    echo "  Other Items:        $other_count"

    log_activity "File analysis performed on '$abs_dir' (Files: $file_count, Dirs: $dir_count)"
    pause_screen
}

file_risk_scanner() {
    print_header "3. FILE RISK SCANNER"

    echo -e "${YELLOW}[Educational Notice]${RESET}"
    echo "This scanner uses simple rule-based heuristics to identify files"
    echo "with open permissions, large sizes, or executable scripts."
    echo ""

    echo "Enter directory path to scan (or press Enter for protected directory):"
    read -rp "Directory: " target_dir

    if [ -z "$target_dir" ]; then
        target_dir="$PROTECTED_DIR"
    fi

    target_dir="${target_dir/#\~/$HOME}"

    if [ ! -d "$target_dir" ]; then
        echo ""
        echo -e "${RED}Error: Directory '$target_dir' does not exist.${RESET}"
        log_activity "Risk scan failed - Directory '$target_dir' not found"
        pause_screen
        return
    fi

    local abs_dir
    abs_dir="$(cd "$target_dir" && pwd)"

    echo ""
    echo -e "${BOLD}Scanning Directory:${RESET} $abs_dir"
    echo -e "${CYAN}---------------------------------------------------------------------------------${RESET}"
    printf "%-25s | %-10s | %-10s | %-10s | %-22s\n" "File Name" "Perms" "Size" "Risk" "Reason"
    echo -e "${CYAN}---------------------------------------------------------------------------------${RESET}"

    local low_count=0
    local med_count=0
    local high_count=0

    shopt -s nullglob dotglob
    for item in "$abs_dir"/*; do
        [ ! -f "$item" ] && continue

        local fname
        fname=$(basename "$item")

        [ "$fname" = "." ] && continue
        [ "$fname" = ".." ] && continue

        local perm_octal
        perm_octal=$(stat -c "%a" "$item" 2>/dev/null || echo "000")

        local size_bytes
        size_bytes=$(stat -c "%s" "$item" 2>/dev/null || echo "0")
        local size_human
        size_human=$(ls -lh "$item" 2>/dev/null | awk '{print $5}')

        local risk="LOW"
        local reason="Normal file"
        local color="$GREEN"

        if [ "$perm_octal" = "777" ]; then
            risk="HIGH"
            reason="World writable & executable (777)"
            color="$RED"
            high_count=$((high_count + 1))
        elif [ "$perm_octal" = "666" ]; then
            risk="MEDIUM"
            reason="World writable (666)"
            color="$YELLOW"
            med_count=$((med_count + 1))
        elif [ "$size_bytes" -gt 10485760 ]; then
            risk="MEDIUM"
            reason="Large file (>10MB)"
            color="$YELLOW"
            med_count=$((med_count + 1))
        elif [[ "$fname" == .* && ( "$fname" == *.sh || -x "$item" ) ]]; then
            risk="MEDIUM"
            reason="Hidden executable file"
            color="$YELLOW"
            med_count=$((med_count + 1))
        else
            risk="LOW"
            reason="Standard permissions"
            color="$GREEN"
            low_count=$((low_count + 1))
        fi

        local display_name="$fname"
        if [ ${#display_name} -gt 23 ]; then
            display_name="${display_name:0:20}..."
        fi

        printf "%-25s | %-10s | %-10s | ${color}%-10s${RESET} | %-22s\n" \
            "$display_name" "$perm_octal" "$size_human" "$risk" "$reason"
    done
    shopt -u nullglob dotglob

    echo -e "${CYAN}---------------------------------------------------------------------------------${RESET}"
    echo -e "${BOLD}Scan Summary:${RESET}"
    echo -e "  ${GREEN}Low Risk:${RESET}    $low_count"
    echo -e "  ${YELLOW}Medium Risk:${RESET} $med_count"
    echo -e "  ${RED}High Risk:${RESET}   $high_count"

    log_activity "File risk scan on '$abs_dir' (Low: $low_count, Medium: $med_count, High: $high_count)"
    pause_screen
}

calculate_integrity_score() {
    local score=100

    local disk_pct_str
    disk_pct_str=$(df -h / | awk 'NR==2 {print $5}')
    local disk_pct
    disk_pct=$(echo "$disk_pct_str" | tr -d "%")

    if [[ "$disk_pct" =~ ^[0-9]+$ ]]; then
        if [ "$disk_pct" -ge 80 ]; then
            score=$((score - 20))
        elif [ "$disk_pct" -ge 60 ]; then
            score=$((score - 10))
        fi
    fi

    local mem_total
    mem_total=$(free -m | awk '/^Mem:/ {print $2}')
    local mem_used
    mem_used=$(free -m | awk '/^Mem:/ {print $3}')
    local mem_pct=0
    if [[ "$mem_total" =~ ^[0-9]+$ ]] && [ "$mem_total" -gt 0 ]; then
        mem_pct=$(( (mem_used * 100) / mem_total ))
    fi

    if [ "$mem_pct" -ge 80 ]; then
        score=$((score - 20))
    elif [ "$mem_pct" -ge 60 ]; then
        score=$((score - 10))
    fi

    if [ "$AUTO_BACKUP_ENABLED" != "true" ]; then
        score=$((score - 5))
    fi

    if [ "$score" -lt 0 ]; then
        score=0
    fi

    local status="GOOD"
    local color="$GREEN"

    if [ "$score" -ge 80 ]; then
        status="GOOD"
        color="$GREEN"
    elif [ "$score" -ge 50 ]; then
        status="WARNING"
        color="$YELLOW"
    else
        status="CRITICAL"
        color="$RED"
    fi

    echo "$score|$status|$color|$disk_pct_str|$mem_pct"
}

integrity_score_menu() {
    print_header "4. SYSTEM INTEGRITY SCORE"

    local result
    result=$(calculate_integrity_score)

    local score
    score=$(echo "$result" | cut -d"|" -f1)
    local status
    status=$(echo "$result" | cut -d"|" -f2)
    local color
    color=$(echo "$result" | cut -d"|" -f3)
    local disk_str
    disk_str=$(echo "$result" | cut -d"|" -f4)
    local mem_pct
    mem_pct=$(echo "$result" | cut -d"|" -f5)

    echo -e "${BOLD}System Metrics Evaluation:${RESET}"
    echo "  Disk Usage (/):       $disk_str"
    echo "  Memory Usage:         ${mem_pct}%"
    echo "  Automatic Backup:     $([ "$AUTO_BACKUP_ENABLED" = "true" ] && echo -e "${GREEN}Enabled${RESET}" || echo -e "${YELLOW}Disabled (-5 pts)${RESET}")"
    echo ""
    echo -e "${CYAN}------------------------------------------------------${RESET}"
    echo -e "  ${BOLD}Integrity Score:${RESET}      ${BOLD}${color}${score} / 100${RESET}"
    echo -e "  ${BOLD}Health Status:${RESET}        ${BOLD}${color}${status}${RESET}"
    echo -e "${CYAN}------------------------------------------------------${RESET}"
    echo ""
    echo "Score Breakdown Rules:"
    echo "  - Disk > 80%: -20 pts | Disk > 60%: -10 pts"
    echo "  - Mem  > 80%: -20 pts | Mem  > 60%: -10 pts"
    echo "  - Auto-Backup Disabled: -5 pts"

    log_activity "Integrity score checked: $score/100 ($status)"
    pause_screen
}

create_manual_backup() {
    print_header "5. BACKUP MANAGER - CREATE BACKUP"

    echo "Enter file or directory path to back up (default: $PROTECTED_DIR):"
    read -rp "Source path: " src_path

    if [ -z "$src_path" ]; then
        src_path="$PROTECTED_DIR"
    fi

    src_path="${src_path/#\~/$HOME}"

    if [ ! -e "$src_path" ]; then
        echo ""
        echo -e "${RED}Error: Source '$src_path' does not exist.${RESET}"
        log_activity "Manual backup failed - Source '$src_path' does not exist"
        pause_screen
        return
    fi

    mkdir -p "$BACKUP_DIR"
    local bdir_abs
    bdir_abs="$(cd "$BACKUP_DIR" && pwd)"

    if [ -d "$src_path" ]; then
        local src_abs
        src_abs="$(cd "$src_path" && pwd)"
        if [ "$src_abs" = "$bdir_abs" ]; then
            echo ""
            echo -e "${RED}Error: Source directory cannot be the backup directory.${RESET}"
            pause_screen
            return
        fi
        if [[ "$bdir_abs/" == "$src_abs"/* ]]; then
            echo ""
            echo -e "${RED}Error: Backup directory is located inside source directory.${RESET}"
            pause_screen
            return
        fi
    fi

    local timestamp
    timestamp=$(date "+%Y-%m-%d_%H-%M-%S")
    local target_backup_dir="$BACKUP_DIR/backup_${timestamp}"

    mkdir -p "$target_backup_dir"

    echo ""
    echo "Copying files to $target_backup_dir..."

    if [ -d "$src_path" ]; then
        cp -r "$src_path"/. "$target_backup_dir/"
    else
        cp "$src_path" "$target_backup_dir/"
    fi

    if [ $? -eq 0 ]; then
        local bsize
        bsize=$(du -sh "$target_backup_dir" 2>/dev/null | awk '{print $1}')
        LAST_BACKUP="$(date "+%Y-%m-%d %H:%M:%S")"
        save_config
        echo ""
        echo -e "${GREEN}Success: Backup created successfully!${RESET}"
        echo "  Location: $target_backup_dir"
        echo "  Size:     $bsize"
        log_activity "Manual backup created for '$src_path' in '$(basename "$target_backup_dir")'"
    else
        echo ""
        echo -e "${RED}Error: Failed to create backup.${RESET}"
        log_activity "Manual backup failed during copy operation for '$src_path'"
    fi

    pause_screen
}

view_backups() {
    print_header "5. BACKUP MANAGER - VIEW BACKUPS"

    if [ ! -d "$BACKUP_DIR" ]; then
        echo "Backup directory '$BACKUP_DIR' does not exist."
        pause_screen
        return
    fi

    local backup_list=("$BACKUP_DIR"/backup_*)

    if [ ! -e "${backup_list[0]}" ]; then
        echo -e "${YELLOW}No backups found in $BACKUP_DIR${RESET}"
        pause_screen
        return
    fi

    echo -e "${BOLD}Available Backups in:${RESET} $BACKUP_DIR"
    echo -e "${CYAN}----------------------------------------------------------------------${RESET}"
    printf "%-4s | %-32s | %-10s | %-15s\n" "#" "Backup Name" "Size" "Items"
    echo -e "${CYAN}----------------------------------------------------------------------${RESET}"

    local count=1
    for b in "${backup_list[@]}"; do
        if [ -d "$b" ]; then
            local bname
            bname=$(basename "$b")
            local bsize
            bsize=$(du -sh "$b" 2>/dev/null | awk '{print $1}')
            local bitems
            bitems=$(find "$b" -mindepth 1 | wc -l)
            printf "%-4d | %-32s | %-10s | %-15s\n" "$count" "$bname" "$bsize" "$bitems item(s)"
            count=$((count + 1))
        fi
    done

    if [ "$count" -eq 1 ]; then
        echo -e "${YELLOW}No valid backup folders found.${RESET}"
    else
        echo -e "${CYAN}----------------------------------------------------------------------${RESET}"
        echo "Total Backups: $((count - 1))"
    fi

    log_activity "Viewed backups list ($((count - 1)) backups found)"
    pause_screen
}

delete_backup() {
    print_header "5. BACKUP MANAGER - DELETE BACKUP"

    local backup_list=("$BACKUP_DIR"/backup_*)

    if [ ! -e "${backup_list[0]}" ]; then
        echo -e "${YELLOW}No backups found to delete.${RESET}"
        pause_screen
        return
    fi

    echo "Select a backup to delete:"
    echo ""

    local count=1
    local valid_backups=()
    for b in "${backup_list[@]}"; do
        if [ -d "$b" ]; then
            local bname
            bname=$(basename "$b")
            local bsize
            bsize=$(du -sh "$b" 2>/dev/null | awk '{print $1}')
            echo "  $count) $bname ($bsize)"
            valid_backups+=("$b")
            count=$((count + 1))
        fi
    done

    if [ "${#valid_backups[@]}" -eq 0 ]; then
        echo -e "${YELLOW}No valid backups found to delete.${RESET}"
        pause_screen
        return
    fi

    echo ""
    read -rp "Enter backup number to delete (or 0 to cancel): " choice

    if [ "$choice" = "0" ] || [ -z "$choice" ]; then
        echo "Deletion cancelled."
        pause_screen
        return
    fi

    if ! [[ "$choice" =~ ^[0-9]+$ ]] || [ "$choice" -lt 1 ] || [ "$choice" -gt "${#valid_backups[@]}" ]; then
        echo -e "${RED}Invalid selection.${RESET}"
        pause_screen
        return
    fi

    local selected_backup="${valid_backups[$((choice - 1))]}"
    local selected_name
    selected_name=$(basename "$selected_backup")

    echo ""
    echo -e "${YELLOW}Are you sure you want to delete '$selected_name'? (y/n):${RESET} "
    read -rp "> " confirm

    if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
        if [ -n "$selected_backup" ] && [ "$selected_backup" != "/" ] && [ "$selected_backup" != "$BACKUP_DIR" ] && [ -d "$selected_backup" ]; then
            rm -rf "$selected_backup"
            echo ""
            echo -e "${GREEN}Backup '$selected_name' deleted successfully.${RESET}"
            log_activity "Deleted backup '$selected_name'"
        else
            echo -e "${RED}Error: Safety check failed for '$selected_backup'.${RESET}"
        fi
    else
        echo ""
        echo "Deletion cancelled."
    fi

    pause_screen
}

backup_manager_menu() {
    while true; do
        print_header "5. BACKUP MANAGER"
        echo "1. Create Backup"
        echo "2. View Backups"
        echo "3. Delete Backup"
        echo "4. Return to Main Menu"
        echo ""
        read -rp "Enter choice [1-4]: " bchoice

        case "$bchoice" in
            1) create_manual_backup ;;
            2) view_backups ;;
            3) delete_backup ;;
            4) break ;;
            *) echo -e "${RED}Invalid option.${RESET}"; sleep 1 ;;
        esac
    done
}

perform_auto_backup() {
    init_system

    if [ ! -d "$PROTECTED_DIR" ]; then
        log_activity "Auto Backup Error: Protected directory '$PROTECTED_DIR' not found."
        return 1
    fi

    mkdir -p "$BACKUP_DIR"
    local bdir_abs
    bdir_abs="$(cd "$BACKUP_DIR" && pwd)"
    local pdir_abs
    pdir_abs="$(cd "$PROTECTED_DIR" && pwd)"

    if [ "$pdir_abs" = "$bdir_abs" ] || [[ "$bdir_abs/" == "$pdir_abs"/* ]]; then
        log_activity "Auto Backup Error: Backup directory cannot be inside protected directory."
        return 1
    fi

    local timestamp
    timestamp=$(date "+%Y-%m-%d_%H-%M-%S")
    local target_backup_dir="$BACKUP_DIR/backup_auto_${timestamp}"

    mkdir -p "$target_backup_dir"
    cp -r "$PROTECTED_DIR"/. "$target_backup_dir/"

    if [ $? -eq 0 ]; then
        LAST_BACKUP="$(date "+%Y-%m-%d %H:%M:%S")"
        save_config
        log_activity "Automatic backup created for '$PROTECTED_DIR' in '$(basename "$target_backup_dir")'"
    else
        log_activity "Auto Backup Error: Failed to copy '$PROTECTED_DIR'"
    fi
}

enable_auto_backup() {
    print_header "6. AUTOMATIC BACKUP - ENABLE"

    echo "This feature schedules automatic backups using the Linux cron service."
    echo "Backups will run in the background at your chosen interval."
    echo ""
    echo -e "${BOLD}Current Settings:${RESET}"
    echo "  Protected Directory: $PROTECTED_DIR"
    echo "  Backup Location:     $BACKUP_DIR"
    echo "  Interval (minutes):  $BACKUP_INTERVAL"
    echo ""

    read -rp "Confirm enabling automatic backup? (y/n): " confirm
    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        echo "Operation cancelled."
        pause_screen
        return
    fi

    if [ ! -d "$PROTECTED_DIR" ]; then
        mkdir -p "$PROTECTED_DIR"
    fi

    local script_path="$BASE_DIR/linux_guardian.sh"
    local current_cron
    current_cron=$(crontab -l 2>/dev/null | grep -v "LINUX_GUARDIAN_AUTO_BACKUP" || true)

    local cron_schedule
    if [ "$BACKUP_INTERVAL" -lt 60 ]; then
        cron_schedule="*/$BACKUP_INTERVAL * * * *"
    else
        local hours=$(( BACKUP_INTERVAL / 60 ))
        cron_schedule="0 */$hours * * *"
    fi

    local new_cron_line="$cron_schedule /bin/bash \"$script_path\" --auto-backup >/dev/null 2>&1 # LINUX_GUARDIAN_AUTO_BACKUP"

    if [ -n "$current_cron" ]; then
        (echo "$current_cron"; echo "$new_cron_line") | crontab -
    else
        echo "$new_cron_line" | crontab -
    fi

    AUTO_BACKUP_ENABLED="true"
    save_config

    echo ""
    echo -e "${GREEN}Automatic backup successfully enabled!${RESET}"
    echo "Scheduled: Every $BACKUP_INTERVAL minute(s) via crontab."
    log_activity "Automatic backup enabled (Interval: ${BACKUP_INTERVAL}m, Target: $PROTECTED_DIR)"

    pause_screen
}

disable_auto_backup() {
    print_header "6. AUTOMATIC BACKUP - DISABLE"

    local current_cron
    current_cron=$(crontab -l 2>/dev/null | grep -v "LINUX_GUARDIAN_AUTO_BACKUP" || true)

    if [ -n "$current_cron" ]; then
        echo "$current_cron" | crontab -
    else
        crontab -r 2>/dev/null || true
    fi

    AUTO_BACKUP_ENABLED="false"
    save_config

    echo ""
    echo -e "${YELLOW}Automatic backup has been disabled.${RESET}"
    log_activity "Automatic backup disabled"

    pause_screen
}

change_backup_interval() {
    print_header "CHANGE BACKUP INTERVAL"

    echo "Current Interval: $BACKUP_INTERVAL minute(s)"
    echo ""
    read -rp "Enter new backup interval in minutes (1 - 1440): " new_int

    if [[ "$new_int" =~ ^[0-9]+$ ]] && [ "$new_int" -ge 1 ] && [ "$new_int" -le 1440 ]; then
        BACKUP_INTERVAL="$new_int"
        save_config
        echo ""
        echo -e "${GREEN}Interval updated to $BACKUP_INTERVAL minute(s).${RESET}"

        if [ "$AUTO_BACKUP_ENABLED" = "true" ]; then
            local script_path="$BASE_DIR/linux_guardian.sh"
            local current_cron
            current_cron=$(crontab -l 2>/dev/null | grep -v "LINUX_GUARDIAN_AUTO_BACKUP" || true)

            local cron_schedule
            if [ "$BACKUP_INTERVAL" -lt 60 ]; then
                cron_schedule="*/$BACKUP_INTERVAL * * * *"
            else
                local hours=$(( BACKUP_INTERVAL / 60 ))
                cron_schedule="0 */$hours * * *"
            fi

            local new_cron_line="$cron_schedule /bin/bash \"$script_path\" --auto-backup >/dev/null 2>&1 # LINUX_GUARDIAN_AUTO_BACKUP"

            if [ -n "$current_cron" ]; then
                (echo "$current_cron"; echo "$new_cron_line") | crontab -
            else
                echo "$new_cron_line" | crontab -
            fi
            echo "Cron schedule refreshed."
        fi
        log_activity "Backup interval changed to $BACKUP_INTERVAL minutes"
    else
        echo -e "${RED}Invalid interval. Must be a number between 1 and 1440.${RESET}"
    fi

    pause_screen
}

change_protected_directory() {
    print_header "CHANGE PROTECTED DIRECTORY"

    echo "Current Protected Directory: $PROTECTED_DIR"
    echo ""
    read -rp "Enter new directory path to protect: " new_dir

    if [ -n "$new_dir" ]; then
        new_dir="${new_dir/#\~/$HOME}"
        if [ ! -d "$new_dir" ]; then
            echo ""
            read -rp "Directory does not exist. Create it now? (y/n): " mk_choice
            if [ "$mk_choice" = "y" ] || [ "$mk_choice" = "Y" ]; then
                mkdir -p "$new_dir"
            else
                echo "Protected directory change cancelled."
                pause_screen
                return
            fi
        fi

        local cand_pdir
        cand_pdir="$(cd "$new_dir" && pwd)"
        local curr_bdir
        curr_bdir="$(cd "$BACKUP_DIR" 2>/dev/null && pwd)"

        if [ -n "$curr_bdir" ] && ( [ "$cand_pdir" = "$curr_bdir" ] || [[ "$curr_bdir/" == "$cand_pdir"/* ]] ); then
            echo ""
            echo -e "${RED}Error: Protected directory cannot contain the backup directory ($curr_bdir).${RESET}"
            pause_screen
            return
        fi

        PROTECTED_DIR="$cand_pdir"
        save_config
        echo ""
        echo -e "${GREEN}Protected directory updated to: $PROTECTED_DIR${RESET}"
        log_activity "Protected directory changed to '$PROTECTED_DIR'"
    fi

    pause_screen
}

automatic_backup_menu() {
    while true; do
        print_header "6. AUTOMATIC BACKUP"

        local status_str="${RED}OFF (Disabled)${RESET}"
        if [ "$AUTO_BACKUP_ENABLED" = "true" ]; then
            status_str="${GREEN}ON (Active)${RESET}"
        fi

        echo -e "  ${BOLD}Status:${RESET}              $status_str"
        echo -e "  ${BOLD}Protected Directory:${RESET} $PROTECTED_DIR"
        echo -e "  ${BOLD}Backup Location:${RESET}     $BACKUP_DIR"
        echo -e "  ${BOLD}Backup Interval:${RESET}     $BACKUP_INTERVAL minute(s)"
        echo -e "  ${BOLD}Last Auto Backup:${RESET}    $LAST_BACKUP"
        echo ""
        echo -e "${CYAN}------------------------------------------------------${RESET}"
        echo "1. Enable Automatic Backup"
        echo "2. Disable Automatic Backup"
        echo "3. Change Protected Directory"
        echo "4. Change Backup Interval"
        echo "5. Run Automatic Backup Now"
        echo "6. View Backup History"
        echo "7. Return to Main Menu"
        echo ""
        read -rp "Enter choice [1-7]: " abchoice

        case "$abchoice" in
            1) enable_auto_backup ;;
            2) disable_auto_backup ;;
            3) change_protected_directory ;;
            4) change_backup_interval ;;
            5)
                echo "Running backup..."
                perform_auto_backup
                echo -e "${GREEN}Auto backup completed.${RESET}"
                pause_screen
                ;;
            6) view_backups ;;
            7) break ;;
            *) echo -e "${RED}Invalid option.${RESET}"; sleep 1 ;;
        esac
    done
}

recovery_center() {
    print_header "7. RECOVERY CENTER"

    local backup_list=("$BACKUP_DIR"/backup_*)

    if [ ! -e "${backup_list[0]}" ]; then
        echo -e "${YELLOW}No backups available for recovery in $BACKUP_DIR.${RESET}"
        pause_screen
        return
    fi

    echo -e "${BOLD}Available Backups for Recovery:${RESET}"
    echo ""

    local count=1
    local valid_backups=()
    for b in "${backup_list[@]}"; do
        if [ -d "$b" ]; then
            local bname
            bname=$(basename "$b")
            local bsize
            bsize=$(du -sh "$b" 2>/dev/null | awk '{print $1}')
            echo "  $count) $bname ($bsize)"
            valid_backups+=("$b")
            count=$((count + 1))
        fi
    done

    if [ "${#valid_backups[@]}" -eq 0 ]; then
        echo -e "${YELLOW}No backups available for recovery in $BACKUP_DIR.${RESET}"
        pause_screen
        return
    fi

    echo ""
    read -rp "Select backup to restore [1-${#valid_backups[@]}] (or 0 to cancel): " choice

    if [ "$choice" = "0" ] || [ -z "$choice" ]; then
        echo "Recovery cancelled."
        pause_screen
        return
    fi

    if ! [[ "$choice" =~ ^[0-9]+$ ]] || [ "$choice" -lt 1 ] || [ "$choice" -gt "${#valid_backups[@]}" ]; then
        echo -e "${RED}Invalid backup selection.${RESET}"
        pause_screen
        return
    fi

    local selected_backup="${valid_backups[$((choice - 1))]}"
    local selected_name
    selected_name=$(basename "$selected_backup")

    echo ""
    echo -e "${BOLD}Contents of $selected_name:${RESET}"
    echo -e "${CYAN}------------------------------------------------------${RESET}"
    ls -lh "$selected_backup"
    echo -e "${CYAN}------------------------------------------------------${RESET}"
    echo ""

    echo "Enter destination directory to restore files to (default: $PROTECTED_DIR):"
    read -rp "Destination path: " dest_dir

    if [ -z "$dest_dir" ]; then
        dest_dir="$PROTECTED_DIR"
    fi

    dest_dir="${dest_dir/#\~/$HOME}"

    if [ -f "$dest_dir" ]; then
        echo ""
        echo -e "${RED}Error: Destination '$dest_dir' is a file, not a directory.${RESET}"
        pause_screen
        return
    fi

    if [ "$dest_dir" = "/" ]; then
        echo ""
        echo -e "${RED}Error: Cannot restore to the root filesystem (/).${RESET}"
        pause_screen
        return
    fi

    echo ""
    echo -e "${YELLOW}WARNING: Existing files in '$dest_dir' with identical names will be overwritten!${RESET}"
    read -rp "Are you sure you want to proceed with recovery? (y/n): " confirm

    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        echo "Recovery operation cancelled."
        pause_screen
        return
    fi

    mkdir -p "$dest_dir"

    echo "Restoring files..."
    cp -r "$selected_backup"/. "$dest_dir/"

    if [ $? -eq 0 ]; then
        echo ""
        echo -e "${GREEN}Success: Files restored successfully to '$dest_dir'!${RESET}"
        log_activity "File restored from '$selected_name' to '$dest_dir'"
    else
        echo ""
        echo -e "${RED}Error: Failed to restore backup files.${RESET}"
        log_activity "Recovery failed from '$selected_name' to '$dest_dir'"
    fi

    pause_screen
}

activity_logs_menu() {
    while true; do
        print_header "8. ACTIVITY LOGS"

        if [ ! -f "$LOG_FILE" ] || [ ! -s "$LOG_FILE" ]; then
            echo -e "${YELLOW}Activity log is currently empty.${RESET}"
            pause_screen
            return
        fi

        echo -e "${BOLD}Recent Activity Logs (Last 20 entries):${RESET}"
        echo -e "${CYAN}---------------------------------------------------------------------------------${RESET}"
        tail -n 20 "$LOG_FILE"
        echo -e "${CYAN}---------------------------------------------------------------------------------${RESET}"
        echo ""
        echo "1. View Entire Log File"
        echo "2. Clear Activity Log"
        echo "3. Return to Main Menu"
        echo ""
        read -rp "Enter choice [1-3]: " lchoice

        case "$lchoice" in
            1)
                clear
                echo -e "${BOLD}Full Activity Log (${LOG_FILE}):${RESET}"
                echo -e "${CYAN}---------------------------------------------------------------------------------${RESET}"
                cat "$LOG_FILE"
                echo -e "${CYAN}---------------------------------------------------------------------------------${RESET}"
                pause_screen
                ;;
            2)
                echo ""
                read -rp "Are you sure you want to clear all activity logs? (y/n): " confirm
                if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
                    > "$LOG_FILE"
                    log_activity "Activity log cleared by user"
                    echo -e "${GREEN}Log file cleared.${RESET}"
                    sleep 1
                fi
                ;;
            3)
                break
                ;;
            *)
                echo -e "${RED}Invalid option.${RESET}"
                sleep 1
                ;;
        esac
    done
}

generate_report() {
    print_header "9. GENERATE SYSTEM REPORT"

    mkdir -p "$REPORTS_DIR"
    local timestamp
    timestamp=$(date "+%Y-%m-%d_%H-%M-%S")
    local report_file="$REPORTS_DIR/report_${timestamp}.txt"

    echo "Collecting system statistics..."

    local cur_date
    cur_date=$(date "+%Y-%m-%d %H:%M:%S")
    local host_name
    host_name=$(hostname)
    local os_info
    if [ -f /etc/os-release ]; then
        os_info=$(grep -E "^PRETTY_NAME=" /etc/os-release | cut -d= -f2 | tr -d \")
    else
        os_info=$(uname -s)
    fi
    local kernel_ver
    kernel_ver=$(uname -r)
    local uptime_str
    uptime_str=$(uptime -p 2>/dev/null || uptime)

    local disk_info
    disk_info=$(df -h / | awk 'NR==2 {printf "Total: %s | Used: %s (%s) | Free: %s", $2, $3, $5, $4}')
    local mem_info
    mem_info=$(free -h | awk '/^Mem:/ {printf "Total: %s | Used: %s | Free: %s | Available: %s", $2, $3, $4, $7}')

    local score_data
    score_data=$(calculate_integrity_score)
    local score
    score=$(echo "$score_data" | cut -d"|" -f1)
    local status
    status=$(echo "$score_data" | cut -d"|" -f2)

    local backup_count=0
    if [ -d "$BACKUP_DIR" ]; then
        backup_count=$(find "$BACKUP_DIR" -maxdepth 1 -name "backup_*" -type d | wc -l)
    fi

    {
        echo "======================================================================"
        echo "                     LINUX GUARDIAN SYSTEM REPORT"
        echo "======================================================================"
        echo "Generated Date:       $cur_date"
        echo "Host Name:            $host_name"
        echo ""
        echo "----------------------------------------------------------------------"
        echo "1. SYSTEM INFORMATION"
        echo "----------------------------------------------------------------------"
        echo "Operating System:     $os_info"
        echo "Kernel Version:       $kernel_ver"
        echo "System Uptime:        $uptime_str"
        echo ""
        echo "----------------------------------------------------------------------"
        echo "2. RESOURCE USAGE"
        echo "----------------------------------------------------------------------"
        echo "Disk Usage (/):       $disk_info"
        echo "Memory Usage:         $mem_info"
        echo ""
        echo "----------------------------------------------------------------------"
        echo "3. INTEGRITY & HEALTH SCORE"
        echo "----------------------------------------------------------------------"
        echo "Integrity Score:      $score / 100"
        echo "Health Status:        $status"
        echo ""
        echo "----------------------------------------------------------------------"
        echo "4. BACKUP CONFIGURATION & STATUS"
        echo "----------------------------------------------------------------------"
        if [ "$AUTO_BACKUP_ENABLED" = "true" ]; then
            echo "Automatic Backup:     ENABLED"
        else
            echo "Automatic Backup:     DISABLED"
        fi
        echo "Protected Directory:  $PROTECTED_DIR"
        echo "Backup Location:      $BACKUP_DIR"
        echo "Backup Interval:      $BACKUP_INTERVAL minute(s)"
        echo "Total Stored Backups: $backup_count"
        echo "Last Backup Time:     $LAST_BACKUP"
        echo ""
        echo "----------------------------------------------------------------------"
        echo "5. RECENT ACTIVITY LOGS"
        echo "----------------------------------------------------------------------"
        if [ -f "$LOG_FILE" ]; then
            tail -n 10 "$LOG_FILE"
        else
            echo "No activity logs available."
        fi
        echo "======================================================================"
    } > "$report_file"

    log_activity "Generated system report '$(basename "$report_file")'"

    echo ""
    echo -e "${GREEN}Report successfully generated!${RESET}"
    echo "Saved to: $report_file"
    echo ""
    echo -e "${CYAN}------------------------------------------------------${RESET}"
    echo -e "${BOLD}Report Preview:${RESET}"
    echo -e "${CYAN}------------------------------------------------------${RESET}"
    cat "$report_file"

    pause_screen
}

change_backup_location() {
    print_header "CHANGE BACKUP LOCATION"

    echo "Current Backup Directory: $BACKUP_DIR"
    echo ""
    read -rp "Enter new backup directory path: " new_bdir

    if [ -n "$new_bdir" ]; then
        new_bdir="${new_bdir/#\~/$HOME}"
        mkdir -p "$new_bdir"
        local cand_bdir
        cand_bdir="$(cd "$new_bdir" && pwd)"
        local curr_pdir
        curr_pdir="$(cd "$PROTECTED_DIR" 2>/dev/null && pwd)"

        if [ -n "$curr_pdir" ] && ( [ "$cand_bdir" = "$curr_pdir" ] || [[ "$cand_bdir/" == "$curr_pdir"/* ]] ); then
            echo ""
            echo -e "${RED}Error: Backup directory cannot be inside the protected directory ($curr_pdir).${RESET}"
            pause_screen
            return
        fi

        BACKUP_DIR="$cand_bdir"
        save_config
        echo ""
        echo -e "${GREEN}Backup directory updated to: $BACKUP_DIR${RESET}"
        log_activity "Backup directory changed to '$BACKUP_DIR'"
    fi

    pause_screen
}

reset_settings_to_default() {
    print_header "RESET SETTINGS TO DEFAULT"

    echo -e "${YELLOW}Are you sure you want to reset all settings to defaults? (y/n):${RESET}"
    read -rp "> " confirm

    if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
        if [ "$AUTO_BACKUP_ENABLED" = "true" ]; then
            disable_auto_backup
        fi

        BACKUP_DIR="$DEFAULT_BACKUP_DIR"
        PROTECTED_DIR="$DEFAULT_PROTECTED_DIR"
        AUTO_BACKUP_ENABLED="false"
        BACKUP_INTERVAL="30"
        LAST_BACKUP="Never"
        save_config

        echo ""
        echo -e "${GREEN}Settings reset to default values.${RESET}"
        log_activity "Settings reset to default"
    else
        echo "Reset cancelled."
    fi

    pause_screen
}

guardian_settings_menu() {
    while true; do
        print_header "10. GUARDIAN SETTINGS"

        echo -e "${BOLD}Current Configuration:${RESET}"
        echo "  1. Backup Location:     $BACKUP_DIR"
        echo "  2. Protected Directory: $PROTECTED_DIR"
        echo "  3. Automatic Backup:    $([ "$AUTO_BACKUP_ENABLED" = "true" ] && echo -e "${GREEN}Enabled${RESET}" || echo -e "${RED}Disabled${RESET}")"
        echo "  4. Backup Interval:     $BACKUP_INTERVAL minute(s)"
        echo ""
        echo -e "${CYAN}------------------------------------------------------${RESET}"
        echo "1. Change Backup Location"
        echo "2. Change Protected Directory"
        echo "3. Enable Automatic Backup"
        echo "4. Disable Automatic Backup"
        echo "5. Change Backup Interval"
        echo "6. Reset Settings to Default"
        echo "7. Return to Main Menu"
        echo ""
        read -rp "Enter choice [1-7]: " schoice

        case "$schoice" in
            1) change_backup_location ;;
            2) change_protected_directory ;;
            3) enable_auto_backup ;;
            4) disable_auto_backup ;;
            5) change_backup_interval ;;
            6) reset_settings_to_default ;;
            7) break ;;
            *) echo -e "${RED}Invalid option.${RESET}"; sleep 1 ;;
        esac
    done
}

main_menu() {
    while true; do
        clear
        echo -e "${CYAN}======================================================${RESET}"
        echo -e "${BOLD}${BLUE}                    LINUX GUARDIAN                    ${RESET}"
        echo -e "${BOLD}           System Health & File Protection            ${RESET}"
        echo -e "${CYAN}======================================================${RESET}"
        echo ""
        echo -e "  ${BOLD}1.${RESET}  System Health Monitor"
        echo -e "  ${BOLD}2.${RESET}  File Analyzer"
        echo -e "  ${BOLD}3.${RESET}  File Risk Scanner"
        echo -e "  ${BOLD}4.${RESET}  Integrity Score"
        echo -e "  ${BOLD}5.${RESET}  Backup Manager"
        echo -e "  ${BOLD}6.${RESET}  Automatic Backup"
        echo -e "  ${BOLD}7.${RESET}  Recovery Center"
        echo -e "  ${BOLD}8.${RESET}  Activity Logs"
        echo -e "  ${BOLD}9.${RESET}  Generate Report"
        echo -e "  ${BOLD}10.${RESET} Guardian Settings"
        echo -e "  ${BOLD}11.${RESET} Exit"
        echo ""
        echo -e "${CYAN}======================================================${RESET}"
        read -rp "Enter your choice [1-11]: " main_choice

        case "$main_choice" in
            1) system_health_monitor ;;
            2) file_analyzer ;;
            3) file_risk_scanner ;;
            4) integrity_score_menu ;;
            5) backup_manager_menu ;;
            6) automatic_backup_menu ;;
            7) recovery_center ;;
            8) activity_logs_menu ;;
            9) generate_report ;;
            10) guardian_settings_menu ;;
            11)
                echo ""
                echo -e "${GREEN}Thank you for using Linux Guardian. Goodbye!${RESET}"
                log_activity "Linux Guardian exited normally."
                exit 0
                ;;
            *)
                echo -e "${RED}Invalid choice. Please select an option from 1 to 11.${RESET}"
                sleep 1
                ;;
        esac
    done
}

if [ "$1" = "--auto-backup" ]; then
    perform_auto_backup
    exit 0
elif [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    echo "Linux Guardian - Terminal System Health & File Protection"
    echo "Usage:"
    echo "  ./linux_guardian.sh              Launch interactive terminal interface"
    echo "  ./linux_guardian.sh --auto-backup Run background automatic backup"
    echo "  ./linux_guardian.sh --help       Show this help message"
    exit 0
fi

init_system
main_menu

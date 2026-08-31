# Linux Guardian

### System Health & File Protection Utility

Linux Guardian is an educational Linux-based system health and file protection utility developed as an Operating Systems Lab project. It combines Linux system monitoring, file analysis, rule-based risk detection, local backup and recovery, activity logging, reporting, and a graphical interface into one application.

The project demonstrates practical Operating Systems concepts including Linux commands, file and directory management, file permissions, Bash scripting, conditional logic, loops, functions, input/output, scheduling, automation, and filesystem operations.

---

## Features

### 1. System Health Monitor

Linux Guardian provides basic information about the current Linux system, including:

* Disk usage
* Memory usage
* System uptime
* Operating system information
* Kernel information

This allows the user to quickly understand the current system condition.

---

### 2. File Analyzer

The File Analyzer allows the user to select and inspect a directory.

It can provide information such as:

* Files
* Directories
* File sizes
* File types
* File permissions
* Hidden files
* File counts

This feature demonstrates practical Linux filesystem operations.

---

### 3. File Risk Scanner

Linux Guardian includes a simple rule-based file risk scanner.

Files are classified according to predefined conditions rather than using an external antivirus or security framework.

Example classifications include:

| Condition                                   | Risk                   |
| ------------------------------------------- | ---------------------- |
| Normal file conditions                      | LOW                    |
| Potentially unsafe permissions              | MEDIUM                 |
| Highly permissive permissions such as `777` | HIGH                   |
| Other configured risk indicators            | Based on project rules |

> **Note:** The Risk Scanner is an educational rule-based system. It is not a professional antivirus or malware detection system.

---

### 4. Integrity Score

The Integrity Score combines selected system health and risk indicators into a simple score.

The score provides a quick indication of the overall condition of the system according to the project's predefined rules.

Example status levels:

* GOOD
* WARNING
* CRITICAL

The purpose is to demonstrate how system information and risk results can be combined using arithmetic and conditional logic.

---

### 5. Manual Backup

The Backup Manager allows users to create local backups of selected files or directories.

Backups are organized using timestamped folders or backup names.

Example:

```text
backups/
├── backup_2026-08-31_12-00-00/
├── backup_2026-08-31_12-30-00/
└── backup_2026-08-31_13-00-00/
```

This helps protect important files from accidental deletion or modification.

---

### 6. Automatic Backup

Linux Guardian supports automatic local backups.

The user can configure:

* Protected directory
* Backup location
* Backup interval
* Automatic backup status

The automatic backup mechanism performs backups according to the configured schedule.

### Manual Backup vs Automatic Backup

**Manual Backup**

```text
User selects backup
        ↓
Backup is created
```

**Automatic Backup**

```text
User enables automatic backup
        ↓
Configured schedule
        ↓
Backup is created automatically
```

---

### 7. Recovery Center

The Recovery Center allows users to view available backups and restore files or directories.

Basic workflow:

```text
Select Backup
      ↓
View Backup
      ↓
Select Destination
      ↓
Confirm Recovery
      ↓
Restore Files
```

The system provides a warning before operations that may overwrite existing files.

---

### 8. Activity Logging

Linux Guardian maintains a persistent activity log.

Important actions can be recorded with timestamps.

Example:

```text
2026-08-31 12:10:15 - System health checked
2026-08-31 12:15:20 - File analysis completed
2026-08-31 12:20:05 - Risk scan completed
2026-08-31 12:25:10 - Backup created
2026-08-31 12:30:15 - Report generated
```

Logs provide a history of important operations performed by the application.

---

### 9. Report Generator

The Report Generator creates human-readable text reports.

Reports can contain information related to:

* System health
* File analysis
* Risk analysis
* Integrity information
* Backup activity
* Other relevant project data

Generated reports are stored locally in the project report directory.

---

### 10. Guardian Settings

The Settings section allows users to configure important application preferences.

Depending on the implementation, settings can include:

* Backup location
* Protected directory
* Automatic backup status
* Backup interval

Settings are stored persistently so that they can be used again after restarting the application.

---

### 11. Python Tkinter GUI

The final version of Linux Guardian includes a graphical interface built using **Python and Tkinter**.

The GUI provides easier access to the existing Linux Guardian functionality.

Main sections include:

```text
Dashboard
System Health
File Analyzer
Risk Scanner
Integrity Score
Backup Manager
Automatic Backup
Recovery Center
Activity Logs
Reports
Settings
Live File Editor
```

The GUI acts as the user interface while the existing Linux/Bash functionality remains responsible for the underlying Linux operations.

---

### 12. Live File Editor

Linux Guardian includes a Live File Editor for text-based files.

The user can:

* Open a text file
* Read its contents
* Edit the file
* Create a new file
* Save manually
* Close the file

Supported file types can include:

```text
.txt
.sh
.py
.conf
.log
.md
.csv
```

The editor is intended for basic text-file editing and is not designed to replace a full-featured IDE.

---

### 13. Auto-Save

The Live File Editor includes an Auto-Save feature.

When a user edits a file inside Linux Guardian, the application detects changes and automatically saves the updated content after a short period of inactivity.

Example:

```text
User opens test.txt
        ↓
User edits file
        ↓
Changes detected
        ↓
User stops typing
        ↓
Auto-Save
        ↓
Changes saved to test.txt
```

The GUI displays the save status and last saved time.

### Auto-Save vs Automatic Backup

These are two different features.

**Auto-Save:**

```text
Edit file
   ↓
Save changes to the same file
```

**Automatic Backup:**

```text
Existing file
   ↓
Create a separate backup copy
```

Auto-Save prevents loss of recent editing changes, while Automatic Backup provides a separate recoverable copy.

---

# Project Architecture

The final project follows a simple layered structure:

```text
                 Linux Guardian
                       |
                Python Tkinter GUI
                       |
                       ↓
          Existing Linux Guardian Logic
                       |
              ┌────────┴────────┐
              ↓                 ↓
       Linux Commands       Filesystem
              |                 |
              └────────┬────────┘
                       ↓
          Backups / Logs / Reports
             / Configuration
```

The Python GUI provides the graphical interface, while the existing Linux/Bash functionality handles the core Linux operations.

---

# Project Structure

A typical project structure is:

```text
linux_guardian/
│
├── linux_guardian.sh
├── main.py
│
├── config/
│
├── backups/
│
├── reports/
│
├── logs/
│
└── README.md
```

Additional Python files may be present depending on the final implementation.

---

# Technologies Used

| Technology           | Purpose                                  |
| -------------------- | ---------------------------------------- |
| Linux                | Operating environment                    |
| Bash                 | Existing Linux Guardian functionality    |
| Python               | GUI and application integration          |
| Tkinter              | Graphical user interface                 |
| Linux Commands       | System and filesystem operations         |
| Linux Filesystem     | File and directory management            |
| Local Storage        | Backups, logs, reports and configuration |
| Scheduling Mechanism | Automatic backup                         |

---

# Operating Systems Concepts Demonstrated

Linux Guardian integrates several concepts studied in the Operating Systems laboratory.

## Linux Commands

The project uses standard Linux operations for working with files, directories, system information and text processing.

## File Management

The application works with:

* Creating files
* Reading files
* Copying files
* Moving files
* File analysis
* Backup
* Recovery

## File Permissions

Linux permissions are important to the Risk Scanner.

For example:

```text
644
755
666
777
```

These permissions represent different access levels for the file owner, group and other users.

## Shell Scripting

The project demonstrates Bash concepts including:

* Variables
* Arrays
* Conditions
* Loops
* Functions
* Command substitution
* Input/output redirection

## Scheduling and Automation

Automatic backup demonstrates how repetitive system tasks can be scheduled and automated.

## Logging

Persistent timestamped logs demonstrate how system utilities can maintain records of operations.

## Data Persistence

The project stores important information locally through:

* Configuration files
* Backup files
* Log files
* Generated reports
* User-edited files

---

# Basic Workflow

The overall application workflow is:

```text
Start Linux Guardian
        ↓
Dashboard
        ↓
System Health Check
        ↓
File Analysis
        ↓
Risk Analysis
        ↓
Integrity Evaluation
        ↓
Backup / Recovery / Logging
        ↓
Reports
        ↓
Settings / Auto-Save
        ↓
Exit
```

---

# Installation

## 1. Clone or Copy the Project

Place the project inside your Linux environment.

Example:

```bash
cd ~
```

Then enter the project directory:

```bash
cd linux_guardian
```

---

## 2. Check Python

```bash
python3 --version
```

Python 3 should be available.

---

## 3. Check Tkinter

Run:

```bash
python3 -m tkinter
```

If the Tkinter test window opens, Tkinter is available.

If Tkinter is not installed, install the appropriate package for your Linux distribution.

For Debian/Ubuntu-based systems:

```bash
sudo apt update
sudo apt install python3-tk
```

---

## 4. Give Bash Script Execute Permission

```bash
chmod +x linux_guardian.sh
```

---

# Running the Project

## GUI Version

Start the application with:

```bash
python3 main.py
```

The Linux Guardian graphical interface should open.

---

## Bash Version

The original Bash functionality can be started with:

```bash
./linux_guardian.sh
```

The Bash version provides the underlying Linux Guardian functionality and can also be useful for understanding and testing the Operating Systems concepts used in the project.

---

# Testing

The project should be tested using safe test files and directories.

Recommended tests include:

* Application startup
* System health monitoring
* File analysis
* Risk scanning
* Integrity score
* Manual backup
* Automatic backup
* Backup recovery
* Activity logging
* Report generation
* Settings persistence
* Live File Editor
* Auto-Save
* Invalid paths
* Invalid input
* Backup failure handling

For Auto-Save testing:

```text
Open test file
      ↓
Edit file
      ↓
Stop typing
      ↓
Wait for Auto-Save
      ↓
Close file
      ↓
Reopen file
      ↓
Verify changes
```

---

# Limitations

Linux Guardian is an educational Operating Systems project.

It does **not** provide:

* Professional antivirus protection
* Real malware detection
* Machine-learning-based security analysis
* Kernel-level monitoring
* Cloud backup
* Enterprise security features
* Network intrusion detection

The file risk scanner uses simple predefined rules and should not be considered a replacement for professional security software.

Backups are stored locally.

---

# Educational Purpose

The main purpose of Linux Guardian is to combine the Linux and shell-scripting concepts taught during the Operating Systems laboratory into one practical project.

The project demonstrates how basic Linux commands, variables, conditions, loops, functions, file operations, permissions, redirection, automation, backup and recovery can be combined to create a functional utility.

The Python/Tkinter GUI provides a more accessible way to interact with the project while maintaining the underlying Linux-based functionality.

---

# Future Enhancements

Possible future improvements include:

* Backup compression
* Backup encryption
* Cloud backup
* File comparison and version history
* More advanced permission analysis
* Graphical system-performance charts
* Desktop notifications
* Improved recovery options
* More advanced scheduling controls

These features are outside the current project scope.

---

# Project Status

**Status: Completed**

Linux Guardian currently provides:

* System Health Monitoring
* File Analysis
* Rule-Based Risk Scanning
* Integrity Scoring
* Manual Backup
* Automatic Backup
* Recovery Center
* Activity Logging
* Report Generation
* Guardian Settings
* Python Tkinter GUI
* Live File Editor
* Live Auto-Save

---

# Disclaimer

Linux Guardian is developed for **educational purposes as an Operating Systems Lab project**.

It is intended to demonstrate Linux, Bash, filesystem, automation, backup and system-management concepts.

It should not be used as a replacement for professional antivirus, backup, or security software.

---

# Author

**Operating Systems Lab Project**

**Linux Guardian — System Health & File Protection Utility**

Developed as part of the **BS Computer Science Operating Systems Lab**.

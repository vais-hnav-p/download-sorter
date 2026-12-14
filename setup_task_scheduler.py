#!/usr/bin/env python3
"""Set up Windows Task Scheduler for weekly Downloads sorting.

Works with OR without admin privileges.
- WITH admin: Creates task in root folder (highest privileges)
- WITHOUT admin: Creates task in user's own Tasks folder (no elevated rights needed)
- ALWAYS: The sort script itself works without admin

Device-agnostic: auto-detects current user and script location.
"""

import subprocess
import os
import sys
import ctypes
from datetime import datetime


def is_admin():
    """Check if script is running with admin privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False


def get_script_dir():
    """Get the directory where this script lives."""
    return os.path.dirname(os.path.abspath(__file__))


def get_current_user():
    """Get the current Windows username."""
    return os.environ.get("USERNAME", "Vspol")


def get_downloads_dir():
    """Get the current user's Downloads directory."""
    home_drive = os.environ.get("USERPROFILE", "")
    if home_drive:
        username = os.environ.get("USERNAME", "Vspol")
        downloads_path = os.path.join(home_drive, "Users", username, "Downloads")
        if os.path.exists(downloads_path):
            return downloads_path
    
    home = os.path.expanduser("~/Downloads")
    if os.path.exists(home):
        return home
    
    return os.path.join(os.path.expanduser("~"), "Downloads")


def create_task_admin():
    """Create task in root folder - REQUIRES admin privileges."""
    script_dir = get_script_dir()
    script_path = os.path.join(script_dir, "sort_downloads.py")
    username = get_current_user()
    task_name = f"DownloadSorter_Weekly_{username}"
    
    task_xml = f'''<?xml version="1.0" encoding="UTF-1"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/tasks">
  <RegistrationInfo>
    <Author>DownloadSorter</Author>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <Repetition>
        <Interval>PT168H</Interval>
        <Pause>PT0S</Pause>
        <Duration>PT8H</Duration>
      </Repetition>
      <StartBoundary>{datetime.now().strftime('%Y-%m-%dT22:00:00')}</StartBoundary>
      <EndBoundary>{datetime.now().strftime('%Y-%m-%dT23:59:00')}</EndBoundary>
      <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
      <Priority>7</Priority>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal>
      <UserId>S-1-5-18</UserId>
      <RunLevel>HighestAvailable</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>true</DisallowStartIfOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <WakeToRun>true</WakeToRun>
    <AllowHardTerminate>true</AllowHardTerminate>
  </Settings>
  <Actions>
    <Execute>
      <Command>python</Command>
      <Arguments>{script_path}</Arguments>
    </Execute>
  </Actions>
</Task>'''
    
    temp_task = os.path.join(os.environ.get("TEMP", "."), f"download_sorter_admin_{username}.xml")
    with open(temp_task, "w") as f:
        f.write(task_xml)
    
    try:
        import win32com.client
        scheduler = win32com.client.Dispatch("Scheduler.SchedulingServer")
        service = scheduler.GetService()
        rootfolder = service.GetFolder("\\")
        rootfolder.RegisterTaskDefinition(
            task_name,
            win32com.client.VARIANT_CLSID(None),
            6, # TASK_CREATE
            None, 
            None,
            6, # TASK_LOGON_PASSWORD
            "{000614D7-9883-11D1-8E39-00C04FD7F9BD}",
            temp_task
        )
        print(f"Task scheduler task created: {task_name}")
        print("   (Runs with highest privileges, weekly during inactive hours)")
        return True
    except ImportError:
        print("pywin32 not installed for admin task creation")
        return use_schtasks_admin(task_name, script_path, temp_task)
    except Exception as e:
        print(f"Admin task creation failed: {e}")
        return use_schtasks_admin(task_name, script_path, temp_task)


def use_schtasks_admin(task_name, script_path, task_xml_file):
    """Fallback: use schtasks.exe for admin task creation."""
    simple_xml = f'''<?xml version="1.0" encoding="UTF-1"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/tasks">
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>{datetime.now().strftime('%Y-%m-%dT22:00:00')}</StartBoundary>
      <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
      <Priority>7</Priority>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal>
      <UserId>S-1-5-18</UserId>
      <RunLevel>HighestAvailable</RunLevel>
    </Principal>
  </Principals>
  <Actions>
    <Execute>
      <Command>python</Command>
      <Arguments>{script_path}</Arguments>
    </Execute>
  </Actions>
</Task>'''
    
    temp_simple = os.path.join(os.environ.get("TEMP", "."), f"download_sorter_simple_admin_{username}.xml")
    with open(temp_simple, "w") as f:
        f.write(simple_xml)
    
    try:
        result = subprocess.run(
            ["schtasks", "/Create", "/XML", temp_simple, "/TN", task_name],
            capture_output=True, text=True, cwd="C:\\"
        )
        if result.returncode == 0:
            print(f"Task created via schtasks.exe: {task_name}")
            return True
        else:
            print(f"schtasks failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"Error with schtasks admin: {e}")
        return False


def create_task_user():
    """Create task in user's own folder - NO admin privileges needed."""
    script_dir = get_script_dir()
    script_path = os.path.join(script_dir, "sort_downloads.py")
    username = get_current_user()
    task_name = f"DownloadSorter_{username}_Weekly"
    
    # Try creating the task using schtasks.exe
    # /SC WEEKLY /ST 22:00 sets weekly at 10 PM
    # /F forces replacement if task already exists
    try:
        result = subprocess.run(
            ["schtasks", "/Create", "/SC", "WEEKLY", "/ST", "22:00",
             "/TN", task_name, "/TR", f"python {script_path}", "/F"],
            capture_output=True, text=True
        )
        
        # Check if task was created successfully
        check_result = subprocess.run(
            ["schtasks", "/Query", "/TN", task_name],
            capture_output=True, text=True
        )
        
        if task_name in check_result.stdout:
            print(f"User task created: {task_name}")
            print("   (Runs weekly at 10 PM, no admin needed)")
            return True
        else:
            print(f"schtasks create output: {result.stdout}")
            print(f"schtasks create errors: {result.stderr}")
            # Try alternative approach
            return create_task_user_alternative(script_path, username, task_name)
            
    except Exception as e:
        print(f"User-task creation error: {e}")
        return create_task_user_alternative(script_path, username, task_name)


def create_task_user_alternative(script_path, username, task_name):
    """Alternative: create task using batch file approach."""
    try:
        # Create a batch file in temp that schtasks can run
        bat_name = f"dsorter_{username}.bat"
        bat_path = os.path.join(os.environ.get("TEMP", "."), bat_name)
        
        bat_content = f'schtasks /Create /SC WEEKLY /ST 22:00 /TN "{task_name}" /TR "python {script_path}" /F'
        
        with open(bat_path, "w") as f:
            f.write(bat_content)
        
        # Run the batch file
        result = subprocess.run(
            ["cmd", "/c", bat_path],
            capture_output=True, text=True
        )
        
        # Check result
        check_result = subprocess.run(
            ["schtasks", "/Query", "/TN", task_name],
            capture_output=True, text=True
        )
        
        if task_name in check_result.stdout:
            print(f"User task created via batch: {task_name}")
            return True
        else:
            print(f"Batch result: {result.stdout}")
            print(f"Batch errors: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"Alternative user-task error: {e}")
        return False


def provide_manual_instructions():
    """Provide manual scheduling instructions for users without admin."""
    username = get_current_user()
    script_dir = get_script_dir()
    script_path = os.path.join(script_dir, "sort_downloads.py")
    
    print()
    print("=" * 60)
    print("MANUAL SCHEDULING INSTRUCTIONS (no admin required)")
    print("=" * 60)
    print()
    print("The Download Sorter script works perfectly without admin -")
    print("it just sorts files in your Downloads folder.")
    print()
    print("To set up automatic weekly sorting, follow these steps:")
    print()
    print("1. OPEN TASK SCHEDULER:")
    print("   - Press the Windows Key")
    print("   - Type 'Task Scheduler'")
    print("   - Press Enter")
    print()
    print("2. CREATE BASIC TASK:")
    print("   - In Task Scheduler, click 'Create Basic Task' (left pane)")
    print("   - Name: 'Download Sorter'")
    print("   - Click Next >")
    print()
    print("3. SET TRIGGER:")
    print("   - Trigger: Weekly")
    print("   - Start: 10:00 PM (or your preferred inactive time)")
    print("   - Click Next >")
    print()
    print("4. SET ACTION:")
    print("   - Action: Start a program")
    print("   - Program/script: python")
    print("   - Add arguments: {path}\\sort_downloads.py")
    print(f"     Example: C\\\\Users\\\\{username}\\\\download-sorter\\\\sort_downloads.py")
    print("   - Click Next, then Finish")
    print()
    print("5. TEST IT:")
    print("   - In Task Scheduler, find 'Download Sorter'")
    print("   - Right-click -> Run")
    print("   - Check your Downloads folder is sorted")
    print()
    print("6. (Optional) Set inactive time preference:")
    print("   - Right-click the task -> Properties")
    print("   - Uncheck 'Start only if on AC power'")
    print("   - This allows it to run during inactive hours on battery too")
    print()
    print("=" * 60)


def main():
    """Main entry point - works with or without admin."""
    print("=" * 60)
    print("Download Sorter - Task Scheduler Setup")
    print("=" * 60)
    print()
    
    is_admin_now = is_admin()
    username = get_current_user()
    script_dir = get_script_dir()
    script_path = os.path.join(script_dir, "sort_downloads.py")
    
    print(f"Current user: {username}")
    print(f"Running as admin: {is_admin_now}")
    print()
    
    if is_admin_now:
        print("Admin privileges detected")
        print("   Creating task in root folder (full privileges)")
        success = create_task_admin()
    else:
        print("Standard user privileges detected")
        print("   Creating task in user folder (no admin needed)")
        print("   The sort script itself works perfectly without admin!")
        print()
        success = create_task_user()
    
    print()
    
    if not success:
        print("Automatic task creation encountered issues")
        print()
        print("This is OK - the sorting script works without admin.")
        print("You can set up scheduling manually:")
        provide_manual_instructions()
    
    print()
    print("=" * 60)
    print("Key point: The Download Sorter script works")
    print("          WITHOUT any admin privileges.")
    print("          It just sorts files in YOUR Downloads folder.")
    print("=" * 60)


if __name__ == "__main__":
    main()
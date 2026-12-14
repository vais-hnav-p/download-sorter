# Download Sorter Automation

A Python-based tool that automatically sorts your Downloads folder by file type. Runs weekly during inactive times on your laptop.

## Features
- Sorts Downloads folder by file extension into categorized subfolders (Images, Videos, PDFs, Music, Archives, Installers, School, etc.)
- Runs automatically every week during configurable "inactive times"
- Fully configurable via `config.yaml`
- Easy to add new file type categories
- Safe - won't move system files or files already in destination folders

## Installation

1. Clone the repo:
```bash
git clone https://github.com/vais-hnav-p/download-sorter.git
cd download-sorter
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure:
- Edit `config.yaml` to customize folder categories and inactive times
- Ensure the script has permission to access your Downloads folder

4. Set up weekly automation:
- Run `setup_task_scheduler.py` or follow manual instructions below

## Weekly Automation

The script includes a Windows Task Scheduler setup that runs the sorter weekly during inactive hours. To set up:

### Option A: Automatic setup (recommended)
```bash
python setup_task_scheduler.py
```

### Option B: Manual setup
1. Open Task Scheduler (search "Task Scheduler" in Start menu)
2. Click "Create Basic Task"
3. Name it "Download Sorter"
4. Trigger: Weekly
5. Start a program: `python`
6. Add arguments: `C:\path\to\download-sorter\sort_downloads.py`
7. Finish

### Inactive Time Configuration
Edit `config.yaml` to set your preferred inactive window:
```yaml
inactive_window:
  start_time: "22:00"  # 10 PM
  end_time: "06:00"    # 6 AM
```

## Customizing File Categories

Add or modify categories in `config.yaml`:
```yaml
categories:
  Images:
    extensions: [.jpg, .jpeg, .png, .gif, .webp]
  Videos:
    extensions: [.mp4, .mov, .avi, .mkv]
  PDFs:
    extensions: [.pdf]
  Music:
    extensions: [.mp3, .wav, .flac]
  Archives:
    extensions: [.zip, .rar, .7z]
  Installers:
    extensions: [.exe, .msi, .msixbundle]
  School:
    keywords: ["school", "rubric", "project", "econ"]
  Docs:
    extensions: [.txt, .doc, .docx]
```

## How It Works

1. Script scans `C:\Users\<YourName>\Downloads\` (configurable)
2. Files are matched to categories by extension/keywords
3. Files move into appropriately named subfolders
4. Files already in correct folders are skipped
5. Logs are written to `sort_log.txt`

## Safety Features
- Skips files already in destination folders
- Logs all actions for review
- Configurable inactive time window prevents runs during active use
- Can run in dry-run mode first
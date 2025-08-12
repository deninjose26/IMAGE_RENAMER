# Record Renamer Tool

A desktop application for renaming record files according to a structured naming convention.

## Features

- **DB Arrangements**: Manage sources, locations, record owners, and record types
- **Intelligent Renaming**: Automatically renames files based on metadata
- **Batch Processing**: Process multiple files and folders at once
- **Logging**: Detailed logging of all operations
- **User-Friendly Interface**: Simple and intuitive UI
- **Flexible Database**: Store database locally or in a shared location (like cloud storage)

## Installation

1. Ensure you have Python 3.7 or higher installed
2. Clone this repository or download the source files
3. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

## Usage

1. Run the application:
   ```
   python main_qt.py
   ```

2. **Set up your database location** (optional):
   - Go to `File > Change Database Location...`
   - Choose to create a new database or use an existing one
   - You can select a location in a cloud-synced folder (like Google Drive, Dropbox, etc.) for sharing between computers

3. Set up your database:
   - Use the sidebar to add sources, locations, record owners, and record types
   - Each entry requires a code and a name

4. Process files:
   - Select the source folder containing your files
   - Choose a destination folder for the renamed files
   - The record name will be auto-detected from the base folder name
   - Select the record type (Record, Cover, or Index/Suchi)
   - Click "Process Files" to begin

## Sharing Between Users

To share the database between multiple users:

1. Choose a shared location that all users can access (like a cloud storage folder)
2. In the application, go to `File > Change Database Location...`
3. Select the shared database file or create a new one in the shared location
4. All users should point to the same database file

## Creating an Executable

To create a standalone executable:

1. Install PyInstaller:
   ```
   pip install pyinstaller
   ```

2. Create the executable:
   ```
   pyinstaller --onefile --windowed --icon=icon.ico main_qt.py
   ```
   (Replace `icon.ico` with your icon file or remove the `--icon` parameter)

3. The executable will be created in the `dist` folder

## File Naming Convention

Files are renamed using the following format:
```
{Source_Code}_{Location_Code}_{Owner_Code}_{Type_Code}_{Record_Name}_{Record_Type_Code}_{Last5Digits}{ext}
```

Example: `PA_001_0002_001_MyRecord_RE_12345.jpg`

## License

This project is licensed under the MIT License.

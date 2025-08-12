import os
import json
import shutil
from pathlib import Path
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QWidget, QMainWindow, QLabel, QLineEdit, QPushButton, QFileDialog, QListWidget,
                           QMessageBox, QInputDialog, QTabWidget, QGroupBox, QFormLayout, QVBoxLayout, QHBoxLayout, QFrame, 
                           QComboBox, QTextEdit, QDialog, QDialogButtonBox, QCheckBox, QListWidgetItem as QLI, QTableWidget, 
                           QTableWidgetItem, QHeaderView, QStyle)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QFont

class RecordRenamerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Record Renamer Tool")
        self.setGeometry(100, 100, 800, 600)
        # Ensure window appears in taskbar
        self.setWindowFlags(Qt.Window)
        
        # Get the application directory
        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        # Set window icon
        icon_path = os.path.join(self.app_dir, 'Icon.ico')
        if os.path.exists(icon_path):
            icon = QIcon(icon_path)
            self.setWindowIcon(icon)
        else:
            print('[WARNING] Icon.ico not found, taskbar icon may not appear.')
        
        # Set up paths
        self.config_file = os.path.join(self.app_dir, 'config.json')
        
        # Handle PyInstaller bundled app
        if getattr(sys, 'frozen', False):
            # If the application is run as a bundle, the PyInstaller bootloader
            # extends the sys module by a flag frozen=True
            self.app_dir = os.path.dirname(sys.executable)
            self.db_path = os.path.join(self.app_dir, 'db.json')
            # Copy default db.json if it doesn't exist
            if not os.path.exists(self.db_path) and hasattr(sys, '_MEIPASS'):
                default_db = os.path.join(sys._MEIPASS, 'db.json')
                if os.path.exists(default_db):
                    shutil.copy2(default_db, self.db_path)
        else:
            # Normal execution
            self.db_path = self.load_config()
        
        # Default renaming fields and order
        self.renaming_fields = [
            ('sources', 'Source'),
            ('locations', 'Location'),
            ('record_owners', 'Record Owner'),
            ('record_types', 'Record Type'),
            ('record_name', 'Record Name'),
            ('record_type_code', 'Type Code')
        ]
        
        # Data storage
        self.db = {
            'sources': {},
            'locations': {},
            'record_owners': {},
            'record_types': {},
            'book_parts': {},
            'record_codes': {}  # Format: {"ownerid_typecode": last_code_int}
        }
        
        # UI Setup
        self.init_ui()
        self.load_db()
        self.update_record_info_dropdowns()
    
    def load_config(self):
        """Load configuration from config.json or create default"""
        default_path = os.path.join(self.app_dir, 'db.json')
        
        # Default config
        default_config = {
            'db_path': default_path,
            'renaming_fields': [
                ('sources', 'Source'),
                ('locations', 'Location'),
                ('record_owners', 'Record Owner'),
                ('record_types', 'Record Type'),
                ('record_name', 'Record Name'),
                ('record_type_code', 'Type Code')
            ]
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    
                    # Update renaming fields if they exist in config
                    if 'renaming_fields' in config:
                        self.renaming_fields = [(f[0], f[1]) for f in config['renaming_fields']]
                    
                    return config.get('db_path', default_path)
            except Exception as e:
                print(f"Error loading config: {e}")
                return default_path
        else:
            # Create default config
            try:
                with open(self.config_file, 'w') as f:
                    json.dump(default_config, f, indent=2)
                self.renaming_fields = default_config['renaming_fields']
            except Exception as e:
                print(f"Error creating default config: {e}")
            return default_path
    
    def save_config(self):
        """Save current configuration to config.json"""
        try:
            # Load existing config to preserve other settings
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
            else:
                config = {}
            
            # Update our settings
            config['db_path'] = self.db_path
            config['renaming_fields'] = self.renaming_fields
            
            # Save back to file
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
                
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def change_database_location(self):
        """Open a dialog to change the database location"""
        current_db = self.db_path
        
        # Ask user if they want to create a new database or use an existing one
        reply = QMessageBox.question(
            self, 
            'Database Location',
            'Would you like to create a new database or select an existing one?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Yes
        )
        
        if reply == QMessageBox.StandardButton.Cancel:
            return
            
        # Ask for the new database location
        if reply == QMessageBox.StandardButton.Yes:  # Create new
            new_db_path, _ = QFileDialog.getSaveFileName(
                self,
                'Select New Database Location',
                os.path.dirname(current_db) if current_db else os.path.expanduser('~'),
                'JSON Files (*.json);;All Files (*)'
            )
        else:  # Open existing
            new_db_path, _ = QFileDialog.getOpenFileName(
                self,
                'Select Database File',
                os.path.dirname(current_db) if current_db else os.path.expanduser('~'),
                'JSON Files (*.json);;All Files (*)'
            )
        
        if new_db_path:  # User didn't cancel
            if not new_db_path.lower().endswith('.json'):
                new_db_path += '.json'
                
            # If creating new, initialize with empty database
            if reply == QMessageBox.StandardButton.Yes and not os.path.exists(new_db_path):
                try:
                    with open(new_db_path, 'w') as f:
                        json.dump(self.db, f, indent=2)
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"Failed to create new database: {e}")
                    return
            
            # Update the path
            if self.update_db_path(new_db_path):
                # Reload the database
                self.load_db()
                QMessageBox.information(self, "Success", f"Database location updated to:\n{new_db_path}")
    
    def update_db_path(self, new_path):
        """Update the database path in config"""
        try:
            # Convert to absolute path
            new_path = os.path.abspath(new_path)
            
            # Save the new path to config
            config = {'db_path': new_path}
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
                
            # Update the current path
            self.db_path = new_path
            return True
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to update database path: {e}")
            return False
    
    def init_ui(self):
        # Create menu bar
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('File')
        
        # Add Export/Import actions
        export_action = file_menu.addAction('Export Data...')
        export_action.triggered.connect(self.export_data)
        import_action = file_menu.addAction('Import Data...')
        import_action.triggered.connect(self.import_data)
        
        # Add action to change database location
        change_db_action = file_menu.addAction('Change Database Location...')
        change_db_action.triggered.connect(self.change_database_location)
        
        # Add settings menu
        settings_menu = menubar.addMenu('Settings')
        
        # Add renaming fields configuration
        renaming_fields_action = settings_menu.addAction('Configure Renaming Fields...')
        renaming_fields_action.triggered.connect(self.configure_renaming_fields)
        
        # Add separator
        file_menu.addSeparator()
        
        # Exit action
        exit_action = file_menu.addAction('Exit')
        exit_action.triggered.connect(self.close)
        
        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        # Main layout
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(16)
        
        # Sidebar
        self.setup_sidebar()
        main_layout.addWidget(self.sidebar, 1)
        
        # Main content area
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(24, 16, 24, 16)
        content_layout.setSpacing(16)
        
        # Source Frame only
        self.setup_path_frames(content_layout, only_source=True)

        # Record Info Frame
        self.setup_record_info_frame(content_layout)

        # Destination Frame after Record Info
        self.setup_path_frames(content_layout, only_dest=True)
        
        # Log area
        self.setup_log_area(content_layout)
        
        # Process button
        process_btn = QPushButton("Process Files")
        process_btn.setFixedHeight(44)
        process_btn.clicked.connect(self.process_files)
        content_layout.addWidget(process_btn)

        
        main_layout.addWidget(content_widget, 4)
    
    def setup_sidebar(self):
        self.sidebar = QFrame()
        self.sidebar.setFrameShape(QFrame.StyledPanel)
        self.sidebar.setFixedWidth(210)
        self.sidebar.setStyleSheet("""
            QFrame {
                background-color: #dfdcd4;
                border-radius: 14px;
                border: 1px solid #d2d7df;
            }
            QPushButton {
                text-align: left;
                padding: 12px 18px;
                border: none;
                border-radius: 7px;
                margin: 4px 8px;
                background: #f7f9fb;
                font-size: 15px;
            }
            QPushButton:hover {
                background-color: #dbeafe;
                color: #1d3557;
            }
        """)
        
        sidebar_layout = QVBoxLayout(self.sidebar)
        
        # Title
        title = QLabel("DB Arrangements")
        title.setStyleSheet("font-weight: bold; font-size: 14px; padding: 10px;")
        sidebar_layout.addWidget(title)
        
        # Buttons
        buttons = [
            ("Sources", lambda: self.show_management_window('sources')),
            ("Locations", lambda: self.show_management_window('locations')),
            ("Record Owners", lambda: self.show_management_window('record_owners')),
            ("Record Types", lambda: self.show_management_window('record_types')),
            ("Book Parts", lambda: self.show_management_window('book_parts')),
            ("View Record Codes", self.show_record_codes_dialog)
        ]
        
        for text, slot in buttons:
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            sidebar_layout.addWidget(btn)
        
        sidebar_layout.addStretch()
    
    def setup_path_frames(self, layout, only_source=False, only_dest=False):
        if not only_dest:
            # Source folder
            source_group = QGroupBox("Source Folder")
            source_group.setStyleSheet("border: 1px solid #dfdcd4; border-radius: 10px; padding: 10px;")
            source_layout = QHBoxLayout()
            from PyQt5.QtWidgets import QSizePolicy
            self.source_edit = QLineEdit()
            self.source_edit.setReadOnly(True)
            self.source_edit.setMinimumHeight(32)
            self.source_edit.setMinimumWidth(200)
            self.source_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.source_edit.setStyleSheet("font-size: 14px; border-radius: 6px; padding: 5px 8px;")
            browse_btn = QPushButton("Browse")
            browse_btn.setMinimumHeight(32)
            browse_btn.setMinimumWidth(100)
            browse_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            browse_btn.setStyleSheet("font-size: 15px; font-weight: 500; border-radius: 6px; background-color: #e7eaf0; padding: 0 18px; text-align: center;")
            browse_btn.clicked.connect(self.browse_source)
            source_layout.addWidget(self.source_edit, stretch=1)
            source_layout.addWidget(browse_btn)
            source_group.setLayout(source_layout)
            layout.addWidget(source_group)
        if not only_source:
            # Destination folder
            dest_group = QGroupBox("Destination Folder")
            dest_group.setStyleSheet("border: 1px solid #d2d7df; border-radius: 10px; padding: 10px;")
            dest_layout = QHBoxLayout()
            from PyQt5.QtWidgets import QSizePolicy
            self.dest_edit = QLineEdit()
            self.dest_edit.setReadOnly(True)
            self.dest_edit.setMinimumHeight(32)
            self.dest_edit.setMinimumWidth(200)
            self.dest_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.dest_edit.setStyleSheet("font-size: 14px; border-radius: 6px; padding: 5px 8px;")
            dest_browse_btn = QPushButton("Browse")
            dest_browse_btn.setMinimumHeight(32)
            dest_browse_btn.setMinimumWidth(100)
            dest_browse_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            dest_browse_btn.setStyleSheet("font-size: 15px; font-weight: 500; border-radius: 6px; background-color: #e7eaf0; padding: 0 18px; text-align: center;")
            dest_browse_btn.clicked.connect(self.browse_destination)
            dest_layout.addWidget(self.dest_edit, stretch=1)
            dest_layout.addWidget(dest_browse_btn)
            dest_group.setLayout(dest_layout)
            layout.addWidget(dest_group)
    
    def setup_record_info_frame(self, layout):
        group = QGroupBox("Record Information")
        group.setStyleSheet("""
            QGroupBox {
                border: 1.5px solid #dfdcd4;
                border-radius: 12px;
                margin-top: 10px;
                background-color: #f5f7fa;
                padding: 8px 8px 8px 8px;
                font-weight: bold;
                font-size: 15px;
            }
        """)
        form = QFormLayout()
        form.setSpacing(13)
        form.setContentsMargins(16, 10, 16, 10)

        # Source Combo + Search Button
        source_row = QHBoxLayout()
        self.source_combo = QComboBox()
        self.source_combo.setEditable(False)
        self.source_combo.currentIndexChanged.connect(self.update_locations)
        source_row.addWidget(self.source_combo)
        from PyQt5.QtWidgets import QStyle
        source_search_btn = QPushButton()
        source_search_btn.setFixedWidth(30)
        source_search_btn.setToolTip("Search Source")
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        source_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        source_search_btn.setIcon(source_icon)
        source_search_btn.clicked.connect(self.open_source_search_dialog)
        source_row.addWidget(source_search_btn)
        form.addRow("Source:", source_row)

        # Location Combo + Search Button
        location_row = QHBoxLayout()
        self.location_combo = QComboBox()
        self.location_combo.setEditable(False)
        self.location_combo.currentIndexChanged.connect(self.update_record_owners)
        location_row.addWidget(self.location_combo)
        from PyQt5.QtWidgets import QStyle
        location_search_btn = QPushButton()
        location_search_btn.setFixedWidth(30)
        location_search_btn.setToolTip("Search Location")
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        location_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        location_search_btn.setIcon(location_icon)
        location_search_btn.clicked.connect(self.open_location_search_dialog)
        location_row.addWidget(location_search_btn)
        form.addRow("Location:", location_row)

        # Record Owner Combo + Search Button
        owner_row = QHBoxLayout()
        self.owner_combo = QComboBox()
        self.owner_combo.setEditable(False)
        self.owner_combo.currentIndexChanged.connect(self.update_record_types)
        owner_row.addWidget(self.owner_combo)
        from PyQt5.QtWidgets import QStyle
        owner_search_btn = QPushButton()
        owner_search_btn.setFixedWidth(30)
        owner_search_btn.setToolTip("Search Record Owner")
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        search_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        owner_search_btn.setIcon(search_icon)
        owner_search_btn.clicked.connect(self.open_owner_search_dialog)
        owner_row.addWidget(owner_search_btn)
        form.addRow("Record Owner:", owner_row)

        # Record Type Combo + Search Button
        type_row = QHBoxLayout()
        self.type_combo = QComboBox()
        self.type_combo.setEditable(False)
        self.type_combo.currentIndexChanged.connect(self.update_book_parts)
        type_row.addWidget(self.type_combo)
        from PyQt5.QtWidgets import QStyle
        type_search_btn = QPushButton()
        type_search_btn.setFixedWidth(30)
        type_search_btn.setToolTip("Search Record Type")
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        type_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        type_search_btn.setIcon(type_icon)
        type_search_btn.clicked.connect(self.open_type_search_dialog)
        type_row.addWidget(type_search_btn)
        form.addRow("Record Type:", type_row)

        # Book Part Combo + Search Button
        book_part_row = QHBoxLayout()
        self.book_part_combo = QComboBox()
        self.book_part_combo.setEditable(False)  # Not editable, only select
        book_part_row.addWidget(self.book_part_combo)
        from PyQt5.QtWidgets import QStyle
        book_part_search_btn = QPushButton()
        book_part_search_btn.setFixedWidth(30)
        book_part_search_btn.setToolTip("Search Book Part")
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        book_part_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        book_part_search_btn.setIcon(book_part_icon)
        book_part_search_btn.clicked.connect(self.open_book_part_search_dialog)
        book_part_row.addWidget(book_part_search_btn)
        form.addRow("Book Part:", book_part_row)

        # Record Name (editable)
        self.record_name_edit = QLineEdit()
        self.record_name_edit.setReadOnly(False)
        self.record_name_edit.setMinimumHeight(32)
        self.record_name_edit.setStyleSheet("font-size: 14px; border-radius: 6px; padding: 5px 8px;")
        form.addRow("Record Name:", self.record_name_edit)

        # Record Code (auto-increment, editable)
        self.record_code_edit = QLineEdit()
        self.record_code_edit.setPlaceholderText("Auto-incremented, but you can edit")
        self.record_code_edit.setMinimumHeight(32)
        self.record_code_edit.setStyleSheet("font-size: 14px; border-radius: 6px; padding: 5px 8px;")
        form.addRow("Record Code:", self.record_code_edit)

        group.setLayout(form)
        layout.addWidget(group)
        self.record_info_form = form

    def update_record_info_dropdowns(self):
        # Populate all dropdowns from DB
        self.source_combo.blockSignals(True)
        self.source_combo.clear()
        self.source_combo.addItem('Choose Source', '')
        for code, name in self.db['sources'].items():
            display = f"{name} ({code})"
            self.source_combo.addItem(display, code)
        self.source_combo.blockSignals(False)
        self.update_locations()

    def update_locations(self):
        self.location_combo.blockSignals(True)
        self.location_combo.clear()
        self.location_combo.addItem('Choose Location', '')
        for code, name in self.db['locations'].items():
            display = f"{name} ({code})"
            self.location_combo.addItem(display, code)
        self.location_combo.blockSignals(False)
        self.update_record_owners()

    def open_location_search_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Search Location")
        dialog.setMinimumSize(400, 400)
        layout = QVBoxLayout(dialog)
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Type to search by name or code...")
        # Add search icon
        from PyQt5.QtWidgets import QStyle
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        search_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        search_bar.addAction(search_icon, QLineEdit.LeadingPosition)
        layout.addWidget(search_bar)
        list_widget = QListWidget()
        layout.addWidget(list_widget)
        # Fill list
        locations = list(self.db['locations'].items())
        def populate_list(filter_text=""):
            list_widget.clear()
            filtered = [(code, name) for code, name in locations if filter_text.lower() in code.lower() or filter_text.lower() in name.lower()]
            for idx, (code, name) in enumerate(filtered, 1):
                list_widget.addItem(f"{idx}. {name} ({code})")
        populate_list()
        search_bar.textChanged.connect(lambda text: populate_list(text))
        # Double-click or select & OK
        def select_location():
            item = list_widget.currentItem()
            if item:
                text = item.text()
                # Extract code from "Name (CODE)"
                code = text.split('(')[-1].replace(')','').strip()
                idx = self.location_combo.findData(code)
                if idx == -1:
                    idx = self.location_combo.findText(text)
                if idx != -1:
                    self.location_combo.setCurrentIndex(idx)
                dialog.accept()
        list_widget.itemDoubleClicked.connect(lambda _: select_location())
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(select_location)
        btns.rejected.connect(dialog.reject)
        layout.addWidget(btns)
        dialog.exec_()

    def update_record_owners(self):
        self.owner_combo.blockSignals(True)
        self.owner_combo.clear()
        self.owner_combo.addItem('Choose Record Owner', '')
        for code, name in self.db['record_owners'].items():
            display = f"{name} ({code})"
            self.owner_combo.addItem(display, code)
        self.owner_combo.blockSignals(False)
        self.update_record_types()

    def open_owner_search_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Search Record Owner")
        dialog.setMinimumSize(400, 400)
        layout = QVBoxLayout(dialog)
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Type to search by name or code...")
        # Add search icon
        from PyQt5.QtWidgets import QStyle
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        search_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        search_bar.addAction(search_icon, QLineEdit.LeadingPosition)
        layout.addWidget(search_bar)
        list_widget = QListWidget()
        layout.addWidget(list_widget)
        # Fill list
        owners = list(self.db['record_owners'].items())
        def populate_list(filter_text=""):
            list_widget.clear()
            filtered = [(code, name) for code, name in owners if filter_text.lower() in code.lower() or filter_text.lower() in name.lower()]
            for idx, (code, name) in enumerate(filtered, 1):
                list_widget.addItem(f"{idx}. {name} ({code})")
        populate_list()
        search_bar.textChanged.connect(lambda text: populate_list(text))
        # Double-click or select & OK
        def select_owner():
            item = list_widget.currentItem()
            if item:
                text = item.text()
                # Extract code from "Name (CODE)"
                code = text.split('(')[-1].replace(')','').strip()
                idx = self.owner_combo.findData(code)
                if idx == -1:
                    # fallback: try to select by display text
                    idx = self.owner_combo.findText(text)
                if idx != -1:
                    self.owner_combo.setCurrentIndex(idx)
                dialog.accept()
        list_widget.itemDoubleClicked.connect(lambda _: select_owner())
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(select_owner)
        btns.rejected.connect(dialog.reject)
        layout.addWidget(btns)
        dialog.exec_()

    def update_record_types(self):
        self.type_combo.blockSignals(True)
        self.type_combo.clear()
        self.type_combo.addItem('Choose Record Type', '')
        for code, name in self.db['record_types'].items():
            display = f"{name} ({code})"
            self.type_combo.addItem(display, code)
        self.type_combo.blockSignals(False)
        self.update_book_parts()

    def open_type_search_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Search Record Type")
        dialog.setMinimumSize(400, 400)
        layout = QVBoxLayout(dialog)
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Type to search by name or code...")
        # Add search icon
        from PyQt5.QtWidgets import QStyle
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        search_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        search_bar.addAction(search_icon, QLineEdit.LeadingPosition)
        layout.addWidget(search_bar)
        list_widget = QListWidget()
        layout.addWidget(list_widget)
        # Fill list
        types = list(self.db['record_types'].items())
        def populate_list(filter_text=""):
            list_widget.clear()
            filtered = [(code, name) for code, name in types if filter_text.lower() in code.lower() or filter_text.lower() in name.lower()]
            for idx, (code, name) in enumerate(filtered, 1):
                list_widget.addItem(f"{idx}. {name} ({code})")
        populate_list()
        search_bar.textChanged.connect(lambda text: populate_list(text))
        # Double-click or select & OK
        def select_type():
            item = list_widget.currentItem()
            if item:
                text = item.text()
                # Extract code from "Name (CODE)"
                code = text.split('(')[-1].replace(')','').strip()
                idx = self.type_combo.findData(code)
                if idx == -1:
                    idx = self.type_combo.findText(text)
                if idx != -1:
                    self.type_combo.setCurrentIndex(idx)
                dialog.accept()
        list_widget.itemDoubleClicked.connect(lambda _: select_type())
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(select_type)
        btns.rejected.connect(dialog.reject)
        layout.addWidget(btns)
        dialog.exec_()

    def open_book_part_search_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Search Book Part")
        dialog.setMinimumSize(400, 400)
        layout = QVBoxLayout(dialog)
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Type to search by name or code...")
        # Add search icon
        from PyQt5.QtWidgets import QStyle
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        search_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        search_bar.addAction(search_icon, QLineEdit.LeadingPosition)
        layout.addWidget(search_bar)
        list_widget = QListWidget()
        layout.addWidget(list_widget)
        # Fill list
        book_parts = list(self.db.get('book_parts', {}).items())
        def populate_list(filter_text=""):
            list_widget.clear()
            filtered = [(code, name) for code, name in book_parts if filter_text.lower() in code.lower() or filter_text.lower() in name.lower()]
            for idx, (code, name) in enumerate(filtered, 1):
                list_widget.addItem(f"{idx}. {name} ({code})")
        populate_list()
        search_bar.textChanged.connect(lambda text: populate_list(text))
        # Double-click or select & OK
        def select_book_part():
            item = list_widget.currentItem()
            if item:
                text = item.text()
                # Extract code from "Name (CODE)"
                code = text.split('(')[-1].replace(')','').strip()
                idx = self.book_part_combo.findData(code)
                if idx == -1:
                    idx = self.book_part_combo.findText(text)
                if idx != -1:
                    self.book_part_combo.setCurrentIndex(idx)
                dialog.accept()
        list_widget.itemDoubleClicked.connect(lambda _: select_book_part())
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(select_book_part)
        btns.rejected.connect(dialog.reject)
        layout.addWidget(btns)
        dialog.exec_()

    def open_source_search_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Search Source")
        dialog.setMinimumSize(400, 400)
        layout = QVBoxLayout(dialog)
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Type to search by name or code...")
        # Add search icon
        from PyQt5.QtWidgets import QStyle
        style = self.style() if hasattr(self, 'style') else QApplication.style()
        search_icon = style.standardIcon(QStyle.SP_FileDialogContentsView)
        search_bar.addAction(search_icon, QLineEdit.LeadingPosition)
        layout.addWidget(search_bar)
        list_widget = QListWidget()
        layout.addWidget(list_widget)
        # Fill list
        sources = list(self.db['sources'].items())
        def populate_list(filter_text=""):
            list_widget.clear()
            filtered = [(code, name) for code, name in sources if filter_text.lower() in code.lower() or filter_text.lower() in name.lower()]
            for idx, (code, name) in enumerate(filtered, 1):
                list_widget.addItem(f"{idx}. {name} ({code})")
        populate_list()
        search_bar.textChanged.connect(lambda text: populate_list(text))
        # Double-click or select & OK
        def select_source():
            item = list_widget.currentItem()
            if item:
                text = item.text()
                # Extract code from "Name (CODE)"
                code = text.split('(')[-1].replace(')','').strip()
                idx = self.source_combo.findData(code)
                if idx == -1:
                    idx = self.source_combo.findText(text)
                if idx != -1:
                    self.source_combo.setCurrentIndex(idx)
                dialog.accept()
        list_widget.itemDoubleClicked.connect(lambda _: select_source())
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(select_source)
        btns.rejected.connect(dialog.reject)
        layout.addWidget(btns)
        dialog.exec_()

    def update_book_parts(self):
        self.book_part_combo.clear()
        self.book_part_combo.addItem('Choose Book Part', '')
        for code, name in self.db.get('book_parts', {}).items():
            display = f"{name} ({code})"
            self.book_part_combo.addItem(display, code)
        self.update_record_code()

    def update_record_code(self):
        # Auto-increment record code for the selected owner/type/record_name
        owner_id = self.owner_combo.currentData()
        type_code = self.type_combo.currentData()
        record_name = self.record_name_edit.text().strip()
        if not owner_id or not type_code or not record_name:
            self.record_code_edit.setText("")
            return
        # Ensure nested mapping exists
        if 'record_codes' not in self.db:
            self.db['record_codes'] = {}
        key = f"{owner_id}_{type_code}"
        if key not in self.db['record_codes'] or not isinstance(self.db['record_codes'][key], dict):
            self.db['record_codes'][key] = {}
        code_map = self.db['record_codes'][key]
        # If record_name already exists, use its code
        # Fix any existing '000' codes in mapping (auto-correct to next available code)
        used_codes = set()
        to_fix = []
        for k, v in code_map.items():
            if v.isdigit() and v != '000':
                used_codes.add(int(v))
            elif v == '000':
                to_fix.append(k)
        for fix_name in to_fix:
            next_code = 1
            while next_code in used_codes:
                next_code += 1
            code_map[fix_name] = str(next_code).zfill(3)
            used_codes.add(next_code)
            self.save_db()
        # Now assign code for current record_name
        if record_name in code_map and code_map[record_name] != '000':
            code = code_map[record_name]
        else:
            next_code = 1
            while next_code in used_codes:
                next_code += 1
            code = str(next_code).zfill(3)
            code_map[record_name] = code
            self.save_db()
        # Final guard: if code is '000', forcibly correct it
        if code == '000':
            next_code = 1
            while next_code in used_codes:
                next_code += 1
            code = str(next_code).zfill(3)
            code_map[record_name] = code
            self.save_db()
        self.record_code_edit.setText(code)

    def validate_record_code(self):
        # Call this before processing files to ensure no duplicate codes
        owner_id = self.owner_combo.currentData()
        type_code = self.type_combo.currentData()
        record_name = self.record_name_edit.text().strip()
        code = self.record_code_edit.text().strip()
        if not owner_id or not type_code or not record_name or not code:
            return True  # Let other validation handle empty fields
        key = f"{owner_id}_{type_code}"
        if 'record_codes' not in self.db:
            self.db['record_codes'] = {}
        if key not in self.db['record_codes'] or not isinstance(self.db['record_codes'][key], dict):
            self.db['record_codes'][key] = {}
        code_map = self.db['record_codes'][key]
        # Check if code is used for another record name
        for name, val in code_map.items():
            if name != record_name and val == code:
                QMessageBox.warning(self, "Duplicate Record Code", f"The code {code} is already assigned to '{name}'. Please choose a different code.")
                return False
        return True

    def browse_source(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Source Folder")
        if folder:
            self.source_edit.setText(folder)
            # Set record name to the second last folder in the path
            parent_folder = os.path.dirname(folder)
            record_name = os.path.basename(parent_folder) if parent_folder and os.path.basename(parent_folder) else os.path.basename(folder)
            self.record_name_edit.setText(record_name)
            self.update_record_info_dropdowns()

    def browse_destination(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Destination Folder")
        if folder:
            self.dest_edit.setText(folder)


    
    def setup_log_area(self, layout):
        group = QGroupBox("Log")
        group.setStyleSheet("""
            QGroupBox {
                border: 1.5px solid #b4bcd0;
                border-radius: 12px;
                margin-top: 10px;
                background-color: #f5f7fa;
                padding: 8px 8px 8px 8px;
                font-weight: bold;
                font-size: 15px;
            }
        """)
        log_layout = QVBoxLayout()
        log_layout.setSpacing(10)
        log_layout.setContentsMargins(12, 8, 12, 8)
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setFixedHeight(60)
        self.log_area.setStyleSheet("""
            QTextEdit {
                background-color: #f6f8fa;
                border: 1px solid #d2d7df;
                border-radius: 6px;
                padding: 5px;
                font-family: 'Consolas', 'monospace';
                font-size: 13px;
                font-weight: bold;
            }
        """)
        log_layout.addWidget(self.log_area)
        # Progress bar for loading/processing
        from PyQt5.QtWidgets import QProgressBar
        self.progress_bar = QProgressBar()
        from PyQt5.QtCore import Qt
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setVisible(False)
        self.progress_bar.setAlignment(Qt.AlignCenter)
        self.progress_bar.setFormat('%p%')
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #b4bcd0;
                border-radius: 6px;
                background: #e7eaf0;
                height: 22px;
                margin-top: 2px;
            }
            QProgressBar::chunk {
                background-color: #4f8cff;
                border-radius: 6px;
            }
        """)
        log_layout.addWidget(self.progress_bar)
        group.setLayout(log_layout)
        layout.addWidget(group, 1)
    
    def show_management_window(self, db_type):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Manage {db_type.replace('_', ' ').title()}")
        dialog.setMinimumSize(400, 500)
        
        layout = QVBoxLayout(dialog)
        
        # Optional search bar for record owners
        search_bar = None
        if db_type == 'record_owners':
            search_bar = QLineEdit()
            search_bar.setPlaceholderText("Search Record Owner...")
            # Add search bar BEFORE list widget
            layout.addWidget(search_bar)
        # List widget
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)
        
        # For search to work, always cache all items for record owners
        self._all_items = []
        
        # Form for adding/editing
        form = QFormLayout()
        
        self.code_edit = QLineEdit()
        self.name_edit = QLineEdit()
        
        form.addRow("Code:", self.code_edit)
        form.addRow("Name:", self.name_edit)
        
        layout.addLayout(form)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        add_btn = QPushButton("Add/Update")
        add_btn.clicked.connect(lambda: self.save_item(db_type))
        
        delete_btn = QPushButton("Delete")
        delete_btn.clicked.connect(lambda: self.delete_item(db_type))
        
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(delete_btn)
        
        layout.addLayout(btn_layout)
        
        # Save original load_items to restore later
        orig_load_items = self.load_items
        self.load_items(db_type)
        
        # Connect selection changed
        self.list_widget.itemSelectionChanged.connect(self.on_item_selected)
        
        # Add search functionality for record owners
        if db_type == 'record_owners' and search_bar:
            def filter_items():
                text = search_bar.text().lower()
                self.list_widget.clear()
                for code, name in self._all_items:
                    if text in code.lower() or text in name.lower():
                        self.list_widget.addItem(f"{code}: {name}")
            def load_items_with_cache(db_type):
                self.list_widget.clear()
                self._all_items = list(self.db[db_type].items())
                for code, name in self._all_items:
                    self.list_widget.addItem(f"{code}: {name}")
            search_bar.textChanged.connect(filter_items)
            # Override load_items for this dialog only
            self.load_items = load_items_with_cache
            self.load_items(db_type)
        
        dialog.exec_()
        # Restore original load_items after dialog closes
        self.load_items = orig_load_items
    
    def load_items(self, db_type):
        self.list_widget.clear()
        for code, name in self.db[db_type].items():
            self.list_widget.addItem(f"{code}: {name}")
    
    def on_item_selected(self):
        selected = self.list_widget.currentItem()
        if selected:
            code, name = selected.text().split(":", 1)
            self.code_edit.setText(code.strip())
            self.name_edit.setText(name.strip())
    
    def save_item(self, db_type):
        code = self.code_edit.text().strip()
        name = self.name_edit.text().strip()
        
        if not code or not name:
            QMessageBox.warning(self, "Error", "Both code and name are required")
            return
        
        self.db[db_type][code] = name
        self.save_db()
        self.load_items(db_type)
        self.code_edit.clear()
        self.name_edit.clear()
        self.update_record_info_dropdowns()
    
    def delete_item(self, db_type):
        selected = self.list_widget.currentItem()
        if not selected:
            QMessageBox.warning(self, "Error", "Please select an item to delete")
            return
            
        item = selected.text()
        code = item.split(":")[0].strip()
        
        reply = QMessageBox.question(
            self, 
            'Confirm Delete', 
            f'Delete {item}?',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.db[db_type].pop(code, None)
            self.save_db()
            self.load_items(db_type)
            self.update_record_info_dropdowns()
    
    def configure_renaming_fields(self):
        """Open a dialog to configure which fields to include in the renaming"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Configure Renaming Fields")
        dialog.setMinimumSize(400, 400)
        
        layout = QVBoxLayout(dialog)
        
        # Available fields
        available_fields = [
            ('sources', 'Source'),
            ('locations', 'Location'),
            ('record_owners', 'Record Owner'),
            ('record_types', 'Record Type'),
            ('record_name', 'Record Name'),
            ('record_type_code', 'Type Code')
        ]
        
        # Current fields
        current_fields = [f[0] for f in self.renaming_fields]
        
        # Create list widget
        list_widget = QListWidget()
        
        # Add checkboxes for each field
        for field_id, field_name in available_fields:
            item = QListWidgetItem(field_name)
            item.setData(Qt.ItemDataRole.UserRole, field_id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if field_id in current_fields else Qt.CheckState.Unchecked)
            list_widget.addItem(item)
        
        # Add move up/down buttons
        btn_up = QPushButton("Move Up")
        btn_down = QPushButton("Move Down")
        
        def move_item(direction):
            current_row = list_widget.currentRow()
            if current_row >= 0:
                new_row = current_row + direction
                if 0 <= new_row < list_widget.count():
                    item = list_widget.takeItem(current_row)
                    list_widget.insertItem(new_row, item)
                    list_widget.setCurrentRow(new_row)
        
        btn_up.clicked.connect(lambda: move_item(-1))
        btn_down.clicked.connect(lambda: move_item(1))
        
        # Button layout
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(btn_up)
        btn_layout.addWidget(btn_down)
        
        # Dialog buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        
        # Add widgets to layout
        layout.addWidget(QLabel("Select and order fields to include in the renaming:"))
        layout.addWidget(list_widget)
        layout.addLayout(btn_layout)
        layout.addWidget(button_box)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # Save the new field order and selection
            self.renaming_fields = []
            for i in range(list_widget.count()):
                item = list_widget.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    field_id = item.data(Qt.ItemDataRole.UserRole)
                    field_name = next(name for id, name in available_fields if id == field_id)
                    self.renaming_fields.append((field_id, field_name))
            
            # Save to config
            self.save_config()
    
    def process_files(self):
        # Show progress bar
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.progress_bar.setFormat('%p%')
        source = self.source_edit.text()
        dest = self.dest_edit.text()
        record_name = self.record_name_edit.text()
        source_code = self.source_combo.currentData() or ''
        location_code = self.location_combo.currentData() or ''
        owner_id = self.owner_combo.currentData() or ''
        type_code = self.type_combo.currentData() or ''
        book_part = self.book_part_combo.currentData() or ''
        record_code = self.record_code_edit.text().zfill(3)

        # FINAL GUARD: Prevent use of '000' as record_code
        if record_code == '000':
            # Find the correct mapping for this owner/type group
            key = f"{owner_id}_{type_code}"
            if 'record_codes' not in self.db:
                self.db['record_codes'] = {}
            if key not in self.db['record_codes'] or not isinstance(self.db['record_codes'][key], dict):
                self.db['record_codes'][key] = {}
            code_map = self.db['record_codes'][key]
            used_codes = set()
            for v in code_map.values():
                if v.isdigit() and v != '000':
                    used_codes.add(int(v))
            next_code = 1
            while next_code in used_codes:
                next_code += 1
            record_code = str(next_code).zfill(3)
            code_map[record_name] = record_code
            self.save_db()
            self.record_code_edit.setText(record_code)

        if not all([source, dest, record_name, source_code, location_code, owner_id, type_code, book_part, record_code]):
            QMessageBox.warning(self, "Missing Fields", "Please fill all required fields.")
            return

        # Map record type to code for {RECORD_TYPE_CODE}
        type_map = {
            "Record": "RE",
            "Cover": "CO",
            "Index/Suchi": "IN"
        }
        record_type_code = type_map.get(self.db['record_types'].get(type_code, type_code), type_code)

        # Pattern: {SOURCE_CODE}_{LOCATION_CODE}_{RECORD_OWNER_ID}_{RECORD_TYPE_CODE}_{RECORD_CODE}_{BOOK_PART}_{5D}.{ext}
        processed = 0
        skipped = 0
        error_files = []
        # Validate record code uniqueness before processing
        if not self.validate_record_code():
            return
        # Prepare to collect (old, new) image name pairs for CSV
        csv_rows = []
        # Count total files to process for progress bar
        total_files = 0
        for root, _, files in os.walk(source):
            for file in files:
                if file.lower().endswith(('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.pdf')):
                    total_files += 1
        processed_files = 0
        for root, _, files in os.walk(source):
            for file in files:
                if file.lower().endswith(('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.pdf')):
                    # Extract the last number before extension
                    name_wo_ext = os.path.splitext(file)[0]
                    import re
                    last_num = None
                    # 1. Try to extract number in parentheses at the end: e.g. _(013)
                    paren_match = re.search(r'_\((\d+)\)$', name_wo_ext)
                    if paren_match:
                        last_num = paren_match.group(1).lstrip('0') or '0'
                        last_num = last_num.zfill(5)
                    else:
                        # 2. Otherwise, extract the last group of digits, remove leading zeros, pad to 5
                        found = re.findall(r'(\d+)(?!.*\d)', name_wo_ext)
                        if found:
                            num = found[-1].lstrip('0') or '0'
                            last_num = num.zfill(5)
                    if not last_num:
                        error_files.append(file)
                        continue
                    ext = os.path.splitext(file)[1].lower()
                    new_filename = f"{source_code}_{location_code}_{owner_id}_{type_code}_{record_code}_{book_part}_{last_num}{ext}"
                    rel_path = os.path.relpath(root, source)
                    dest_path = os.path.join(dest, rel_path)
                    os.makedirs(dest_path, exist_ok=True)
                    src_file = os.path.join(root, file)
                    dest_file = os.path.join(dest_path, new_filename)
                    if os.path.exists(dest_file):
                        self.log_message(f"Skipped (exists): {file} -> {new_filename}")
                        skipped += 1
                    else:
                        shutil.copy2(src_file, dest_file)
                        self.log_message(f"Processed: {file} -> {new_filename}")
                        processed += 1
                    # Add row for CSV (always, even if skipped, for full log)
                    csv_rows.append((file, new_filename))
                    # Update progress bar
                    processed_files += 1
                    if total_files > 0:
                        percent = int(processed_files * 100 / total_files)
                        self.progress_bar.setValue(percent)
                        QApplication.processEvents()

        # Write/append CSV to the second last folder of destination path
        import csv
        dest_path_obj = Path(dest)
        if len(dest_path_obj.parts) >= 2:
            second_last_folder = dest_path_obj.parts[-2]
            parent_of_dest = dest_path_obj.parent
            csv_filename = f"{second_last_folder}.csv"
            csv_file_path = parent_of_dest / csv_filename
            # Append rows, but keep header only once if file exists and is properly formatted
            write_header = not csv_file_path.exists()
            # If file exists, check if it has the correct header
            if csv_file_path.exists():
                try:
                    with open(csv_file_path, 'r', newline='', encoding='utf-8') as f:
                        reader = csv.reader(f)
                        first_row = next(reader, None)
                        if first_row != ["Old Image Name", "New Image Name"]:
                            write_header = True
                except Exception:
                    write_header = True
            with open(csv_file_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if write_header:
                    writer.writerow(["Old Image Name", "New Image Name"])
                for row in csv_rows:
                    writer.writerow(row)

        # Update record_codes in DB for the specific record name
        key = f"{owner_id}_{type_code}"
        record_name = self.record_name_edit.text().strip()
        if not owner_id or not type_code or not record_name:
            return
        if 'record_codes' not in self.db:
            self.db['record_codes'] = {}
        if key not in self.db['record_codes'] or not isinstance(self.db['record_codes'][key], dict):
            self.db['record_codes'][key] = {}
        code_map = self.db['record_codes'][key]
        code_map[record_name] = record_code
        self.save_db()
        msg = f"Processing complete!\nProcessed: {processed}\nSkipped: {skipped}"
        # Hide progress bar after processing
        self.progress_bar.setVisible(False)

        if error_files:
            msg += f"\nFiles skipped due to missing number: {', '.join(error_files[:5])}"
            if len(error_files) > 5:
                msg += f" ...and {len(error_files)-5} more."
            QMessageBox.warning(self, "Some files could not be renamed", msg)
        else:
            QMessageBox.information(self, "Complete", msg)

    
    def log_message(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_area.append(f"[{timestamp}] {message}")

    def show_record_codes_dialog(self):
        """Show a dialog with all record codes organized by record owner with edit/delete functionality"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Record Codes Management")
        dialog.setMinimumSize(900, 600)
        
        layout = QVBoxLayout(dialog)
        
        # Search bar
        search_layout = QHBoxLayout()
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Search by owner, type, name, or code...")
        search_icon = self.style().standardIcon(QStyle.SP_FileDialogContentsView)
        search_bar.addAction(search_icon, QLineEdit.LeadingPosition)
        
        # Add search bar to layout
        search_layout.addWidget(search_bar)
        layout.addLayout(search_layout)
        
        # Create table widget with better styling
        table = QTableWidget()
        table.setColumnCount(5)  # Owner, Type, Name, Code, Actions
        table.setHorizontalHeaderLabels(["Record Owner", "Record Type", "Record Name", "Code", "Actions"])
        
        # Configure header
        header = table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignLeft)
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # Owner
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Type
        header.setSectionResizeMode(2, QHeaderView.Stretch)           # Name (takes remaining space)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Code
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Actions
        
        # Set row height
        table.verticalHeader().setDefaultSectionSize(36)
        table.verticalHeader().setVisible(False)
        
        # Enable sorting and selection
        table.setSortingEnabled(True)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        
        # Styling
        table.setStyleSheet("""
            QTableWidget {
                background-color: #ffffff;
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                gridline-color: #f0f0f0;
                font-size: 12px;
            }
            QHeaderView::section {
                background-color: #f8f9fa;
                padding: 8px;
                border: none;
                border-right: 1px solid #e0e0e0;
                font-weight: bold;
                color: #333333;
            }
            QTableWidget::item {
                padding: 4px 8px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
                color: #000000;
            }
        """)
        
        # Set alternating row colors
        table.setAlternatingRowColors(True)
        table.setStyleSheet(table.styleSheet() + """
            QTableWidget {
                alternate-background-color: #f8f9fa;
            }
        """)
        
        # Store row data for editing
        row_data = []
        
        def edit_record(row):
            # Get current data
            owner_item = table.item(row, 0)
            type_item = table.item(row, 1)
            name_item = table.item(row, 2)
            code_item = table.item(row, 3)
            
            # Get owner_id from the owner text (which is in format "Name (ID)")
            owner_text = owner_item.text()
            owner_id = owner_text[owner_text.rfind('(')+1:-1]
            
            # Get record type ID
            type_text = type_item.text()
            type_id = type_text[type_text.rfind('(')+1:-1] if '(' in type_text else ''
            
            # Create edit dialog
            edit_dialog = QDialog(dialog)
            edit_dialog.setWindowTitle("Edit Record")
            edit_layout = QFormLayout(edit_dialog)
            
            # Record name
            name_edit = QLineEdit(name_item.text())
            edit_layout.addRow("Record Name:", name_edit)
            
            # Code
            code_edit = QLineEdit(code_item.text())
            edit_layout.addRow("Code:", code_edit)
            
            # Buttons
            btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            btn_box.accepted.connect(edit_dialog.accept)
            btn_box.rejected.connect(edit_dialog.reject)
            edit_layout.addRow(btn_box)
            
            if edit_dialog.exec_() == QDialog.Accepted:
                new_name = name_edit.text().strip()
                new_code = code_edit.text().strip()
                
                if new_name and new_code:
                    # Update the table
                    name_item.setText(new_name)
                    code_item.setText(new_code)
                    
                    # Update the database
                    key = f"{owner_id}_{type_id}"
                    if key in self.db['record_codes'] and name_item.data(Qt.UserRole + 1) in self.db['record_codes'][key]:
                        # Remove old entry if name changed
                        if name_item.data(Qt.UserRole + 1) != new_name:
                            del self.db['record_codes'][key][name_item.data(Qt.UserRole + 1)]
                        # Add/update with new data
                        self.db['record_codes'][key][new_name] = new_code
                        name_item.setData(Qt.UserRole + 1, new_name)  # Update stored name
                        self.save_db()
        
        def delete_record(row):
            owner_item = table.item(row, 0)
            name_item = table.item(row, 2)
            
            # Get owner_id from the owner text (which is in format "Name (ID)")
            owner_text = owner_item.text()
            owner_id = owner_text[owner_text.rfind('(')+1:-1]
            
            # Get record type ID
            type_item = table.item(row, 1)
            type_text = type_item.text()
            type_id = type_text[type_text.rfind('(')+1:-1] if '(' in type_text else ''
            
            # Confirm deletion
            reply = QMessageBox.question(
                dialog, 
                'Confirm Deletion', 
                f'Are you sure you want to delete this record?\n\nRecord: {name_item.text()}\nOwner: {owner_text}\nCode: {table.item(row, 3).text()}',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # Remove from database
                key = f"{owner_id}_{type_id}"
                if key in self.db['record_codes'] and name_item.data(Qt.UserRole + 1) in self.db['record_codes'][key]:
                    del self.db['record_codes'][key][name_item.data(Qt.UserRole + 1)]
                    # Remove the key if no more records for this owner+type
                    if not self.db['record_codes'][key]:
                        del self.db['record_codes'][key]
                    self.save_db()
                    # Refresh the table
                    populate_table()
        
        # Populate table with record codes
        def populate_table():
            table.setRowCount(0)
            row_data.clear()
            
            filter_text = search_bar.text().lower()
            
            # Get all record owners
            for owner_id, owner_name in sorted(self.db['record_owners'].items(), key=lambda x: x[1].lower()):
                    
                # Get record types for this owner
                for type_id, type_name in self.db['record_types'].items():
                    key = f"{owner_id}_{type_id}"
                    if key in self.db['record_codes']:
                        record_data = self.db['record_codes'][key]
                        # Handle both string and dictionary formats
                        if isinstance(record_data, str):
                            # For backward compatibility with old format
                            record_items = [('', record_data)]
                        else:
                            # New format with record names as keys
                            record_items = record_data.items()
                            
                        for record_name, code in record_items:
                            # Ensure code is string
                            code = str(code)
                            # Apply filter
                            if (filter_text in owner_name.lower() or 
                                filter_text in type_name.lower() or
                                filter_text in record_name.lower() or 
                                filter_text in code.lower()):
                                
                                row = table.rowCount()
                                table.insertRow(row)
                                
                                # Store the original record name for editing
                                table.setItem(row, 0, QTableWidgetItem(f"{owner_name} ({owner_id})"))
                                table.setItem(row, 1, QTableWidgetItem(f"{type_name} ({type_id})"))
                                
                                name_item = QTableWidgetItem(record_name or "(No name)")
                                name_item.setData(Qt.UserRole + 1, record_name)  # Store original name for editing
                                table.setItem(row, 2, name_item)
                                
                                code_item = QTableWidgetItem(code)
                                table.setItem(row, 3, code_item)
                                
                                # Action buttons with better styling
                                btn_widget = QWidget()
                                btn_layout = QHBoxLayout(btn_widget)
                                btn_layout.setContentsMargins(5, 2, 5, 2)
                                btn_layout.setSpacing(6)
                                
                                # Edit button
                                edit_btn = QPushButton("Edit")
                                edit_btn.setFixedSize(60, 26)
                                edit_btn.setStyleSheet("""
                                    QPushButton {
                                        background-color: #4a90e2;
                                        color: white;
                                        border: none;
                                        border-radius: 4px;
                                        padding: 2px 8px;
                                        font-size: 11px;
                                    }
                                    QPushButton:hover {
                                        background-color: #3a7bc8;
                                    }
                                    QPushButton:pressed {
                                        background-color: #2c6cb0;
                                    }
                                """)
                                edit_btn.clicked.connect(lambda _, r=row: edit_record(r))
                                
                                # Delete button
                                delete_btn = QPushButton("Delete")
                                delete_btn.setFixedSize(60, 26)
                                delete_btn.setStyleSheet("""
                                    QPushButton {
                                        background-color: #ff6b6b;
                                        color: white;
                                        border: none;
                                        border-radius: 4px;
                                        padding: 2px 8px;
                                        font-size: 11px;
                                    }
                                    QPushButton:hover {
                                        background-color: #e05a5a;
                                    }
                                    QPushButton:pressed {
                                        background-color: #c74a4a;
                                    }
                                """)
                                delete_btn.clicked.connect(lambda _, r=row: delete_record(r))
                                
                                btn_layout.addWidget(edit_btn)
                                btn_layout.addWidget(delete_btn)
                                btn_layout.setAlignment(Qt.AlignCenter)
                                
                                table.setCellWidget(row, 4, btn_widget)
                                
                                # Store row data
                                row_data.append({
                                    'owner_id': owner_id,
                                    'type_id': type_id,
                                    'record_name': record_name,
                                    'code': code
                                })
        
        # Connect search bar
        search_bar.textChanged.connect(populate_table)
        
        # Add table to layout
        layout.addWidget(table)
        
        # Add buttons layout with better styling
        buttons_layout = QHBoxLayout()
        buttons_layout.setContentsMargins(0, 10, 0, 0)
        buttons_layout.setSpacing(10)
        
        # Refresh button with icon
        refresh_btn = QPushButton("Refresh")
        refresh_icon = self.style().standardIcon(QStyle.SP_BrowserReload)
        refresh_btn.setIcon(refresh_icon)
        refresh_btn.setStyleSheet("""
            QPushButton {
                padding: 6px 12px;
                background-color: #f8f9fa;
                border: 1px solid #ced4da;
                border-radius: 4px;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #e2e6ea;
            }
            QPushButton:pressed {
                background-color: #d6dbe0;
            }
        """)
        refresh_btn.clicked.connect(populate_table)
        
        # Close button with icon
        close_btn = QPushButton("Close")
        close_icon = self.style().standardIcon(QStyle.SP_DialogCloseButton)
        close_btn.setIcon(close_icon)
        close_btn.setStyleSheet("""
            QPushButton {
                padding: 6px 12px;
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 4px;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
            QPushButton:pressed {
                background-color: #4e555b;
            }
        """)
        close_btn.clicked.connect(dialog.accept)
        
        buttons_layout.addStretch()
        buttons_layout.addWidget(refresh_btn)
        buttons_layout.addWidget(close_btn)
        
        layout.addLayout(buttons_layout)
        
        # Set dialog styles
        dialog.setStyleSheet("""
            QDialog {
                background-color: #ffffff;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #ced4da;
                border-radius: 4px;
                font-size: 13px;
                min-width: 300px;
            }
            QLineEdit:focus {
                border: 1px solid #80bdff;
                outline: none;
            }
        """)
        
        # Initial population
        populate_table()
        
        # Show dialog
        dialog.exec_()
    
    def load_db(self):
        try:
            # Create directory if it doesn't exist
            db_dir = os.path.dirname(self.db_path)
            if db_dir and not os.path.exists(db_dir):
                os.makedirs(db_dir, exist_ok=True)
                
            if os.path.exists(self.db_path):
                with open(self.db_path, 'r') as f:
                    self.db = json.load(f)
            # Ensure all required keys exist
            for key in ['sources', 'locations', 'record_owners', 'record_types', 'book_parts', 'record_codes']:
                if key not in self.db:
                    self.db[key] = {}  # Add missing key as empty dict
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load database: {e}")
        self.update_record_info_dropdowns()
    
    def save_db(self):
        try:
            # Create directory if it doesn't exist
            db_dir = os.path.dirname(self.db_path)
            if db_dir and not os.path.exists(db_dir):
                os.makedirs(db_dir, exist_ok=True)
                
            with open(self.db_path, 'w') as f:
                json.dump(self.db, f, indent=2)
        except Exception as e:
            self.log_message(f"Error saving database to {self.db_path}: {e}")
            # Try to fall back to local db.json if there's an error
            if self.db_path != 'db.json':
                self.db_path = 'db.json'
                self.save_db()

    def export_data(self):
        from PyQt5.QtWidgets import QInputDialog, QFileDialog, QMessageBox
        formats = ["JSON", "XLSX"]
        fmt, ok = QInputDialog.getItem(self, "Export Format", "Choose export format:", formats, 0, False)
        if not ok:
            return
        if fmt == "JSON":
            path, _ = QFileDialog.getSaveFileName(self, "Export as JSON", "db_export.json", "JSON Files (*.json)")
            if not path:
                return
            try:
                with open(path, 'w') as f:
                    json.dump(self.db, f, indent=2)
                QMessageBox.information(self, "Export", f"Exported data as JSON to {path}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", str(e))
        else:
            try:
                import openpyxl
                from openpyxl import Workbook
            except ImportError:
                QMessageBox.critical(self, "Missing Dependency", "openpyxl is required for XLSX export. Please install it with pip install openpyxl.")
                return
            path, _ = QFileDialog.getSaveFileName(self, "Export as XLSX", "db_export.xlsx", "Excel Files (*.xlsx)")
            if not path:
                return
            wb = Workbook()
            for key in ['sources','locations','record_owners','record_types','book_parts','record_codes']:
                ws = wb.create_sheet(title=key)
                if key != 'record_codes':
                    ws.append(["Code", "Name"])
                    for k, v in self.db.get(key, {}).items():
                        ws.append([k, v])
                else:
                    ws.append(["Owner_Type", "Record Name", "Code"])
                    for owner_type, val in self.db.get('record_codes', {}).items():
                        if isinstance(val, dict):
                            for record_name, code in val.items():
                                ws.append([owner_type, record_name, code])
                        else:
                            ws.append([owner_type, "", val])
            # Remove the default sheet if empty
            if 'Sheet' in wb.sheetnames and not wb['Sheet'].max_row:
                wb.remove(wb['Sheet'])
            try:
                wb.save(path)
                QMessageBox.information(self, "Export", f"Exported data as XLSX to {path}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", str(e))

    def import_data(self):
        from PyQt5.QtWidgets import QInputDialog, QFileDialog, QMessageBox
        formats = ["JSON", "XLSX"]
        fmt, ok = QInputDialog.getItem(self, "Import Format", "Choose import format:", formats, 0, False)
        if not ok:
            return
        if fmt == "JSON":
            path, _ = QFileDialog.getOpenFileName(self, "Import from JSON", "", "JSON Files (*.json)")
            if not path:
                return
            try:
                with open(path, 'r') as f:
                    db = json.load(f)
                # Ensure all keys exist
                for key in ['sources','locations','record_owners','record_types','book_parts','record_codes']:
                    if key not in db:
                        db[key] = {}
                self.db = db
                self.save_db()
                self.update_record_info_dropdowns()
                QMessageBox.information(self, "Import", f"Imported data from JSON {path}")
            except Exception as e:
                QMessageBox.critical(self, "Import Error", str(e))
        else:
            try:
                import openpyxl
            except ImportError:
                QMessageBox.critical(self, "Missing Dependency", "openpyxl is required for XLSX import. Please install it with pip install openpyxl.")
                return
            path, _ = QFileDialog.getOpenFileName(self, "Import from XLSX", "", "Excel Files (*.xlsx)")
            if not path:
                return
            try:
                wb = openpyxl.load_workbook(path)
                db = {k:{} for k in ['sources','locations','record_owners','record_types','book_parts','record_codes']}
                for key in db:
                    if key in wb.sheetnames:
                        ws = wb[key]
                        rows = list(ws.iter_rows(values_only=True))
                        if not rows or len(rows)<2:
                            continue
                        for row in rows[1:]:
                            if row[0] is not None:
                                db[key][str(row[0])] = row[1] if row[1] is not None else ''
                self.db = db
                self.save_db()
                self.update_record_info_dropdowns()
                QMessageBox.information(self, "Import", f"Imported data from XLSX {path}")
            except Exception as e:
                QMessageBox.critical(self, "Import Error", str(e))

if __name__ == "__main__":
    import sys
    import os
    from PyQt5.QtGui import QIcon
    app = QApplication(sys.argv)
    # Set the application icon globally for taskbar
    app_dir = os.path.dirname(os.path.abspath(__file__))
    icon_path = os.path.join(app_dir, 'Icon.ico')
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    # Set Fusion style for a modern look
    app.setStyle('Fusion')
    
    # Set application style
    app.setStyleSheet("""
        QMainWindow, QDialog {
            background-color: #f5f5f5;
            font-size: 16px;
            font-family: 'Segoe UI', 'Arial', sans-serif;
        }
        QGroupBox {
            border: 1px solid #ddd;
            border-radius: 4px;
            margin-top: 10px;
            padding-top: 10px;
            font-size: 17px;
            font-weight: bold;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 3px;
            font-size: 18px;
        }
        QLabel {
            font-size: 16px;
        }
        QPushButton {
            padding: 7px 14px;
            border: 1px solid #ccc;
            border-radius: 4px;
            background-color: #f8f9fa;
            font-size: 16px;
        }
        QPushButton:hover {
            background-color: #e9ecef;
        }
        QLineEdit, QComboBox, QTextEdit, QListWidget {
            padding: 7px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 16px;
        }
        QTextEdit, QListWidget {
            background-color: white;
        }
        QMenuBar, QMenu {
            font-size: 16px;
        }
        QDialogButtonBox QPushButton {
            font-size: 16px;
        }
    """)
    
    window = RecordRenamerApp()
    window.show()
    sys.exit(app.exec_())

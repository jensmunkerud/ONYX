import os
import sys
import pickle
from mailHeader import MailHeader
from sendMail import *
from readMail import *
# pyinstaller --hidden-import=PyQt6.sip --hidden-import=PyQt6.QtCore --hidden-import=PyQt6.QtGui --hidden-import=PyQt6.QtWidgets --noconsole main.py 
# Gmail API utils
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# PyQt
from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6 import uic, QtWebEngineWidgets
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtWidgets import * # QApplication, QMainWindow
from PyQt6.QtGui import QPalette, QColor, QIcon
from PyQt6 import QtWidgets, uic, QtCore
from PyQt6.QtGui import QKeySequence, QShortcut

# Request all access (permission to read/send/receive emails, manage the inbox, and more)
SCOPES = ['https://mail.google.com/']

darkMode = True

def gmail_authenticate():
# Authenticates the mail (once), generates pickle file.
	creds = None
	# the file token.pickle stores the user's access and refresh tokens, and is
	# created automatically when the authorization flow completes for the first time
	if os.path.exists("token.pickle"):
		with open("token.pickle", "rb") as token:
			creds = pickle.load(token)
	# if there are no (valid) credentials available, let the user log in.
	if not creds or not creds.valid:
		if creds and creds.expired and creds.refresh_token:
			creds.refresh(Request())
		else:
			flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
			creds = flow.run_local_server(port=0)
		# save the credentials for the next run
		with open("token.pickle", "wb") as token:
			pickle.dump(creds, token)
	return build('gmail', 'v1', credentials=creds)


class FetchEmailsThread(QThread):
	emailFetched = pyqtSignal(dict)

	def __init__(self):
		super().__init__()
		self.service = gmail_authenticate()

	def run(self):
		"""Fetch emails and emit signals when new emails arrive."""
		messages = search_messages(self.service, "", 20)
		print(f"Found {len(messages)} results")
		for msg in messages:
			emailData = read_message(self.service, msg)
			self.emailFetched.emit(emailData)  # Send signal with indexPath


class MainWindow(QMainWindow):
# The main class for the window that house the whole application
	def __init__(self):
		super().__init__()
		self.ui = uic.loadUi('UI/dashboard.ui', self)
		self.setWindowIcon(QIcon("logo.png"))
		
		# Handles feed container
		self.feedView = self.findChild(QtWidgets.QScrollArea, "mailFeedScrollarea")
		self.container_widget = QWidget()
		self.container_layout = QVBoxLayout(self.container_widget)
		self.feedView.setWidget(self.container_widget)
		self.feedView.setWidgetResizable(True)

		# Handles the HTML widget
		self.htmlView = self.findChild(QtWebEngineWidgets.QWebEngineView, "webEngineView")
		self.htmlView.settings().setAttribute(QWebEngineSettings.WebAttribute.ForceDarkMode, darkMode)
		self.htmlView.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
		self.htmlView.settings().setAttribute(QWebEngineSettings.WebAttribute.AutoLoadImages, True)
		self.htmlView.settings().setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
		
		# Create CMD+Q shortcut
		self.quit_shortcut = QShortcut(QKeySequence("Cmd+W"), self)
		self.quit_shortcut.activated.connect(QApplication.instance().quit)

		# Start fetching emails in background
		self.fetch_thread = FetchEmailsThread()
		self.fetch_thread.emailFetched.connect(self.addMailFeed)  # Connect signal to method
		self.fetch_thread.start()

		self.splitter = QSplitter(Qt.Orientation.Horizontal)
		self.splitter.addWidget(self.feedView)
		self.splitter.addWidget(self.htmlView)
		self.splitter.setSizes([200, 600])
		self.setCentralWidget(self.splitter)

		self.show()
	
	def addMailFeed(self, email_data):
		newWidget = MailHeader(email_data, self.htmlView)
		self.container_layout.addWidget(newWidget)

# Login menu
class Login(QWidget):
	def __init__(self):
		super().__init__()
		self.ui = uic.loadUi('UI/login.ui', self)

		# authenticate when the login button is clicked
		self.ui.btn_login.clicked.connect(self.authenticate)

		self.show()
		
	def authenticate(self):
		email = self.email_line_edit.text()
		password = self.password_line_edit.text()

		if email == 'john@test.com' and password == '123456':
			QMessageBox.information(self, 'Success',"You're logged in!")
		else:
			QMessageBox.critical(self, 'Error',"Invalid email or password.")


if __name__ == "__main__":
# Main function: Starts the GUI window and fetches latest mails, populates lists.
	app = QApplication(sys.argv)
	window = MainWindow()
	window.show()
	# loginWindow = Login()
	
	# get the Gmail API service
	service = gmail_authenticate()

	sys.exit(app.exec())



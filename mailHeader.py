from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy, QPushButton
from PyQt6 import uic
import os
from PyQt6 import uic, QtWebEngineWidgets
from PyQt6.QtCore import QUrl

def loadPlainText(plain_text):
	html_content = f"""
	<html>
		<body>
			<pre>{plain_text}</pre>
		</body>
	</html>
	"""
	return html_content

class MailHeader(QWidget):
	def __init__(self, emailData, htmlView, parent=None):
		super().__init__(parent)
		self.windowRef = htmlView
		self.body = emailData.get("bodyText")
		self.webpageLocation = None
		# if os.path.exists(email_data["index_html_path"]):
		if (emailData["indexHtmlPath"] != None):
			self.webpageLocation = emailData["indexHtmlPath"]
		# Load the UI only once and set up the layout manually
		uic.loadUi('UI/mailHeader.ui', self)
		self.minText = emailData["subject"]
		# Find and set the text for the labels (assumes the labels are named headerLabel and dateLabel in the UI)
		self.findChild(QLabel, "headerLabel").setText(self.minText)
		self.findChild(QLabel, "dateLabel").setText(emailData["date"])
		self.findChild(QPushButton, "mailButton").clicked.connect(self.buttonClicked)
		# Ensure that the widget is resized properly based on its content
		# self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

		# If the layout is not set in the UI, set a layout manually here:
		# For instance, you can wrap labels in a vertical layout if necessary
		layout = QVBoxLayout(self)
		layout.addWidget(self.findChild(QLabel, "headerLabel"))
		layout.addWidget(self.findChild(QLabel, "dateLabel"))
		self.setLayout(layout)
	
	def buttonClicked(self):
		if (self.webpageLocation != None):
			self.windowRef.setUrl(QUrl.fromLocalFile(os.path.abspath(self.webpageLocation)))
		else:
			# We dont have HTML file
			print("No webpage available")
			self.windowRef.setHtml(loadPlainText(self.body))

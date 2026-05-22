import os
from base64 import urlsafe_b64decode, urlsafe_b64encode

saveDirectory = "cache/"

# Ensure the base cache directory exists before saving mail content.
os.makedirs(saveDirectory, exist_ok=True)
# Fetches IDs for all the emails
def search_messages(service, query, n = 100):
	result = service.users().messages().list(userId='me',q=query, maxResults = n).execute()
	print("Result is of length " + str(len(result)))
	messages = [ ]
	if 'messages' in result:
		messages.extend(result['messages'])
	i = 0
	while 'nextPageToken' in result and len(messages) < n:
		remaining = n - len(messages)
		page_token = result['nextPageToken']
		result = service.users().messages().list(userId='me',q=query, maxResults=min(remaining, n), pageToken=page_token).execute()
		if 'messages' in result:
			messages.extend(result['messages'])
	return messages


 # utility functions
def get_size_format(b, factor=1024, suffix="B"):
	"""
	Scale bytes to its proper byte format
	e.g:
		1253656 => '1.20MB'
		1253656678 => '1.17GB'
	"""
	for unit in ["", "K", "M", "G", "T", "P", "E", "Z"]:
		if b < factor:
			return f"{b:.2f}{unit}{suffix}"
		b /= factor
	return f"{b:.2f}Y{suffix}"


def clean(text):
	# clean text for creating a folder
	return "".join(c if c.isalnum() else "_" for c in text)


def parse_parts(service, parts, folder_name, message):
	"""
	Utility function that parses the content of an email partition
	"""
	restEmailData = {
		"bodyText": None,
		"bodyHtml": None,
		"attachments": [],
		"indexHtmlPath": None
	}
	if parts:
		for part in parts:
			filename = part.get("filename")
			mimeType = part.get("mimeType")
			body = part.get("body")
			data = body.get("data")
			file_size = body.get("size")
			part_headers = part.get("headers")
			if part.get("parts"):
				# recursively call this function when we see that a part
				# has parts inside
				parse_parts(service, part.get("parts"), folder_name, message)
			if mimeType == "text/plain":
				# if the email part is text plain
				if data:
					text = urlsafe_b64decode(data).decode()
					restEmailData["bodyText"] = text
			elif mimeType == "text/html":
				# if the email part is an HTML content
				# save the HTML file and optionally open it in the browser
				if not filename:
					filename = "index.html"
				filepath = os.path.join(folder_name, filename)
				with open(filepath, "wb") as f:
					f.write(urlsafe_b64decode(data))
					restEmailData["indexHtmlPath"] = filepath
			else:
				# attachment other than a plain text or HTML
				for part_header in part_headers:
					part_header_name = part_header.get("name")
					part_header_value = part_header.get("value")
					if part_header_name == "Content-Disposition":
						if "attachment" in part_header_value:
							# we get the attachment ID 
							# and make another request to get the attachment itself
							print("Saving the file:", filename, "size:", get_size_format(file_size))
							attachment_id = body.get("attachmentId")
							attachment = service.users().messages() \
										.attachments().get(id=attachment_id, userId='me', messageId=message['id']).execute()
							data = attachment.get("data")
							filepath = os.path.join(folder_name, filename)
							if data:
								with open(filepath, "wb") as f:
									f.write(urlsafe_b64decode(data))
	return restEmailData


def read_message(service, message):
	"""
	This function takes Gmail API `service` and the given `message_id` and does the following:
		- Downloads the content of the email
		- Prints email basic information (To, From, Subject & Date) and plain/text parts
		- Creates a folder for each email based on the subject
		- Downloads text/html content (if available) and saves it under the folder created as index.html
		- Downloads any file that is attached to the email and saves it in the folder created
	"""
	msg = service.users().messages().get(userId='me', id=message['id'], format='full').execute()

	emailData = {
		"from": None,
		"to": None,
		"subject": None,
		"date": None,
		"bodyText": None,
		"bodyHtml": None,
		"attachments": [],
		"indexHtmlPath": None
	}
	
	# parts can be the message body, or attachments
	payload = msg['payload']
	headers = payload.get("headers")
	parts = payload.get("parts")
	folder_name = saveDirectory + "email"
	if headers:
		# this section prints email basic info & creates a folder for the email
		# Decodes mail into email_data data structure
		for header in headers:
			name = header.get("name").lower()
			value = header.get("value")
			if name == 'from':
				emailData["from"] = value
			elif name == "to":
				emailData["to"] = value
			elif name == "subject":
				emailData["subject"] = value
				folder_name = os.path.join(saveDirectory, clean(value))

				os.makedirs(folder_name, exist_ok=True)

			elif name == "date":
				emailData["date"] = value

	# The last parts of email_data is downloaded and sent from this function
	emailData.update(parse_parts(service, parts, folder_name, message))
	return emailData


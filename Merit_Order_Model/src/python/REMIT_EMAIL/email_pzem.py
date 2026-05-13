import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.mime.image import MIMEImage
from email import encoders
import os
import re


def str_to_html(msgData: str) -> str:
    '''Create html template for e-mail'''
    # 1. Start with the e-mail template.
    msgData = msgData.replace('\r', '').replace('\n', '<br>')
    # 2. Make text string into html.
    return f'<body>{msgData}</body>'


def find_images(htmlstring: str):
    ''' Find images in an html string '''
    lookup = '<img src="cid:.*?">'
    regexresults = re.findall(lookup, htmlstring)
    return [i[14:-2] for i in regexresults]


class PZEMEmail:
    ''' Email class to send e-mail with TLS with a stmp server which needs
    a username and a password to login. '''
    def __init__(self, SMTPhost, port, username, password):
        ''' Constructor of Email object with TLS '''
        self._mailserver = smtplib.SMTP(SMTPhost, port)
        self._mailserver.starttls()
        self._mailserver.login(username, password)
        self._msgRoot = MIMEMultipart('related')
        self._sender = username
        self._receivers = ''


    def set_details(self, receivers, subject, copyto=''):
        ''' Set details of e-mail, sender is always the same as login. '''
        self._msgRoot['Subject'] = subject
        self._msgRoot['From'] = self._sender
        self._msgRoot['To'] = ', '.join(receivers)
        self._receivers = receivers
        self._msgRoot['CC'] = copyto

    def add_attachments(self, attachedfiles):
        ''' Add files to e-mail '''
        for outFileToEmail in attachedfiles:
            [_, filename] = os.path.split(outFileToEmail)
            obj = MIMEBase('application', 'octet-stream')
            with open(outFileToEmail, 'rb') as fp:
                obj.set_payload(fp.read())
            encoders.encode_base64(obj)
            obj.add_header(
                'Content-Disposition',
                f'attachment; filename= {filename}')
            self._msgRoot.attach(obj)

    def set_body(self, body: str):
        ''' Sets the body of the e-mail, input body is not in html format '''
        htmlbody = str_to_html(body)
        self.set_htmlbody(htmlbody)

    def set_htmlbody(self, htmlbody: str):
        ''' Sets the body of the e-mail, input body is already in html format '''
        self._msgRoot.attach(MIMEText(htmlbody, 'html'))

    def set_htmlbody_w_images(self, htmlbodywimages: str):
        ''' Sets the body with images embedded. '''
        msgAlternative = MIMEMultipart('alternative')
        msgAlternative.attach(MIMEText('Enable HTML to view the content of this email.'))
        msgAlternative.attach(MIMEText(htmlbodywimages, 'html'))
        self._msgRoot.attach(msgAlternative)

        images = find_images(htmlbodywimages)
        for image in images:
            # This example assumes the image is in the current directory
            with open(image, 'rb') as fp:
                msgImage = MIMEImage(fp.read())

            # Define the image's ID as referenced above
            msgImage.add_header('Content-ID', f'<{image}>')
            self._msgRoot.attach(msgImage)

    def send_message(self):
        ''' Send off e-mail . '''
        self._mailserver.sendmail(self._sender, self._receivers, self._msgRoot.as_string())

    def close(self):
        ''' Close email server object '''
        self._mailserver.quit()

import os
import slack
from dotenv import load_dotenv

load_dotenv()



def send_slack_message_and_file(file_path, cost):
    client = slack.WebClient(token=os.environ['SLACK_TOKEN'])
    client.chat_postMessage(channel='#tiktokvideos', text=f"Done! Here is the video \n {cost}")
    client.files_upload(channels='#tiktokvideos', file=file_path)

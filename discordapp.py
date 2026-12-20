from os import getenv
import discord
from discord.ext import commands
from dotenv import load_dotenv
from video_editor_short import run_video_creator
import asyncio
import logging
import os
from script_generator import Script_generator, get_title
from langchain.chat_models import ChatOpenAI
from slackbot import send_slack_message_and_file
from pymongo import MongoClient
load_dotenv()


DISCORD_TOKEN = getenv("DISCORD_TOKEN")
SERVER_ID = int(getenv("SERVER_ID"))  # Make sure to convert to int if your server ID is a number

logging.basicConfig(level=logging.INFO)

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
Bot = Script_generator(llm= ChatOpenAI(model='gpt-4-1106-preview', temperature= .8))


class Online_accounts():
    def __init__(self):
        self.client = MongoClient(getenv("MONGO_URI"))
        self.db = self.client["video_editing"]
        


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name}")

@bot.command()
async def add(ctx):
    online = Online_accounts()
    
    # Create an entry in the 'accounts' collection if it doesn't exist
    accounts_collection = online.db["accounts"]
    account_data = accounts_collection.find_one({"user_id": str(ctx.author.id)})
    print(ctx.author.id)
    if not account_data:
        # If the account doesn't exist, create a new entry
        account_data = {
            "user_id": str(ctx.author.id),
            "session_folders": {"1": {"files": [], "text": ""}}
        }
        accounts_collection.insert_one(account_data)
        await ctx.send("Account created successfully.")
    else:
        # If the account already exists, find the last folder and create the next one
        last_folder = max(map(int, account_data["session_folders"].keys()), default=0)
        next_folder = str(last_folder + 1)
        account_data["session_folders"][next_folder] = {"files": [], "text": ""}
        accounts_collection.update_one({"user_id": str(ctx.author.id)}, {"$set": account_data})
        await ctx.send(f"Folder {next_folder} created successfully.")


@bot.command()
async def send(ctx, folder_number: int):
    online = Online_accounts()

    # Get the user's account entry
    accounts_collection = online.db["accounts"]
    account_data = accounts_collection.find_one({"user_id": str(ctx.author.id)})

    if account_data:
        folder_key = str(folder_number)
        if folder_key in account_data["session_folders"]:
            # Get the URLs of the attached images
            image_urls = [attachment.url for attachment in ctx.message.attachments]

            # Add the image URLs to the folder
            account_data["session_folders"][folder_key]["files"].extend(image_urls)
            accounts_collection.update_one({"user_id": str(ctx.author.id)}, {"$set": account_data})

            await ctx.send(f"Images sent successfully to folder {folder_number}.")
        else:
            await ctx.send(f"Folder {folder_number} not found.")
    else:
        await ctx.send("Account not found. Use !add to create an account first!")


@bot.command()
async def example(ctx):
    await ctx.send("Usage: !make <video_path> <title> <script> <theme> \n Example: !make video.mp4 ghost stories none horror \n Example: !make video.mp4 none c:/script.txt default")

@bot.command()
async def reset(ctx):
    online = Online_accounts()
    # Get the collection
    duration_collection = online.db["actual-video-duration"]

    # Set the value to 0
    duration_collection.update_one({}, {"$set": {"time": 0}}, upsert=True)

    await ctx.send("The value in the 'actual-video-duration' collection has been reset to 0!")

@bot.command()
async def make(ctx, video_path: str, title: str, script: str, theme:str, user: int):
    online = Online_accounts()
    if not online.db["accounts"].find_one({"user_id": str(ctx.author.id)}):
        await ctx.send("You must add a folder first with !add")
        return
    else:
        if not online.db["accounts"].find_one({"user_id": str(ctx.author.id)})["session_folders"][str(user)]:
            await ctx.send("You must add a folder first with !add and use the number as the id")
            return
        elif not online.db["accounts"].find_one({"user_id": str(ctx.author.id)})["session_folders"][str(user)]["files"]:
            await ctx.send("You must add title image template with !send <folder_number>")
            return
        else:
            url = online.db["accounts"].find_one({"user_id": str(ctx.author.id)})["session_folders"][str(user)]["files"][0]
        # Run run_video_creator with the given arguments
        if title == "none" and script != "none":
            with open(script, "r") as f:
                text = f.read()
        elif title != "none" and script == "none":
            print("Title given, no script file")
            text = await asyncio.to_thread(get_title, title)
        elif title == "none" and script == "none":
            await ctx.send("You must provide a title or a script")
            return
        await ctx.send("Making video...")
        generated_video_path, cost = await asyncio.to_thread(run_video_creator, video_path, text, theme, url)
        send_slack_message_and_file(generated_video_path, cost)
    # with open(generated_video_path, "rb") as f:
    #     file = discord.File(f)
    #     await ctx.send("Done! Here is the video", file=file)


    
bot.run(DISCORD_TOKEN)

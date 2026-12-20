from dotenv import load_dotenv 
from openai import OpenAI
from pydub import AudioSegment
from datetime import timedelta
from moviepy.video.tools.subtitles import SubtitlesClip
from moviepy.editor import ImageClip, TextClip, CompositeVideoClip, VideoFileClip, AudioFileClip, CompositeAudioClip
from moviepy.editor import *
from moviepy.video.tools.subtitles import SubtitlesClip
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.chat_models import ChatOpenAI
from langchain.prompts.few_shot import FewShotPromptTemplate
from splitter import split_into_sentences
from pathlib import Path
from pymongo import MongoClient
import requests
from image_creator import get_image_dalle3
from prompt_generator import Bot
import elevenlabs
from elevenlabs.api import VoiceSettings, Voice
import os
from os import getenv
from title import get_title_image
import stable_whisper
import json
from better_profanity import profanity
import asyncio
from PIL import Image, ImageDraw, ImageFont
import textwrap

load_dotenv()

AUDIO_PATH = './test_audiofiles'



def get_text_duration(text):
    lenght = len(text)
    cost = (lenght * 1) / 10000
    
    return "The voice of this video costs $ " + str(cost) + " USD"

def content_creator_template():
    return """
You are a Content Creator, a very useful tool whose job is to create content to post on Youtube Reels.
User will give you a topic and you will have to create a text of that topic.
Your response will be passed to a Text to Speech tool that will read your script, so you have to be aware of punctuation and pauses.
This text has to be like Reddit Stories reel.
This is the topic:
{topic}

NO MORE THAN 700 CHARACTERS
"""

def delete_items(path):
    """
    Function to delete all the files and folders inside a directory
    
    Parameters
    ---------- 
    path : str
        Path to the directory to be deleted
    
    """
    if os.path.isdir(path):
        # Get the list of files and subdirectories
        folder_contents = os.listdir(path)
         
        # Iterate over the contents and delete files or directories
        for item in folder_contents:
            item_path = os.path.join(path, item)
            
            if os.path.isfile(item_path):
                # If it's a file, delete it
                os.remove(item_path)

            elif os.path.isdir(item_path):
                # If it's a folder, delete it recursively
                delete_items(item_path)
        
        # Once the contents are deleted, remove the empty directory
        os.rmdir(path)
        print(f"Folder {path} deleted successfully.")
    else:
        print(f"{path} is not a valid folder.")

class Image_generator():
    

    def download_image(self, url, destination):
        response = requests.get(url)
        with open(destination, 'wb') as file:
            file.write(response.content)
        
    
    def get_title_image(self, sample, title, url):
        """
        Function to create a title image from a text
        Parameters
        ----------
        sample : str
            Text to be written in the image
        title : str
            Title of the image
        """
        directory = "./title_images/"
        if not os.path.exists(directory):
            os.makedirs(directory)
        directory = "./title_images/"
        if not os.path.exists(directory):
            os.makedirs(directory)
        # Phrase to add to the template

        template_path = os.path.join(directory, "title_template.png")
        self.download_image(url, template_path)

        max_width = 900
        my_image = Image.open(template_path)
        image_editable = ImageDraw.Draw(my_image)
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 40)  # You can change the font and size
        wrapped_text = textwrap.fill(sample, width=60)  # Split into lines of at most 60 characters
        text_width, text_height = image_editable.textsize(wrapped_text, font=font)
        if text_width > max_width:
            wrapped_text = textwrap.fill(sample, width=40)  # Lower the max width to split into more lines
            text_width, text_height = image_editable.textsize(wrapped_text, font=font)
        text_x = (my_image.width - text_width) / 2
        text_y = (my_image.height - text_height) / 2
        image_editable.text((text_x, text_y), wrapped_text, font=font, fill='black')
        my_image.save(os.path.join(directory, f"{title}.png"))


class Content_creator():
    """
        Class to create content for the video | Not used
    """
    
    def __init__(self) -> None:
        self.template = content_creator_template()
        self.set_prompt()
        self.llm = ChatOpenAI(temperature=.6, model='gpt-3.5-turbo')
        self.craete_chain()
        
    def set_prompt(self):
        self.prompt = PromptTemplate(
            input_variables=["topic"],
            template= self.template)
        
    def craete_chain(self):
        self.chain = LLMChain(llm=self.llm, prompt=self.prompt, verbose= True)
    
    def run_chain(self, topic):
        response = self.chain.predict(topic = topic)
        return response


class WordReplacement:
    """
    Class to replace words in a text. You can censor the words or check if the text contains profanity.
    """    
    
    def __init__(self):
        pass
    
    def censor(self, text):
        return profanity.censor(text= text, censor_char= '*')
    
    def check(self, text):
        return profanity.contains_profanity(text= text)
    

class Audio_recorder():
    """
    Audio recorder class. You can record audio, play it and save it. 
    It uses the Elevenlabs API to generate audio from text.
    There is also a Whisper option that uses the OpenAI API to generate audio.
    """
    def get_audio(self, text):
        self.woman_audio = Voice(
            voice_id="EXAVITQu4vr4xnSDxMaL",
            name="Bella",
            settings=VoiceSettings(
                stability=1, similarity_boost=0.5, style=0.0, use_speaker_boost=True
            ))
        self.audio = elevenlabs.generate(
            text= text,
            # voice= self.woman_audio,
            voice= 'Michael'
        )     
    
    def play_audio(self):
        elevenlabs.play(self.audio)
    
    def save_audio(self,path):
        elevenlabs.save(self.audio, path)
    

    def get_whisper_audio(self, text):
        client = OpenAI()
        self.response = client.audio.speech.create(
        model="tts-1",
        voice="alloy",
        input= text
        )

    def play_and_save_whisper_audio(self, path):
        self.response.stream_to_file(path)


class Subtitle_creator():
    """
    Subtitle creator class. You can split a text into sentences, convert audio to text and create a SRT file.
    """
    def __init__(self) -> None:
        self.client = OpenAI()
        self.audio_path = "./audiofiles"
    
    def split_text(self, text):
        sentences = split_into_sentences(text)
        return sentences
    
    def speech_to_text(self, audio_file_path):
        audio_file = open(audio_file_path, 'rb')
        self.transcript = self.client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file
        )
        return self.transcript.text
    
    def one_by_one_words(self, text, end, start):
        words = text.split()
        print(words)
        counter = 0
        for word in text:
            if not word == " ":
                counter += 1
        
        print(counter)
        clip_time = end - start
        time_per_letter = clip_time/counter
        print(time_per_letter)
        time_list = []
        for word in words:
            time_per_word = len(word) * time_per_letter
            time_list.append({
                'subtitle': word,
                'start' : start,
                'end': start + time_per_word
            })
            start += time_per_word
        
        return time_list
        
    def srt_format(self, text_list, input):
        audio_files = os.listdir(self.audio_path)
        audio_files.sort()
        audios_duration = []
        counter = 0
        for audio in audio_files:
            audio = AudioSegment.from_mp3(file=f"{self.audio_path}/{counter}.mp3")
            duration = len(audio)/1000
            audios_duration.append(duration)
            counter += 1
            # total_duration += duration

        srt_filename = input.replace(" ", "_").replace("?", "")
        srt_filename = srt_filename.lower() 
        srt_filename = srt_filename + ".srt" 
        total_duration = 0
        counter = 1
        
        with open(srt_filename, "w") as f:
            for duration in audios_duration:
                f.write(f"{counter}\n")
                f.write(f"{timedelta(seconds=total_duration)} --> {timedelta(seconds=total_duration + duration)}\n")
                f.write(f"{text_list[counter-1]}\n\n")
                counter += 1
                total_duration += duration
        
        print("DONE!")  
        return total_duration

    def get_subtitles(self, title, flashing_words):
        with open(f"test_audiofiles/{title}align.json") as json_file:
            data = json.load(json_file)
            for words in data['segments']:
                single_words = []
                for word in words['words']: 
                    # print(word['word'], word['start'], word['end'])
                    single_words.append({
                        'subtitle': word['word'],
                        'start': word['start'],
                        'end': word['end']
                    })
                flashing_words.append(single_words)
            title_spantime = {'start': data['segments'][0]['start'],
                            'end': data['segments'][0]['end'],
                            'path': f'./title_images/{title}.png'}
            # print("THIS IS DATA SEGMENTS ", data['segments'])
            print("THIS IS TITLE SPANTIME: ",title_spantime)
            
        return flashing_words, title_spantime
            

class Video_editor():

    def get_video(self, audio_path, subtitles_path, video_path, input, total_duration):
        input = input.replace(" ", "_").replace("?", "").replace(":", "").replace("\r", "").replace("\n", "")
        
        input = input.lower()
        video = VideoFileClip(video_path)
        
        # Define a subtitle generator
        def generator(txt):
            return TextClip(txt, font='Arial', fontsize=50, color='white', method='caption')
        
        # Create a subtitle clip from the SRT file using the generator above
        subtitles = SubtitlesClip(f"{subtitles_path}/{input}.srt", generator)
        
        # Create the final video by combining the original video with the subtitles
        result = CompositeVideoClip([video, subtitles.set_position(('center', 'bottom'))], size=(1280, 720))
        result.write_videofile(f"{input}.avi", fps=30)

    def edit_video(self,video_path, audio_info, audio_path, title, time, title_image, music_option, theme):
        """
        This function edits the video with subtitles, audio, title, music and background video.
        
        Parameters
        ----------
        video_path : str
            Path to the video to be edited
        audio_info : list
            List of dictionaries with the subtitles information
        audio_path : str
            Path to the audio file
        title : str
            Title of the video
        time : int
            Duration of the video
        title_image : dict
            Dictionary with the title image information
        music_option : bool
            Option to add music to the video
            
        It returns the path to the edited video
        """
        
        # print(type(audio_info))
        # print(audio_info[-1])
        title = title.replace("/", '').replace(" ", "_").replace("?", "").replace(" ", "_").replace("?", "").replace(":", "").replace("\r", "").replace("\n", "")
        subtitles_clips = []
        video = VideoFileClip(video_path)
        if theme == "horror":
            font_relative_path = "Creepster-Regular.ttf"
            music_path = 'music/horror.mp3'
        elif theme == "default":
            font_relative_path = "TitanOne-Regular.ttf"
            music_path = 'music/default.mp3'


        for n in range(len(audio_info)):
            if not n == 0:
                for k in range(len(audio_info[n])):
                    subtitle_clip = (TextClip(audio_info[n][k]["subtitle"],
                                            fontsize=80,
                                            color='white',
                                            size=(720, None),
                                            stroke_color='black',
                                            stroke_width=3,
                                            # bg_color='rgba(0,0,0,0.5)',
                                            font=font_relative_path,
                                            method='caption').set_position(('center', 'center')).set_start(audio_info[n][k]["start"]).set_end(audio_info[n][k]["end"]))
                    subtitles_clips.append(subtitle_clip)
            else:
                title_image_reddit = (ImageClip(title_image['path']).set_duration(title_image['end'] - 0.2).set_start(0).set_position(('center', 'center')))
                print("Generating title")
                
        
        video = video.subclip(time, time + audio_info[-1][-1]['end'] + 1)
        video_with_subtitles = CompositeVideoClip([video, title_image_reddit] + subtitles_clips)

        audio_clip = AudioFileClip(audio_path)

        if music_option == True:
            music = AudioFileClip(music_path)
            music = music.set_duration(audio_info[-1][-1]['end'] + 1)
            volume = 0.05
            music = music.volumex(volume)
            audio_clip = CompositeAudioClip([audio_clip, music])
        else:
            print('NO MUSIC')
            audio_clip = CompositeAudioClip([audio_clip])
        video_with_subtitles.audio = audio_clip
        # codec = 'libvpx-vp9'
        codec="libx264"        
        codec = codec.replace('\r', '').replace('\n', '')
        video_edited_path = f"videos/{title}_{codec}.mp4"
        video_with_subtitles.write_videofile(video_edited_path, fps=60, codec= codec)
        return video_edited_path
        
class Online():
    """
    Class to connect to the database
    """
    def __init__(self) -> None:
        client = MongoClient(getenv("MONGO_URI"))
        db = client['video_editing']
        self.mongo_time = db["actual-video-duration"]
        self.mongo_reddit = db["reddit_scraper"]

    def insert_cero(self):
        if self.mongo_time.count_documents({}) == 0:
            self.mongo_time.insert_one({"time": 0})

    def get_time(self):
        time = self.mongo_time.find_one()
        return time["time"]
    
    def update_time(self, time):
        self.mongo_time.update_one({}, {"$inc": {"time": time}})


class Editor():
    """
    Class to create an editor object that contains all the classes to create a video.
    """
    def __init__(self) -> None:
        self.database = Online()
        self.content = Content_creator()
        self.audio = Audio_recorder()
        self.subtitles = Subtitle_creator()
        self.video = Video_editor()
        self.image = Image_generator()
        

def run_video_creator(video_path, response, theme, url):
    """
    This function runs the video creator. It creates an editor object and uses it to create the video.
    Parameters
    ----------
    video_path : str
        Path to the video to be edited
    response : str
        Response to be used to create the video
    
    Returns
    -------
    video_edited_path : str
        Path to the edited video
    """
    # response = """
    # The Eternal Watch of Nanny Halloway.
    # Hey Reddit I've got a chilling tale that's been a legend in our neighborhood for years My aunt actually experienced this firsthand making it even more terrifying to me! So here's the story of Nanny Halloway whose spirit supposedly lingers in the woods near our old community  Years ago there was this nanny named Halloway who was beloved by the children yet one tragic night she vanished into the forest never to be seen again It's said her ghost still roams searching for the kids she once cared for  My aunt being adventurous decided to explore these woods one evening Deep amongst the trees she felt an eerie chill and then a soft hum filled the air Out of nowhere her flashlight flickered and a figure appeared at a distance a silhouette of a woman with a flowing dress  Suddenly the figure called out not with words but a sorrowful melody that seemed to whisper the names of children long grown My aunt frozen in fear could only watch as the figure slowly faded into the mist  To this day she swears the ghost of Nanny Halloway watches over the neighborhood eternally bound to the forest's edge No one dares to venture there after dusk for fear of hearing that haunting lullaby
    # """
    response = response.replace("/", "-")
    cost = get_text_duration(response)
    editor = Editor()

    response_list = editor.subtitles.split_text(response)
    if not os.path.exists(AUDIO_PATH):
        os.mkdir(AUDIO_PATH)

    counter = 0
    print(response_list)

    # editor.audio.get_whisper_audio(response)    
    title = response_list[0]
    title = title.replace("/", "-").replace(",", "").replace(" ", "_").replace("?", "").replace(":", "").replace("\r", "").replace("\n", "")
    MAIN_PATH = f"test_audiofiles/"
    PATH = f"test_audiofiles/{title}.mp3"
    editor.audio.get_audio(response)
    editor.audio.save_audio(PATH)
    
    # editor.audio.play_and_save_whisper_audio(path= PATH)
    # audio_info = editor.subtitles.get_subtitles(response_list)

    editor.image.get_title_image(response_list[0], title, url)
    response = response.replace('"', "'").replace(',', '').replace('.', '').replace(':', '').replace(';', '')
    model = stable_whisper.load_model('base')
    result = model.align(PATH, response_list[0], language='en')


    for n in range(len(result.segments)):
        word_timings = result.segments[n].words
        word_list = []
        for word_timing in word_timings:
            word_list.append(word_timing.word)
        print('THIS IS RESULT: ', word_list)



    result.save_as_json(f"test_audiofiles/{title}align.json")

    flashing_words = []
    flashing_words_spantime, title_spantime = editor.subtitles.get_subtitles(title, flashing_words)

    result = model.align(PATH, response, language='en')
    for n in range(len(result.segments)):
        word_timings = result.segments[n].words
        word_list = []
        for word_timing in word_timings:
            word_list.append(word_timing.word)
        print('THIS IS RESULT: ', word_list)



    result.save_as_json(f"test_audiofiles/{title}align.json")

    flashing_words = []
    flashing_words, _unused_title_spantime = editor.subtitles.get_subtitles(title, flashing_words)

    title_spantime_end = title_spantime['end']
    new_list = [word for word in flashing_words[0] if word['start'] > title_spantime_end]

    # Print the words that were removed
    removed_words = [word for word in flashing_words[0] if word['start'] <= title_spantime_end]
    print("Removed words:", removed_words)

    # Replace the original list with the new list
    flashing_words[0] = new_list

    # Print the lists
    print("BEFORE INSERT:", flashing_words[0])
    flashing_words.insert(0, flashing_words_spantime)
    print("AFTER INSERT:", flashing_words[0])

    # for word in flashing_words[0]:
    #     print("WORD", word)
    #     if word['end'] <= title_spantime['end']:
    #         print("ENTRO")
    #         flashing_words[0].remove(word)
    # print("THIS IS FLASHING WORDS: ", flashing_words[0])
    # flashing_words.insert(0, flashing_words_spantime)
    # print("THIS IS FLASHING WORDS NEW: ", flashing_words[0])
    # with open(f"test_audiofiles/{title}align.json") as json_file:
    #     data = json.load(json_file)
    #     for words in data['segments']:
    #         single_words = []
    #         for word in words['words']: 
    #             print(word['word'], word['start'], word['end'])
    #             single_words.append({
    #                 'subtitle': word['word'],
    #                 'start': word['start'],
    #                 'end': word['end']
    #             })
    #         flashing_words.append(single_words)
    #     title_spantime = {'start': data['segments'][0]['start'],
    #                     'end': data['segments'][0]['end'],
    #                     'path': f'./title_images/{title}.png'}
    #     print("THIS IS TITLE SPANTIME: ",title_spantime)

    print(len(flashing_words))

    editor.database.insert_cero()
    time = editor.database.get_time()
    # while True:
    #     music_option = input("Do you want to add music? (y/n): ")
    #     if music_option == "y":
    #         music = True
    #         break
    #     elif music_option == "n":
    #         music = False
    #         break
    #     else:
    #         print("Invalid option. Press y or n")
    music = True
    # video_edited_path = editor.video.edit_video(video_path, flashing_words, PATH, title= response_list[0], time= flashing_words[-1][-1]['end'], title_image= title_spantime, music_option= music)
    video_edited_path = editor.video.edit_video(video_path, flashing_words, PATH, title= response_list[0], time= time, title_image= title_spantime, music_option= music, theme= theme)

    # print(type(flashing_words[-1][-1]['end']), flashing_words[-1][-1]['end'])
    
    editor.database.update_time(flashing_words[-1][-1]['end'] + 1)


    # bot = Bot()
    # response = bot.run_chain(response_list[0])
    # url = get_image_dalle3(response)
    # print(url)

    if os.path.exists(PATH):
        delete_items(PATH)
    return video_edited_path,cost


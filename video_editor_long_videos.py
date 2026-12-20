from dotenv import load_dotenv 
from openai import OpenAI
from pydub import AudioSegment
from datetime import timedelta
from moviepy.video.tools.subtitles import SubtitlesClip
from moviepy.editor import TextClip, CompositeVideoClip, VideoFileClip, AudioFileClip, CompositeAudioClip
from moviepy.editor import *
from moviepy.video.tools.subtitles import SubtitlesClip
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.chat_models import ChatOpenAI
from langchain.prompts.few_shot import FewShotPromptTemplate
from splitter import split_into_sentences
from image_creator import get_image_dalle3

from prompt_generator import Bot
from pymongo import MongoClient

import elevenlabs
from elevenlabs.api import VoiceSettings, Voice
import os
from os import getenv

load_dotenv()

AUDIO_PATH = './audiofiles'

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

def examples():

    examples = [
        {'user': 'Scary Stories/Ghost Stories from your hospital or work?',
         'ai': """
I'm an EMT and eat this stuff up. I'm not necessarily religious, on the fence about it... but I've experienced some stuff I cannot explain. I can recall one fairly well!
I was in the basement of the hospital grabbing a new gurney as ours was ripped apart from a violent patient. It was 3am, PICU was on the third floor and it was locked down for the night, no visitors in the hospital. The basement storage unit was packed with stuff, so when I felt my shirt get pulled on I assumed it got caught on an object. Then it happened again, only this time I heard a little girl's voice, CRYSTAL CLEAR, say "I'm lost". My heart was pounding, I felt all the hairs on my body stand up, and I called my partner down to 'help with the gurney'.
I've talked to nurses, cna's, and even some physicians who have had weird experiences - especially in the ICU and hospice side."""},
        {'user':'Scary Stories/Ghost Stories from your hospital or work?',
'ai': """
On one of my old floors I worked on we always had weird occurrences happen at night (It was a Neuro step down unit). 
This unit had glass walls so you could chart and monitor your patient. We had a patient who had a severe stroke and was non verbal. Feeding tube, restrained, total care,etc. 
They rarely had family visit too. In the middle of the night, their call light went off. When I answered it, a women said “he is really hurting. He needs his pain medicine.” So I walk into the room to check on him. 
The room is dark, nobody is in there, and the patient is sleeping. I tell his nurse what happened and I go and sit back down at the CN desk. The call light goes off again. It is his room. Same voice, “please he is really hurting.” I get up and walk back to the room. Same story. I tell his nurse and she gives him pain medicine through his peg and we reposition him in bed. The call light does not go off again. It was really eerie. Strange things happened on that floor."""},
        {'user': "What was the best 'I told you so' moment you've ever had?",
         'ai': """I had a friend who was always bragging about his gambling skills. 
He claimed he could win big at any casino game. So, when he invited me to join him at a poker tournament, I warned him that it wouldn't end well. 
He brushed off my advice and confidently entered the tournament. As predicted, he lost all his money within the first hour. 
I couldn't help but say, "I told you so." It was the sweetest 'I told you so' moment I've ever had."""},
        {'user': "What was the best 'I told you so' moment you've ever had?",
         'ai': """
I once had a friend who claimed to be an expert in relationships. 
He always gave unsolicited advice and acted like he knew everything about love. 
So, when he started dating someone who had a reputation for being a player, I warned him that he was heading for heartbreak. 
He ignored me and said he could handle it. But sure enough, a few months later, his heart was shattered when he discovered his partner cheating on him. 
I couldn't resist saying, 'I told you so'"""}]
    return examples

def delete_items(path):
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

class Content_creator():
    
    def __init__(self) -> None:
        self.template = content_creator_template()
        self.set_prompt()
        self.llm = ChatOpenAI(temperature=.6, model='gpt-3.5-turbo')
        self.craete_chain()
        
    def set_prompt(self):
        example_prompt = PromptTemplate(
            input_variables=["user", "ai"],
            template= """
This is an example. Follow the structure.
user: {user}
ai: {ai}"""
        )
        
        self.prompt = FewShotPromptTemplate(
            examples= examples(),
            example_prompt= example_prompt,
            suffix= self.template,
            input_variables=["topic"]
        )

    # def set_prompt(self):
    #     self.prompt = PromptTemplate(
    #         input_variables=["topic"],
    #         template= self.template
    #     )
        
    def craete_chain(self):
        self.chain = LLMChain(llm=self.llm, prompt=self.prompt, verbose= True)
    
    def run_chain(self, topic):
        response = self.chain.predict(topic = topic)
        return response

class Audio_recorder():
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
    


class Subtitle_creator():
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
    
    
    def flashing_words(self, text, end, start):
        counter = 0
        text_splitted = text.split(" ")
        for word in text_splitted:
            counter += 1
            print(f"{counter} {word}")
            
        clip_time = end - start
        time_per_word = clip_time/counter
        # time_per_word = round(time_per_word, 2)
        time_list = []
        for word in text_splitted:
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

    def get_subtitles(self, text_list):
        audio_files = os.listdir(self.audio_path)
        audio_files.sort()
        audio_info = []
        counter = 0
        total_duration = 0
        for audio in audio_files:
            audio = AudioSegment.from_mp3(file=f"{self.audio_path}/{counter}.mp3")
            duration = len(audio)/1000
            audio_info.append({
                "start": total_duration,
                "end": total_duration + duration,
                "subtitle": text_list[counter]
            })

            counter += 1
            total_duration += duration

        return audio_info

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
        result.write_videofile(f"{input}.mp4", fps=30)

    def edit_video(self,video_path, audio_info, audio_path, title, time):
        title = title.replace(" ", "_").replace("?", "").replace(" ", "_").replace("?", "").replace(":", "").replace("\r", "").replace("\n", "")
        subtitles_clips = []
        audio_files = os.listdir(audio_path)
        audio_files.sort()
        counter = 0
        audio_clips = []
        
        for subtitle in audio_info:
            audio = AudioSegment.from_file(f"{audio_path}/{counter}.mp3", format="mp3")
            audio_clips.append(audio)
            subtitle_clip = (TextClip(subtitle["subtitle"],
                                      fontsize=80,
                                      color='white',
                                      size=(720, None),
                                      bg_color='rgba(0,0,0,0.5)',
                                      method='caption').set_position(('center', 'center')).set_start(subtitle["start"]).set_end(subtitle["end"]))
            subtitles_clips.append(subtitle_clip)
            counter += 1

        # Concatenate all audio clips
        concatenated_audio = AudioSegment.empty()
        for audio_clip in audio_clips:
            concatenated_audio += audio_clip
        
        video = VideoFileClip(video_path)
        video = video.subclip(time, time + audio_info[-1]['end'] + 1)
        # video = video.set_duration(audio_info[-1]['end'] + 1)
        video_with_subtitles = CompositeVideoClip([video] + subtitles_clips)

        # Export the concatenated audio to a file
        concatenated_audio.export(f"concat_audio/concatenated_audio.mp3", format="mp3")
        audio_clip = AudioFileClip(f"concat_audio/concatenated_audio.mp3")
        music = AudioFileClip("music/music.mp3")
        music = music.set_duration(audio_info[-1]['end'] + 1)
        volume = 0.1
        music = music.volumex(volume)
        audio_clip = CompositeAudioClip([audio_clip, music])
        video_with_subtitles.audio = audio_clip
        video_with_subtitles.write_videofile(f"videos/{title}.mp4", fps=30)

class Online():
    def __init__(self) -> None:
        client = MongoClient(getenv("MONGO_URI"))
        db = client['video-editing']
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
    def __init__(self) -> None:
        self.database = Online()
        self.content = Content_creator()
        self.audio = Audio_recorder()
        self.subtitles = Subtitle_creator()
        self.video = Video_editor()
        

editor = Editor()

# input = input("Write a video topic: ")

# response = editor.content.run_chain(topic= input)
response = """
As a straight guy, what is the biggest turn-off you've ever had on a first date with a girl?
1- She showed up an hour late to the date, knowing it took me an hour to go the place she chose, didn't answer my text asking if everything as alright, she just sat down and told me she was chatting with her friend, didn't apologize.
Date was over by that point.
2- She couldn't stop talking about another guy and how much she hated him. They got married a few years later.
3- She turned up to be my ex… on this first date my friend set up not knowing she was my ex.
At least she wasn’t my sister.
"""

response_list = editor.subtitles.split_text(response)

if not os.path.exists(AUDIO_PATH):
    os.mkdir(AUDIO_PATH)

counter = 0
# response_list.insert(0, input)
print(response_list)

# for sentence in response_list:
#     editor.audio.get_audio(sentence)
#     editor.audio.play_audio()
#     editor.audio.save_audio(f"audiofiles/{counter}.mp3")
#     counter += 1
#     print(sentence)

# response_list = ['Make a carrot cake recipe', 'Hey there!', "Today, I'm going to share with you an amazing recipe for a delicious carrot cake.", 'This moist and flavorful cake is perfect for any occasion.', "Here's what you'll need: 2 cups of grated carrots, 1 and 1/2 cups of all-purpose flour, 1 teaspoon of baking powder, 1/2 teaspoon of baking soda, 1 teaspoon of cinnamon, 1/2 teaspoon of nutmeg, 1/2 teaspoon of salt, 1 cup of granulated sugar, 1/2 cup of vegetable oil, 1/4 cup of unsweetened applesauce, 3 large eggs, and 1 teaspoon of vanilla extract.", 
# 'In a large bowl, whisk together the flour, baking powder, baking soda, cinnamon, nutmeg, and salt.', 'In a separate bowl, beat together the sugar, oil, applesauce, eggs, and vanilla extract until well combined.', 'Gradually add the dry ingredients to the wet ingredients and mix until just combined.', 'Fold in the grated carrots.', 'Pour the batter into a greased and floured cake pan.', 'Bake at 350°F for about 35-40 minutes or until a toothpick inserted into the center comes out clean.', 'Allow the cake to cool completely before frosting.', 
# "For the cream cheese frosting, you'll need 8 ounces of cream cheese, 1/4 cup of unsalted butter, 4 cups of powdered sugar, and 1 teaspoon of vanilla extract.", 'In a mixing bowl, beat together the cream cheese and butter until creamy.', 'Gradually add the powdered sugar and vanilla extract, beating until smooth and fluffy.', 'Once the cake has cooled, frost it generously with the cream cheese frosting.', 'And there you have it, a scrumptious carrot cake that will surely impress your friends and family.', 'Enjoy!']


audio_info = editor.subtitles.get_subtitles(response_list)


    
print(audio_info[-1]['end'])
print("VIDEO DURATION ", audio_info[-1]['end'] + 1, "SECONDS")



editor.database.insert_cero()
time = editor.database.get_time()
editor.video.edit_video('C:/Work/video.mkv', audio_info, AUDIO_PATH, title= response_list[0], time= time)
editor.database.update_time(audio_info[-1]['end'] + 1)

bot = Bot()
response = bot.run_chain(response_list[0])
url = get_image_dalle3(response)
print(url)

# if os.path.exists(AUDIO_PATH):
#     delete_items(AUDIO_PATH)